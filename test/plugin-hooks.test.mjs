import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import test from 'node:test';
import { antigravityHooksFile, pluginHooksFile } from '../scripts/plugin-hooks.mjs';

const repository = dirname(dirname(fileURLToPath(import.meta.url)));
const CLAUDE_DENY = /^\{"hookSpecificOutput":\{"hookEventName":"PreToolUse","permissionDecision":"deny","permissionDecisionReason":"The Gate hook could not run/;
const AGY_DENY = /^\{"decision":"deny","reason":"The Gate hook could not run/;

function pluginRoot(t, script) {
  const root = mkdtempSync(join(tmpdir(), 'plugin-hooks-'));
  t.after(() => rmSync(root, { recursive: true, force: true }));
  mkdirSync(join(root, 'skills', 'qodo-gate', 'scripts'), { recursive: true });
  if (script !== undefined) writeFileSync(join(root, 'skills', 'qodo-gate', 'scripts', 'gate.py'), script);
  return root;
}

function pkg(hook) {
  return { name: 'qodo-gate', displayName: 'Gate', skills: ['qodo-gate'], hooks: [{ script: 'scripts/gate.py', ...hook }] };
}

function run(command, env) {
  return execFileSync('sh', ['-c', command], { env: { ...process.env, ...env }, encoding: 'utf8' }).trim();
}

const PRE = { event: 'PreToolUse', matcher: 'Bash', failClosed: true, antigravity: { matcher: 'run_command' } };
const ECHO = 'import os\nprint("ran", os.environ.get("QODO_PLUGIN_HOST", "-"))\n';

test('When a fail-closed PreToolUse hook script runs, then its own output is the answer', (t) => {
  const root = pluginRoot(t, ECHO);
  const claude = JSON.parse(pluginHooksFile(pkg(PRE), root)).hooks.PreToolUse[0];
  assert.equal(claude.matcher, 'Bash');
  assert.equal(run(claude.hooks[0].command, { PLUGIN_ROOT: root }), 'ran -');
  const agy = JSON.parse(antigravityHooksFile(pkg(PRE), root))['qodo-gate'].PreToolUse[0];
  assert.equal(agy.matcher, 'run_command');
  assert.equal(execFileSync('sh', ['-c', agy.hooks[0].command], { cwd: root, encoding: 'utf8' }).trim(), 'ran antigravity');
});

test('When a fail-closed hook cannot run its script, then each host gets a deny in its own format', (t) => {
  const root = pluginRoot(t, ECHO);
  const claude = JSON.parse(pluginHooksFile(pkg(PRE), root)).hooks.PreToolUse[0].hooks[0].command;
  const agy = JSON.parse(antigravityHooksFile(pkg(PRE), root))['qodo-gate'].PreToolUse[0].hooks[0].command;
  rmSync(join(root, 'skills', 'qodo-gate', 'scripts', 'gate.py'));   // moved or deleted after install
  assert.match(run(claude, { PLUGIN_ROOT: root }), CLAUDE_DENY);
  assert.match(run(agy, { PLUGIN_ROOT: root }), AGY_DENY);
  writeFileSync(join(root, 'skills', 'qodo-gate', 'scripts', 'gate.py'), 'raise SystemExit(3)\n');
  assert.match(run(claude, { PLUGIN_ROOT: root }), CLAUDE_DENY);
  assert.match(run(agy, { PLUGIN_ROOT: root }), AGY_DENY);
  // Output written before a failure is dropped, so the host reads exactly one deny object.
  writeFileSync(join(root, 'skills', 'qodo-gate', 'scripts', 'gate.py'), 'print(\'{"decision": "allow"}\')\nraise SystemExit(1)\n');
  for (const [command, deny] of [[claude, CLAUDE_DENY], [agy, AGY_DENY]]) {
    const output = run(command, { PLUGIN_ROOT: root });
    assert.match(output, deny);
    assert.doesNotThrow(() => JSON.parse(output));
  }
});

test('When a fail-closed hook script reads the host payload, then it receives stdin', (t) => {
  const root = pluginRoot(t, 'import sys\nprint(sys.stdin.read().strip())\n');
  const command = JSON.parse(pluginHooksFile(pkg(PRE), root)).hooks.PreToolUse[0].hooks[0].command;
  const output = execFileSync('sh', ['-c', command], { env: { ...process.env, PLUGIN_ROOT: root }, input: '{"tool_name":"Bash"}', encoding: 'utf8' });
  assert.equal(output.trim(), '{"tool_name":"Bash"}');
});

test('When a hook is not fail-closed, then a missing or failing script allows the call silently', (t) => {
  const root = pluginRoot(t, 'raise SystemExit(3)\n');
  const command = JSON.parse(pluginHooksFile(pkg({ event: 'PreToolUse', matcher: 'Bash' }), root)).hooks.PreToolUse[0].hooks[0].command;
  assert.equal(run(command, { PLUGIN_ROOT: root }), '');
  rmSync(join(root, 'skills', 'qodo-gate', 'scripts', 'gate.py'));
  assert.equal(run(command, { PLUGIN_ROOT: root }), '');
});

test('When hooks are declared wrongly, then packaging stops with the reason', (t) => {
  const root = pluginRoot(t, ECHO);
  assert.throws(() => pluginHooksFile(pkg({ event: 'Stop', failClosed: true }), root), /failClosed applies only to PreToolUse/);
  assert.throws(() => antigravityHooksFile(pkg({ event: 'UserPromptSubmit', antigravity: {} }), root), /no UserPromptSubmit hook/);
  assert.throws(() => antigravityHooksFile(pkg({ event: 'PreToolUse', antigravity: {} }), root), /needs matcher/);
  assert.throws(() => antigravityHooksFile(pkg({ event: 'Stop', antigravity: { matcher: 'x' } }), root), /takes no matcher/);
  assert.throws(() => pluginHooksFile(pkg({ event: 'Stop', script: 'scripts/missing.py' }), root), /missing/);
  assert.equal(antigravityHooksFile(pkg({ event: 'Stop' }), root), undefined);
  const stop = JSON.parse(antigravityHooksFile(pkg({ event: 'Stop', antigravity: {} }), root))['qodo-gate'].Stop[0];
  assert.equal(stop.type, 'command');   // Antigravity Stop handlers are flat, without a matcher group
});

test('When a catalog package declares hooks, then each host plugin carries them and Kiro does not', (t) => {
  const generated = mkdtempSync(join(tmpdir(), 'plugin-hooks-sync-'));
  t.after(() => rmSync(generated, { recursive: true, force: true }));
  for (const path of ['scripts', 'distribution', 'skills', 'node_modules', 'package.json', 'LICENSE']) {
    if (existsSync(join(repository, path))) cpSync(join(repository, path), join(generated, path), { recursive: true });
  }
  const catalogPath = join(generated, 'distribution/catalog.json');
  const catalog = JSON.parse(readFileSync(catalogPath, 'utf8'));
  const target = catalog.installPackages.find((entry) => entry.name === 'qodo-agent-session-review');
  target.hooks = [{ event: 'PreToolUse', matcher: 'Bash', script: 'scripts/launch.py', failClosed: true, antigravity: { matcher: 'run_command' } }];
  writeFileSync(catalogPath, JSON.stringify(catalog, null, 2));
  execFileSync(process.execPath, [join(generated, 'scripts/sync-adapters.mjs')], { cwd: generated, stdio: 'pipe' });
  for (const host of ['packages/qodo-agent-session-review', 'codex-packages/qodo-agent-session-review']) {
    const { hooks } = JSON.parse(readFileSync(join(generated, host, 'hooks/hooks.json'), 'utf8'));
    assert.equal(hooks.PreToolUse[0].matcher, 'Bash', host);
  }
  const agyRoot = join(generated, 'antigravity-plugins/qodo-agent-session-review');
  const agy = JSON.parse(readFileSync(join(agyRoot, 'hooks.json'), 'utf8'))['qodo-agent-session-review'];
  assert.equal(agy.PreToolUse[0].matcher, 'run_command');
  assert.ok(existsSync(join(agyRoot, 'skills/qodo-agent-session-review/scripts/launch.py')), 'Antigravity ships the hook script');
  assert.match(readFileSync(join(agyRoot, 'README.md'), 'utf8'), /adds lifecycle hooks \(hooks\.json\)/);
  assert.ok(!existsSync(join(generated, 'kiro-power-agent-session-review/hooks')), 'Kiro has no hooks');
  assert.ok(!existsSync(join(generated, 'antigravity-plugins/qodo/hooks.json')), 'packages without hooks get none');
});
