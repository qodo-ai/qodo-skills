import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { compareTags, requireTag } from './plan-marketplace-auto-start.mjs';

const upstream = 'github/awesome-copilot';
const source = 'qodo-ai/qodo-skills';
const paths = ['plugins/external.json', '.github/plugin/marketplace.json'];
const branchPrefix = 'qodo-release/copilot-';
const marker = '<!-- qodo-skills:awesome-copilot-release -->';
const raced = '<!-- qodo-skills:closed-on-head-mismatch -->';

function github(endpoint, body, method = 'POST') {
  const args = ['api', '--hostname', 'github.com', endpoint];
  if (body) args.push('--method', method, '--input', '-');
  return JSON.parse(execFileSync('gh', args, {
    encoding: 'utf8', input: body ? JSON.stringify(body) : undefined, maxBuffer: 16 * 1024 * 1024,
  }));
}

function readFiles(api, repo, sha) {
  return paths.map(path => {
    const file = api(`repos/${repo}/contents/${path}?ref=${sha}`);
    assert.equal(file.encoding, 'base64', `Could not read ${repo}:${path}`);
    return Buffer.from(file.content, 'base64').toString('utf8');
  });
}

// The generated marketplace copies external entries verbatim. Refuse schema or
// formatting drift rather than rewriting unrelated plugins or executing upstream code.
export function catalogUpdate(files, tag, sha) {
  requireTag(tag);
  assert.match(sha, /^[a-f0-9]{40}$/);
  const docs = files.map(text => JSON.parse(text));
  const entries = [docs[0], docs[1].plugins].map(list => {
    const matches = list.filter(entry => entry.name === 'qodo');
    assert.equal(matches.length, 1, 'Expected exactly one existing qodo listing');
    return matches[0];
  });
  assert.deepEqual(...entries, 'The external and generated listings disagree');
  const [entry] = entries;
  assert.equal(entry.source.source, 'github');
  assert.equal(entry.source.repo, source);
  assert.equal(entry.source.path, 'copilot-plugins/qodo');
  assert.equal(entry.source.ref, `v${entry.version}`);
  const order = compareTags(tag, entry.source.ref);
  assert.ok(order >= 0, 'Refusing to downgrade the published catalog');
  if (!order) {
    assert.equal(entry.source.sha, sha, 'Published version points to a different commit');
    return null;
  }
  return docs.map((doc, i) => {
    assert.equal(JSON.stringify(doc, null, 2) + '\n', files[i], `Unexpected formatting in ${paths[i]}`);
    entries[i].version = tag.slice(1);
    Object.assign(entries[i].source, { ref: tag, sha });
    return JSON.stringify(doc, null, 2) + '\n';
  });
}

export function ownedPulls(pulls, { fork, author, tag }) {
  const older = [];
  let current;
  for (const pr of pulls) {
    if (pr.base.repo.full_name !== upstream || pr.base.ref !== 'main' ||
        pr.head.repo?.full_name !== fork || pr.user.login !== author ||
        !pr.head.ref.startsWith(branchPrefix) || !pr.body?.split('\n').includes(marker)) continue;
    const order = compareTags(pr.head.ref.slice(branchPrefix.length), tag);
    assert.ok(order <= 0, 'A newer release PR already exists');
    if (order < 0) older.push(pr);
    else {
      assert.ok(!current, 'Multiple open PRs for the requested release');
      current = pr;
    }
  }
  return { older, current };
}

function listPulls(api, query) {
  const result = [];
  for (let page = 1; ; page++) {
    const batch = api(`repos/${upstream}/pulls?${query}&per_page=100&page=${page}`);
    result.push(...batch);
    if (batch.length < 100) return result;
  }
}

