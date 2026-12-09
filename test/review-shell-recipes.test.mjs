import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, readFileSync, renameSync, rmSync, utimesSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import test from 'node:test';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const skipCollection = process.platform === 'win32' || spawnSync('jq', ['--version']).status !== 0;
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

test('resume preserves an interrupted poll without submitting or polling again', { skip: skipCollection }, () => {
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
  test(`failed ${mode} output can be resumed without another service call`, { skip: skipCollection }, () => {
    const directory = mkdtempSync(join(tmpdir(), 'qodo-review-resume-'));
    try {
      const calls = join(directory, 'calls');
      const context = join(directory, 'context.json');
      writeFileSync(context, '{}');
      const env = { ...process.env, TMPDIR: directory, QODO_REVIEW_CONTEXT: context, CALLS: calls, MODE: mode };
      const checkout = join(directory, 'checkout');
      mkdirSync(checkout);
      assert.equal(spawnSync('git', ['init', '-q', checkout]).status, 0);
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
      const missingDirectory = spawnSync('sh', ['-c', `${stub}\n${recipe}`, 'collect'], { encoding: 'utf8', cwd: checkout, env });
      assert.equal(missingDirectory.status, 1);
      assert.match(missingDirectory.stderr, /Pass submit or the original review directory/);
      const submit = ['-c', `${stub}\ncat() { return 1; }\n${recipe}`, 'collect', 'submit', '--target', 'main', 'src/task'];
      const nested = join(checkout, 'nested');
      mkdirSync(nested);
      const wrongRoot = spawnSync('sh', submit, { encoding: 'utf8', cwd: nested, env });
      assert.equal(wrongRoot.status, 1);
      assert.match(wrongRoot.stderr, /repository root/);
      const denied = spawnSync('sh', submit, { encoding: 'utf8', cwd: checkout, env: { ...env, TMPDIR: checkout } });
      assert.equal(denied.status, 1);
      assert.match(denied.stderr, /outside the review checkout/);
      const first = spawnSync('sh', submit, { encoding: 'utf8', cwd: checkout, env });
      assert.equal(first.status, 1, first.stderr);
      const [, retained] = first.stderr.match(/^Review directory: (.+)$/m);
      const expectedCalls = [`review --context-file ${context} --async --json --target main src/task`];
      if (mode === 'polled') expectedCalls.push('sleep 3', 'review status original --json', 'sleep 7', 'review status original --json');
      assert.deepEqual(readFileSync(calls, 'utf8').trimEnd().split('\n'), expectedCalls);
      const resumed = spawnSync('sh', ['-c', `${stub}\n${recipe}`, 'collect', retained], { encoding: 'utf8', env });
      assert.equal(resumed.status, 0, resumed.stderr);
      assert.deepEqual(JSON.parse(resumed.stdout), { findings: [] });
      const [, completed] = resumed.stderr.match(/^Completed review file: (.+)$/m);
      assert.equal(completed, join(retained, mode === 'direct' ? 'submission.json' : 'result.json'));
      assert.deepEqual(JSON.parse(readFileSync(completed, 'utf8')), { findings: [] });
      assert.deepEqual(readFileSync(calls, 'utf8').trimEnd().split('\n'), expectedCalls);
      const extended = spawnSync('sh', ['-c', `${stub}\n${recipe}`, 'collect', retained, '--extended'], { encoding: 'utf8', env });
      if (mode === 'direct') {
        assert.equal(extended.status, 1);
        assert.match(extended.stderr, /no operation ID/);
      } else {
        assert.equal(extended.status, 0, extended.stderr);
        assert.deepEqual(JSON.parse(extended.stdout), { findings: [] });
        expectedCalls.push('sleep 3', 'review status original --json --extended');
        const replay = spawnSync('sh', ['-c', `${stub}\n${recipe}`, 'collect', retained, '--extended'], { encoding: 'utf8', env });
        assert.equal(replay.status, 0);
        assert.deepEqual(JSON.parse(replay.stdout), { findings: [] });
      }
      assert.deepEqual(readFileSync(calls, 'utf8').trimEnd().split('\n'), expectedCalls);
    } finally {
      rmSync(directory, { recursive: true, force: true });
    }
  });
}

test('a known transport failure allows one classified retry using the original handle', { skip: skipCollection }, () => {
  const directory = mkdtempSync(join(tmpdir(), 'qodo-known-failure-'));
  try {
    writeFileSync(join(directory, 'submission.json'), '{"operation_id":"original","poll_interval":1}');
    const transportError = '{"error":{"message":"fetch failed"},"retry_after":9}';
    const stub = `sleep() { echo "wait $1" >&2; }\nqodo() { echo "$*" >&2; printf '%s' '${transportError}'; return 1; }`;
    const recipe = setups.find(({ name }) => name === 'cli-execution.md').recipe;
    const run = (...args) => spawnSync('sh', ['-c', `${stub}\n${recipe}`, 'collect', directory, ...args], { encoding: 'utf8' });
    assert.match(run().stderr, /review status original --json/);
    assert.match(run().stderr, /Known status failure retained/);
    for (const message of ['no such review', 'Not logged in', 'review failed', 'unknown error']) {
      writeFileSync(join(directory, 'poll.failed'), JSON.stringify({ error: { message } }));
      const rejected = run('--retry-transport');
      assert.equal(rejected.status, 1);
      assert.doesNotMatch(rejected.stderr, /wait \d|review status/);
    }
    writeFileSync(join(directory, 'poll.failed'), transportError);
    assert.match(readFileSync(join(directory, 'poll.stderr'), 'utf8'), /review status original --json/);
    const diagnostics = join(directory, 'poll.stderr');
    renameSync(diagnostics, `${diagnostics}.saved`);
    mkdirSync(diagnostics);
    assert.notEqual(run('--retry-transport').status, 0);
    assert.equal(readFileSync(join(directory, 'poll.failed'), 'utf8'), transportError);
    rmSync(diagnostics, { recursive: true });
    renameSync(`${diagnostics}.saved`, diagnostics);
    const failedLink = spawnSync('sh', ['-c', `${stub}\nln() { return 1; }\n${recipe}`, 'collect', directory, '--retry-transport'], { encoding: 'utf8' });
    assert.equal(failedLink.status, 1);
    assert.doesNotMatch(failedLink.stderr, /review status/);
    assert.match(run().stderr, /Known status failure retained/);
    const interrupted = spawnSync('sh', ['-c', `${stub}\nsleep() { exit 77; }\n${recipe}`, 'collect', directory, '--retry-transport']);
    assert.equal(interrupted.status, 77);
    assert.match(run().stderr, /Known status failure retained/);
    const timeoutError = '{"error":{"message":"The operation was aborted due to timeout"},"retry_after":9}';
    writeFileSync(join(directory, 'poll.failed'), timeoutError);
    const retry = run('--retry-transport');
    assert.equal(retry.status, 1);
    assert.match(retry.stderr, /wait 9\nreview status original --json/);
    assert.doesNotMatch(run('--retry-transport').stderr, /review status/);
    assert.equal(readFileSync(join(directory, 'transport-retry-used'), 'utf8'), timeoutError);
  } finally {
    rmSync(directory, { recursive: true, force: true });
  }
});

test('resume uses elapsed backoff, reports checkpoint warnings, and retains signalled status bytes', { skip: skipCollection }, () => {
  const recipe = setups.find(({ name }) => name === 'cli-execution.md').recipe;
  for (const interrupted of [false, true]) {
    const directory = mkdtempSync(join(tmpdir(), 'qodo-aged-poll-'));
    try {
      writeFileSync(join(directory, 'submission.json'), '{"operation_id":"original","poll_interval":3}');
      const pending = join(directory, 'poll.pending');
      writeFileSync(pending, '{"retry_after":60}');
      utimesSync(pending, 1, 1);
      const stub = `sleep() { exit 77; }\nqodo() { printf '{"findings":[]}'; ${interrupted ? 'return 143' : "echo 'checkpoint could not be saved' >&2"}; }`;
      const result = spawnSync('sh', ['-c', `${stub}\n${recipe}`, 'collect', directory], { encoding: 'utf8' });
      if (interrupted) {
        assert.equal(result.status, 1);
        assert.match(result.stderr, /Unclassified status exit 143/);
        assert.equal(readFileSync(join(directory, 'poll.raw'), 'utf8'), '{"findings":[]}');
      } else {
        assert.equal(result.status, 0, result.stderr);
        assert.deepEqual(JSON.parse(result.stdout), { findings: [] });
        assert.match(result.stderr, /checkpoint could not be saved/);
      }
    } finally {
      rmSync(directory, { recursive: true, force: true });
    }
  }
});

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
