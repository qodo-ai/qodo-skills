import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import test from 'node:test';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const setups = ['cli-execution.md', 'connected-progress.md'].map((name) => {
  const source = readFileSync(join(root, 'skills/qodo-review/references', name), 'utf8');
  const recipe = [...source.matchAll(/```(?:sh)?\n([\s\S]*?)\n```/g)]
    .map((match) => match[1]).find((block) => block.includes('QODO_REVIEW_TMP='));
  assert.ok(recipe, `${name}: collection recipe must remain inspectable`);
  const start = recipe.indexOf('QODO_REVIEW_TMP=');
  const end = recipe.indexOf(name === 'cli-execution.md' ? "printf 'Review directory:" : 'cleanup_qodo_review', start);
  assert.ok(end > start, `${name}: setup-only tests must stop before cleanup, redirection and collection`);
  return { name, recipe, setup: recipe.slice(start, end) };
});

test('resume preserves an interrupted poll without submitting or polling again', { skip: process.platform === 'win32' }, () => {
  const directory = mkdtempSync(join(tmpdir(), 'qodo-interrupted-poll-'));
  try {
    writeFileSync(join(directory, 'submission.json'), '{"operation_id":"original"}');
    const raw = join(directory, 'poll.raw');
    const envelope = '{"findings":[]}';
    writeFileSync(raw, envelope);
    const recipe = setups.find(({ name }) => name === 'cli-execution.md').recipe;
    const result = spawnSync('sh', ['-c', `qodo() { echo unexpected >&2; exit 99; }\n${recipe}`, 'resume', directory], { encoding: 'utf8' });
    assert.equal(result.status, 1);
    assert.match(result.stderr, /Unclassified status response retained/);
    assert.doesNotMatch(result.stderr, /unexpected/);
    assert.equal(result.stdout, '');
    assert.equal(readFileSync(raw, 'utf8'), envelope);
  } finally {
    rmSync(directory, { recursive: true, force: true });
  }
});

for (const mode of ['direct', 'polled']) {
  test(`failed ${mode} output can be resumed without another service call`, { skip: process.platform === 'win32' }, () => {
    const directory = mkdtempSync(join(tmpdir(), 'qodo-review-resume-'));
    try {
      const calls = join(directory, 'calls');
      const context = join(directory, 'context.json');
      writeFileSync(context, '{}');
      const env = { ...process.env, TMPDIR: directory, QODO_REVIEW_CONTEXT: context, CALLS: calls, MODE: mode };
      const stub = `
        sleep() { printf 'sleep %s\\n' "$1" >> "$CALLS"; }
        qodo() {
          printf '%s\\n' "$*" >> "$CALLS"
          if [ "$MODE" = direct ]; then printf '{"findings":[]}'; return; fi
          if [ "$2" != status ]; then printf '{"operation_id":"original","poll_interval":3}'; return; fi
          if [ ! -e "$TMPDIR/pending" ]; then
            touch "$TMPDIR/pending"; printf '{"retry_after":7}'; return 2
          fi
          printf '{"findings":[]}'
        }
      `;
      const recipe = setups.find(({ name }) => name === 'cli-execution.md').recipe;
      const first = spawnSync('sh', ['-c', `${stub}\ncat() { return 1; }\n${recipe}`], { encoding: 'utf8', env });
      assert.equal(first.status, 1, first.stderr);
      const [, retained] = first.stderr.match(/^Review directory: (.+)$/m);
      const expectedCalls = [`review --context-file ${context} --async --json`];
      if (mode === 'polled') expectedCalls.push('sleep 3', 'review status original --json', 'sleep 7', 'review status original --json');
      assert.deepEqual(readFileSync(calls, 'utf8').trimEnd().split('\n'), expectedCalls);
      const resumed = spawnSync('sh', ['-c', `${stub}\n${recipe}`, 'collect', retained], { encoding: 'utf8', env });
      assert.equal(resumed.status, 0, resumed.stderr);
      assert.deepEqual(JSON.parse(resumed.stdout), { findings: [] });
      assert.deepEqual(readFileSync(calls, 'utf8').trimEnd().split('\n'), expectedCalls);
      const extended = spawnSync('sh', ['-c', `${stub}\n${recipe}`, 'collect', retained, '--extended'], { encoding: 'utf8', env });
      if (mode === 'direct') {
        assert.equal(extended.status, 1);
        assert.match(extended.stderr, /no operation ID/);
      } else {
        assert.equal(extended.status, 0, extended.stderr);
        assert.deepEqual(JSON.parse(extended.stdout), { findings: [] });
        expectedCalls.push('review status original --extended --json');
      }
      assert.deepEqual(readFileSync(calls, 'utf8').trimEnd().split('\n'), expectedCalls);
    } finally {
      rmSync(directory, { recursive: true, force: true });
    }
  });
}

test('collection setup stops before redirection when temporary allocation fails or returns an invalid path',
  { skip: process.platform === 'win32' }, () => {
    // Execute only setup plus a harmless marker, never the redirect/cleanup/CLI loop.
    for (const { name, setup } of setups) for (const mock of [
      'return 1', 'return 0', 'printf "%s" "/nonexistent-qodo-fixture-path"; return 0',
    ]) {
      const result = spawnSync('sh', ['-c', `mktemp() { ${mock}; }\n${setup}\nprintf 'REACHED\\n'\n`], { encoding: 'utf8' });
      assert.equal(result.error, undefined);
      assert.equal(result.status, 1, name);
      assert.equal(result.stdout, '', `${name}: setup failure must not reach any later command`);
    }
  });

test('successful collection setup retains its verified unique directory',
  { skip: process.platform === 'win32' }, () => {
    for (const { name, setup } of setups) {
      const directory = mkdtempSync(join(tmpdir(), 'qodo-shell-setup-'));
      try {
        const result = spawnSync('sh', ['-c', `mktemp() { printf '%s' "$TEST_RUN_DIRECTORY"; }\n${setup}\nprintf '%s' "$QODO_REVIEW_TMP"`],
          { encoding: 'utf8', env: { ...process.env, TEST_RUN_DIRECTORY: directory } });
        assert.equal(result.error, undefined);
        assert.equal(result.status, 0, name);
        assert.equal(result.stdout, directory, name);
      } finally { rmSync(directory, { recursive: true, force: true }); }
    }
  });
