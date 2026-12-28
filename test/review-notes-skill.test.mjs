import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import test from 'node:test';

const root = dirname(dirname(fileURLToPath(import.meta.url)));
const source = join(root, 'skills/qodo-review-notes');
const read = (dir, path) => readFileSync(join(dir, path), 'utf8').replace(/\r\n/g, '\n');
const main = read(source, 'SKILL.md');
const failures = read(source, 'references/notes-failures.md');

test('review-notes happy path still waits for a publication receipt', () => {
  assert.match(main, /Wait for a durable publication receipt and `ready_to_open_pr=true` before opening a new PR\./);
  assert.match(main, /This confirms that the PR notes were published\./);
  assert.match(main, /If HEAD changes after a successful publication, refresh and publish again before opening\./);
});

test('review-notes failures report once and do not stall the coding task', () => {
  assert.doesNotMatch(main, /If publication fails or HEAD changes, refresh and publish again before opening/);
  assert.match(main, /must not stall the coding task/);
  assert.match(main, /retry only[\s\S]{0,40}clearly transient error,[\s\S]{0,20}at most[\s\S]{0,10}twice/i);
  assert.match(main, /MT-AUTH-FORBIDDEN/);
  assert.match(main, /report it once and continue/);
  assert.match(main, /opening a requested PR\s+without notes/);
  assert.match(main, /Recover an unknown outcome with the same transport key/);
  assert.match(main, /retry with a new transport\s+key/);
  assert.match(main, /reconcile notes state when a notes ID or PR identity is available/);
  assert.match(failures, /retry the identical creation/);
  assert.match(main, /Bind only notes published for the HEAD used to open that PR/);
  assert.match(main, /\]\(references\/notes-failures\.md\)/);
  assert.match(failures, /Canonical retry, continuation and bind rules live in SKILL.md/);
  assert.match(failures, /new transport key/);
  assert.match(failures, /HTTP 401 or 403/);
  assert.match(failures, /open it without notes/);
});

test('review-notes failure reference is packaged with every adapter', () => {
  assert.ok(existsSync(join(source, 'references/notes-failures.md')));
  for (const adapter of ['packages/qodo', 'codex-packages/qodo', 'kiro-power', 'antigravity-plugins/qodo', 'copilot-plugins/qodo', 'kiro-crew']) {
    const installed = join(root, adapter, 'skills/qodo-review-notes');
    assert.equal(read(installed, 'references/notes-failures.md'), failures, `${adapter}: missing/stale notes-failures reference`);
    assert.match(read(installed, 'SKILL.md'), /\]\(references\/notes-failures\.md\)/);
  }
});