export function verifyCleanMerge(startFiles, changed, baseFiles, expected) {
  const dir = mkdtempSync(join(tmpdir(), 'qodo-catalog-merge-'));
  try {
    for (const [index, path] of paths.entries()) {
      const inputs = [baseFiles[index], startFiles[index], changed[index]].map((text, n) => {
        const file = join(dir, String(n));
        writeFileSync(file, text);
        return file;
      });
      const merged = execFileSync('git', ['merge-file', '-p', ...inputs], { encoding: 'utf8', maxBuffer: 2**21 });
      assert.equal(merged, expected[index], `Existing branch no longer applies cleanly to ${path}`);
    }
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
}

function wasWithdrawn(api, pr, identity, fork) {
  if (pr.state !== 'closed' || pr.merged_at || pr.user.login !== identity ||
      pr.head.repo?.full_name !== fork || !pr.body?.split('\n').includes(raced)) return false;
  let closures = 0;
  for (let page = 1; ; page++) {
    const events = api(`repos/${upstream}/issues/${pr.number}/events?per_page=100&page=${page}`);
    for (const event of events) {
      if (event.event === 'reopened') return false;
      if (event.event === 'closed') {
        if (event.actor?.login !== identity) return false;
        closures++;
      }
    }
    if (events.length < 100) return closures === 1;
  }
}

function prepareBranch(api, { fork, owner, branch, tag, sha, base, baseFiles, current }) {
  const prefix = `repos/${fork}/git`;
  const matches = api(`${prefix}/matching-refs/heads/${branch}`);
  const existing = matches.find(item => item.ref === `refs/heads/${branch}`);
  if (current) assert.equal(existing?.object.sha, current.head.sha, 'Open PR branch was moved or deleted');
  if (!existing) {
    api(`${prefix}/refs`, { ref: `refs/heads/${branch}`, sha: base });
  }
  const head = existing?.object.sha ?? base;
  const comparison = api(`repos/${upstream}/compare/${base}...${owner}:${encodeURIComponent(branch)}`);
  const start = comparison.merge_base_commit.sha;
  const startFiles = start === base ? baseFiles : readFiles(api, upstream, start);
  if (start !== base) {
    const listing = files => JSON.parse(files[0]).find(entry => entry.name === 'qodo');
    assert.deepEqual(listing(startFiles), listing(baseFiles),
      'Upstream changed the Qodo listing since this branch was prepared; inspect the conflict');
  }
  const changed = catalogUpdate(startFiles, tag, sha);
  assert.ok(changed, 'Unexpected catalog branch base');
  if (start !== base) verifyCleanMerge(startFiles, changed, baseFiles, catalogUpdate(baseFiles, tag, sha));
  if (comparison.ahead_by !== 0) {
    assert.equal(comparison.ahead_by, 1, 'Existing branch has unrelated commits');
    assert.equal(comparison.commits[0].sha, head);
    assert.deepEqual(comparison.files.map(f => f.filename).sort(), [...paths].sort());
    assert.deepEqual(readFiles(api, fork, head), changed, 'Existing branch contains unrelated edits');
    // createCommitOnBranch preserves the catalog's regular-file modes. Verify
    // the whole expected tree when resuming an existing commit, including modes.
    const expectedTree = api(`repos/${fork}/git/trees`, {
      base_tree: api(`repos/${upstream}/git/commits/${start}`).tree.sha,
      tree: paths.map((path, i) => ({ path, mode: '100644', type: 'blob', content: changed[i] })),
    });
    assert.equal(comparison.commits[0].commit.tree.sha, expectedTree.sha, 'Unexpected fork tree');
    return head;
  }
  assert.ok(!current, 'Open PR branch has no catalog commit; inspect before resubmitting');
  assert.equal(head, start);
  const input = {
    branch: { repositoryNameWithOwner: fork, branchName: branch },
    expectedHeadOid: head,
    message: { headline: `Update Qodo to ${tag}` },
    fileChanges: { additions: changed.map((text, i) => ({
      path: paths[i], contents: Buffer.from(text).toString('base64'),
    })) },
  };
  const response = api('graphql', {
    query: `mutation($input: CreateCommitOnBranchInput!) {
      createCommitOnBranch(input: $input) { commit { oid } }
    }`,
    variables: { input },
  });
  return response.data.createCommitOnBranch.commit.oid;
}

function requireProduction(tag) {
  const body = execFileSync('curl', ['-fsS', '--max-time', '30', 'https://get.qodo.ai/version.json'], { encoding: 'utf8' });
  assert.equal(JSON.parse(body).skills.releaseTag, tag, 'Production changed during submission');
}

export function submit({ fork, tag, sha }, api = github, checkProduction = requireProduction) {
  requireTag(tag);
  assert.match(fork ?? '', /^[\w-]+\/[\w.-]+$/, 'Configure COPILOT_CATALOG_FORK');
  const identity = api('user').login;
  const forkInfo = api(`repos/${fork}`);
  assert.equal(forkInfo.parent?.full_name, upstream, 'Expected a direct Awesome Copilot fork');
  assert.equal(forkInfo.full_name, fork);
  assert.equal(forkInfo.permissions.push, true, 'Publisher must be able to write its fork');
  const owner = forkInfo.owner.login;
  const base = api(`repos/${upstream}/git/ref/heads/main`).object.sha;
  const baseFiles = readFiles(api, upstream, base);
  const update = catalogUpdate(baseFiles, tag, sha);
  const ownership = { fork, author: identity, tag };
  const { older, current } = ownedPulls(listPulls(api, 'state=open&base=main'), ownership);
  const branch = `${branchPrefix}${tag}`;
  let verifiedHead;
  if (update) {
    const sameHead = listPulls(api, `head=${owner}:${encodeURIComponent(branch)}&base=main&state=all`);
    if (current) {
      assert.equal(sameHead.find(pr => pr.state === 'open')?.number, current.number);
      assert.equal(current.maintainer_can_modify, false, 'Publisher PR permits external branch edits');
    } else {
      assert.ok(sameHead.every(pr => wasWithdrawn(api, pr, identity, fork)),
      'Release branch has PR history; inspect before resubmitting');
    }
    verifiedHead = prepareBranch(api, { fork, owner, branch, tag, sha, base, baseFiles, current });
    if (current) assert.equal(current.head.sha, verifiedHead, 'Open PR head changed');
    assert.equal(api(`repos/${fork}/git/ref/heads/${branch}`).object.sha, verifiedHead,
      'Publisher branch moved before supersession');
  }
  checkProduction(tag);
  for (const pr of older) {
    const endpoint = `repos/${upstream}/pulls/${pr.number}`;
    const latest = api(endpoint);
    if (latest.state !== 'open' || !ownedPulls([latest], ownership).older.length) continue;
    const closed = api(endpoint, { state: 'closed' }, 'PATCH');
    assert.equal(closed.state, 'closed');
    console.log(`Closed superseded PR: ${closed.html_url}`);
  }
  if (!update) return `Awesome Copilot already lists Qodo ${tag} at ${sha}.`;
  const ref = api(`repos/${fork}/git/ref/heads/${branch}`);
  assert.equal(ref.object.sha, verifiedHead, 'Publisher branch moved after verification');
  if (current) {
    const latest = api(`repos/${upstream}/pulls/${current.number}`);
    assert.ok(latest.state === 'open' && latest.head.sha === verifiedHead && latest.maintainer_can_modify === false,
      'Release PR changed during submission');
    return `Existing release PR: ${latest.html_url}`;
  }
  const pr = api(`repos/${upstream}/pulls`, {
    base: 'main', head: `${owner}:${branch}`, title: `Update Qodo to ${tag}`,
    body: `${marker}\n\nUpdate the existing Qodo plugin to [${tag}](https://github.com/${source}/releases/tag/${tag}) at \`${sha}\`.`,
    maintainer_can_modify: false,
  });
  if (pr.head.sha !== verifiedHead) {
    api(`repos/${upstream}/pulls/${pr.number}`, { state: 'closed', body: `${pr.body}\n${raced}` }, 'PATCH');
    throw new Error(`Closed PR #${pr.number}: its head did not match the verified commit`);
  }
  return `Submitted for upstream review: ${pr.html_url}`;
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  console.log(submit({ fork: process.env.CATALOG_FORK, tag: process.env.RELEASE_TAG, sha: process.env.RELEASE_SHA }));
}
