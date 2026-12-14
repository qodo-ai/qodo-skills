import assert from 'node:assert/strict';
import test from 'node:test';
import { catalogUpdate, submit as submitRelease, verifyCleanMerge } from '../scripts/submit-copilot-catalog.mjs';

const upstream = 'github/awesome-copilot';
const fork = 'publisher/catalog';
const tag = 'v2.4.9';
const sha = 'a'.repeat(40);
const base = 'b'.repeat(40);
const head = 'c'.repeat(40);
const paths = ['plugins/external.json', '.github/plugin/marketplace.json'];
const listing = {
  name: 'qodo', version: '2.4.2', source: {
    source: 'github', repo: 'qodo-ai/qodo-skills', path: 'copilot-plugins/qodo', ref: 'v2.4.2', sha: base,
  },
};
const files = [[listing], { plugins: [listing] }].map(doc => JSON.stringify(doc, null, 2) + '\n');
const submit = (options, api) => submitRelease(options, api, actual => assert.equal(actual, tag));

function pull(version, number, owner = 'publisher') {
  return {
    number, state: 'open', maintainer_can_modify: false, html_url: `https://github.com/${upstream}/pull/${number}`,
    user: { login: owner }, body: '<!-- qodo-skills:awesome-copilot-release -->',
    base: { ref: 'main', repo: { full_name: upstream } },
    head: { ref: `qodo-release/copilot-v${version}`, repo: { full_name: fork }, sha: head },
  };
}

function fixture() {
  const pulls = [pull('2.4.3', 3), pull('2.4.8', 8), pull('2.4.4', 4, 'someone-else')];
  let branch;
  let branchFiles;
  const events = [];
  const actions = [];
  const ref = `refs/heads/qodo-release/copilot-${tag}`;
  function api(url, body) {
    if (url === 'user') return { login: 'publisher' };
    if (url === `repos/${fork}`) return { full_name: fork, parent: { full_name: upstream },
      owner: { login: 'publisher' }, permissions: { push: true } };
    if (url.endsWith('/git/ref/heads/main')) return { object: { sha: base } };
    if (url.includes('/git/ref/heads/qodo-release/')) return { object: { sha: branch } };
    if (url.includes('/contents/')) {
      const path = paths.find(p => url.includes(`/contents/${p}?`));
      const content = (url.endsWith(head) ? branchFiles : files)[paths.indexOf(path)];
      return { encoding: 'base64', content: Buffer.from(content).toString('base64') };
    }
    if (url.includes('/pulls?state=open')) return pulls.filter(pr => pr.state === 'open');
    if (url.includes('/pulls?head=')) return pulls.filter(pr => `refs/heads/${pr.head.ref}` === ref);
    if (url.includes('/issues/9/events?')) return events;
    if (url.includes('matching-refs')) return branch ? [{ ref, object: { sha: branch } }] : [];
    if (url.endsWith('/git/refs')) {
      actions.push('branch');
      branch = body.sha;
      return {};
    }
    if (url.includes('/compare/')) return {
      merge_base_commit: { sha: base }, ahead_by: branch === head ? 1 : 0,
      commits: [{ sha: head, commit: { tree: { sha: head } } }], files: paths.map(filename => ({ filename })),
    };
    if (url.includes('/git/commits/')) return { tree: { sha: base } };
    if (url.endsWith('/git/trees')) return { sha: head };
    if (url === 'graphql') {
      actions.push('commit');
      assert.equal(body.variables.input.expectedHeadOid, base);
      branchFiles = body.variables.input.fileChanges.additions.map(f => Buffer.from(f.contents, 'base64').toString());
      assert.deepEqual(branchFiles, catalogUpdate(files, tag, sha));
      branch = head;
      return { data: { createCommitOnBranch: { commit: { oid: head } } } };
    }
    if (body?.state === 'closed') {
      const pr = pulls.find(item => url.endsWith(`/pulls/${item.number}`));
      actions.push(`close ${pr.number}`);
      pr.state = 'closed';
      if (body.body) pr.body = body.body;
      if (pr.number === 9) events.push({ event: 'closed', actor: { login: 'publisher' } });
      return pr;
    }
    if (url.endsWith('/pulls') && body?.base === 'main') {
      actions.push('open');
      const pr = pull('2.4.9', 9);
      pulls.push(pr);
      return pr;
    }
    if (!body && /\/pulls\/\d+$/.test(url)) return pulls.findLast(pr => url.endsWith(`/pulls/${pr.number}`));
    throw new Error(`Unexpected request: ${url}`);
  }
  return { api, actions, pulls, events, moveBranch: value => { branch = value; } };
}

