import assert from 'node:assert/strict';
import { cpSync, existsSync, mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import test from 'node:test';
import { pluginHooksFile } from '../scripts/plugin-hooks.mjs';

const root = dirname(dirname(fileURLToPath(import.meta.url)));
const review = JSON.parse(readFileSync(join(root, 'distribution/catalog.json'), 'utf8')).installPackages.find((p) => p.name === 'qodo-agent-session-review');
const ACTIONS = /^if \[ -f "\$\{PLUGIN_ROOT:-\$CLAUDE_PLUGIN_ROOT\}\/skills\/qodo-agent-session-review\/scripts\/actions_hook\.py" \]; then .* \|\| :; break; fi; done; fi$/;

test('When the review package is packaged, then its hooks run actions_hook.py after Bash and at Stop with Python 3.9+', () => {
  const { hooks } = JSON.parse(pluginHooksFile(review, root));
  assert.deepEqual(Object.keys(hooks).sort(), ['PostToolUse', 'Stop', 'UserPromptSubmit']); // the offer hook adds UserPromptSubmit
  assert.equal(hooks.PostToolUse[0].matcher, 'Bash');
  for (const entry of [hooks.PostToolUse[0], hooks.Stop[0]]) {
    const { command, timeout } = entry.hooks[0];
    assert.match(command, ACTIONS);
    assert.match(command, /for p in python3 python py; do if command -v "\$p" .*sys\.version_info < \(3, 9\)/);   // the first Python 3.9+, not only python3
    assert.equal(timeout, 15);
  }
  assert.throws(() => pluginHooksFile({ name: 'x', skills: ['qodo-agent-session-review'],
    hooks: [{ event: 'Stop', script: 'scripts/missing.py' }] }, root), /missing/);
});

test('When adapters are generated, then only the Claude Code and Codex review plugins carry the actions hook', (t) => {
  const generated = mkdtempSync(join(tmpdir(), 'asr-actions-hook-'));
  t.after(() => rmSync(generated, { recursive: true, force: true }));
  for (const path of ['scripts', 'distribution', 'skills', 'node_modules', 'package.json', 'LICENSE']) {
    if (existsSync(join(root, path))) cpSync(join(root, path), join(generated, path), { recursive: true });
  }
  execFileSync(process.execPath, [join(generated, 'scripts/sync-adapters.mjs')], { cwd: generated, stdio: 'pipe' });
  for (const host of ['packages/qodo-agent-session-review', 'codex-packages/qodo-agent-session-review']) {
    const { hooks } = JSON.parse(readFileSync(join(generated, host, 'hooks/hooks.json'), 'utf8'));
    assert.match(hooks.PostToolUse[0].hooks[0].command, ACTIONS, host);
    assert.match(hooks.Stop[0].hooks[0].command, ACTIONS, host);
    assert.ok(existsSync(join(generated, host, 'skills/qodo-agent-session-review/scripts/actions_hook.py')), `${host} ships actions_hook.py`);
  }
  const codex = JSON.parse(readFileSync(join(generated, 'codex-packages/qodo-agent-session-review/.codex-plugin/plugin.json'), 'utf8'));
  assert.deepEqual(codex.hooks, ['./hooks/hooks.json']);
  for (const host of ['antigravity-plugins/qodo-agent-session-review', 'kiro-power-agent-session-review', 'packages/qodo', 'codex-packages/qodo']) {
    assert.ok(!existsSync(join(generated, host, 'hooks')), `${host} has no hooks`);
  }
});
