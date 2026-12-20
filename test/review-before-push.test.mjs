import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import test from 'node:test';

const suite = join(dirname(fileURLToPath(import.meta.url)), 'review-before-push');
const python = process.env.REVIEW_BEFORE_PUSH_PYTHON || 'python3';

// The gate and its hook commands are POSIX-only; Windows has not been validated.
test('When the review-before-push gate suite runs, then every Python test passes', { skip: process.platform === 'win32' && 'POSIX-only gate' }, () => {
  const result = spawnSync(python, ['-m', 'unittest', 'discover', '-s', suite, '-t', suite], {
    cwd: suite, encoding: 'utf8', env: { ...process.env, PYTHONDONTWRITEBYTECODE: '1' }, timeout: 300_000,
  });
  assert.equal(result.status, 0, `${result.stdout}\n${result.stderr}`);
  assert.match(result.stderr, /^Ran [1-9]\d* tests/m);
});