test('prepare first, close older owned PRs, open one replacement, then reuse it on retry', () => {
  const { api, actions } = fixture();
  assert.match(submit({ fork, tag, sha }, api), /Submitted/);
  assert.deepEqual(actions, ['branch', 'commit', 'close 3', 'close 8', 'open']);
  actions.length = 0;
  assert.match(submit({ fork, tag, sha }, api), /Existing release PR/);
  assert.deepEqual(actions, []);
});

test('a failed replacement submission can resume after the old PRs are closed', () => {
  const { api, actions } = fixture();
  assert.throws(() => submit({ fork, tag, sha }, (url, body) => {
    if (url.endsWith('/pulls')) throw new Error('submission interrupted');
    return api(url, body);
  }), /interrupted/);
  assert.deepEqual(actions, ['branch', 'commit', 'close 3', 'close 8']);
  actions.length = 0;
  submit({ fork, tag, sha }, api);
  assert.deepEqual(actions, ['open']);
});

test('an older release cannot displace a newer pending PR', () => {
  const { api, actions, pulls } = fixture();
  pulls.push(pull('2.10.0', 10));
  assert.throws(() => submit({ fork, tag, sha }, api), /newer release/);
  assert.deepEqual(actions, []);
});

test('a retry stops before closing PRs if upstream changed the prepared branch’s Qodo pin', () => {
  const { api, actions } = fixture();
  const oldBase = 'd'.repeat(40);
  const intermediate = catalogUpdate(files, 'v2.4.5', oldBase);
  assert.throws(() => submit({ fork, tag, sha }, (url, body) => {
    if (url.includes('matching-refs')) return [{ ref: `refs/heads/qodo-release/copilot-${tag}`, object: { sha: head } }];
    if (url.includes('/compare/')) return { merge_base_commit: { sha: oldBase }, ahead_by: 1 };
    if (url.includes('/contents/') && url.endsWith(base)) {
      const index = paths.findIndex(path => url.includes(`/contents/${path}?`));
      return { encoding: 'base64', content: Buffer.from(intermediate[index]).toString('base64') };
    }
    return api(url, body);
  }), /Upstream changed the Qodo listing/);
  assert.deepEqual(actions, []);
});

test('matching published pins are idempotent; conflicting or older pins fail closed', () => {
  const published = catalogUpdate(files, tag, sha);
  assert.equal(catalogUpdate(published, tag, sha), null);
  assert.throws(() => catalogUpdate(published, tag, base), /different commit/);
  assert.throws(() => catalogUpdate(published, 'v2.4.5', sha), /downgrade/);
});

test('only the version, tag and SHA change in either upstream catalog', () => {
  const unrelated = { name: 'other', version: '0.1', extra: { untouched: true } };
  const wrap = entry => [[unrelated, entry], { name: 'market', plugins: [entry, unrelated] }]
    .map(doc => JSON.stringify(doc, null, 2) + '\n');
  const expected = { ...listing, version: '2.4.9', source: { ...listing.source, ref: tag, sha } };
  assert.deepEqual(catalogUpdate(wrap(listing), tag, sha), wrap(expected));
});

test('retry merges unrelated upstream edits but refuses conflicting changes', () => {
  const original = 'header\nkeep 1\nkeep 2\nkeep 3\nold pin\n';
  const pinned = original.replace('old pin', 'new pin');
  const newer = original.replace('header', 'new header');
  const merged = pinned.replace('header', 'new header');
  const pair = value => [value, value];
  verifyCleanMerge(pair(original), pair(pinned), pair(newer), pair(merged));
  assert.throws(() => verifyCleanMerge(pair(original), pair(pinned), pair(original.replace('old pin', 'conflict')), pair(merged)));
});

test('closes the newly opened PR if a fork writer raced creation', () => {
  const { api, actions, events, moveBranch } = fixture();
  const unverified = 'e'.repeat(40);
  assert.throws(() => submit({ fork, tag, sha }, (url, body) => {
    const result = api(url, body);
    if (url.endsWith('/pulls')) {
      result.head.sha = unverified;
      moveBranch(unverified);
    }
    return result;
  }), /head did not match/);
  assert.deepEqual(actions.slice(-2), ['open', 'close 9']);
  actions.length = 0;
  assert.throws(() => submit({ fork, tag, sha }, api));
  assert.deepEqual(actions, []);
  moveBranch(head);
  events.push({ event: 'reopened' }, { event: 'closed', actor: { login: 'maintainer' } });
  assert.throws(() => submit({ fork, tag, sha }, api), /inspect before resubmitting/);
  assert.deepEqual(actions, []);
  events.splice(1);
  assert.match(submit({ fork, tag, sha }, api), /Submitted/);
  assert.deepEqual(actions, ['open']);
});
