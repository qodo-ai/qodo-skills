import assert from 'node:assert/strict';
import { cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import test from 'node:test';
import { readYamlScalar } from '../scripts/skill-frontmatter.mjs';
import { pluginHooksFile } from '../scripts/plugin-hooks.mjs';

const root = dirname(dirname(fileURLToPath(import.meta.url)));
const skill = readFileSync(join(root, 'skills/qodo-agent-session-review/SKILL.md'), 'utf8').replace(/\r\n/g, '\n');
const frontmatter = skill.match(/^---\n([\s\S]*?)\n---/)[1];
const rawDescription = frontmatter.match(/^description: (.+)$/m)[1];
const offerSection = skill.match(/\n## When to offer a session review\n([\s\S]*?)\n## /)[1];

// Hosts pick a skill from its description alone; trials offered most when it led with the offer.
const offerWording = [/open a pull request or push a material change to one/, /ask first/,
  /docs-, comment-, formatting- or version-only change/, /fix-up push/, /no PR yet/];

test('When the description is loaded as YAML, then it keeps every word and leads with the offer moments', () => {
  const { value, error } = readYamlScalar(rawDescription);
  assert.equal(error, undefined);
  assert.equal(value, rawDescription.trim());
  assert.match(value, /^Offer this after /);
  for (const wording of offerWording) assert.match(value, wording);
  assert.ok(value.length <= 1024, `description is ${value.length} characters; hosts cap it at 1024`);
});

test('When the body is loaded, then its offer section names the same moments and exclusions', () => {
  for (const wording of [/You opened a PR/, /You pushed commits to a PR/, /material/, /docs-/, /fix-up push/, /no PR yet/]) {
    assert.match(offerSection, wording);
  }
});

test('When a plain description contains " #", then YAML drops the rest of it', () => {
  assert.deepEqual(readYamlScalar('Use for PRs, offer it after PR #175 merges.'), { value: 'Use for PRs, offer it after PR' });
  assert.deepEqual(readYamlScalar('"Use for PRs, offer it after PR #175 merges."'), { value: 'Use for PRs, offer it after PR #175 merges.' });
  assert.deepEqual(readYamlScalar("'It''s ready'"), { value: "It's ready" });
  assert.ok(readYamlScalar('Use for: PRs').error);
  assert.ok(readYamlScalar('*Use for PRs').error);
});

test('When adapters are generated, then only the Claude Code and Codex review plugins carry the offer hook', (t) => {
  const generated = mkdtempSync(join(tmpdir(), 'asr-hooks-'));
  t.after(() => rmSync(generated, { recursive: true, force: true }));
  for (const path of ['scripts', 'distribution', 'skills', 'node_modules', 'package.json', 'LICENSE']) {
    if (existsSync(join(root, path))) cpSync(join(root, path), join(generated, path), { recursive: true });
  }
  execFileSync(process.execPath, [join(generated, 'scripts/sync-adapters.mjs')], { cwd: generated, stdio: 'pipe' });
  const script = 'skills/qodo-agent-session-review/scripts/offer_hook.py';
  for (const host of ['packages/qodo-agent-session-review', 'codex-packages/qodo-agent-session-review']) {
    const { hooks } = JSON.parse(readFileSync(join(generated, host, 'hooks/hooks.json'), 'utf8'));
    const offer = (event) => hooks[event].find((entry) => entry.hooks[0].command.includes('/offer_hook.py"'));
    assert.equal(offer('PostToolUse').matcher, 'Bash', host);
    assert.match(offer('PostToolUse').hooks[0].command, /^if \[ -f "\$\{PLUGIN_ROOT:-\$CLAUDE_PLUGIN_ROOT\}\/skills\/qodo-agent-session-review\/scripts\/offer_hook\.py" \]; then .* \|\| :; break; fi; done; fi$/);
    assert.match(offer('Stop').hooks[0].command, /offer_hook\.py" --stop \|\| :; break; fi; done; fi$/);
    assert.match(offer('UserPromptSubmit').hooks[0].command, /offer_hook\.py" \|\| :; break; fi; done; fi$/);
    assert.ok(existsSync(join(generated, host, script)), `${host} ships ${script}`);
  }
  const codex = JSON.parse(readFileSync(join(generated, 'codex-packages/qodo-agent-session-review/.codex-plugin/plugin.json'), 'utf8'));
  assert.deepEqual(codex.hooks, ['./hooks/hooks.json']);
  for (const host of ['antigravity-plugins/qodo-agent-session-review', 'kiro-power-agent-session-review', 'packages/qodo',
    'packages/qodo-standards', 'codex-packages/qodo', 'codex-packages/qodo-standards']) {
    assert.ok(!existsSync(join(generated, host, 'hooks')), `${host} has no hooks`);
  }
  assert.throws(() => pluginHooksFile({ name: 'x', skills: ['qodo-agent-session-review'],
    hooks: [{ event: 'Stop', skill: 'qodo-agent-session-review', script: 'scripts/missing.py' }] }, root), /missing/);
});

test('When only python (not python3) is a working Python 3, then the generated hook still runs', (t) => {
  if (process.platform === 'win32') return t.skip('the POSIX shell launcher is exercised on Linux and macOS; Windows hosts run it through Git Bash');
  const home = mkdtempSync(join(tmpdir(), 'asr-python-'));
  t.after(() => rmSync(home, { recursive: true, force: true }));
  const real = execFileSync('python3', ['-c', 'import sys; print(sys.executable)'], { encoding: 'utf8' }).trim();
  const bin = join(home, '.local', 'bin'), plugin = join(home, 'plugin'), script = join(plugin, 'skills/x/scripts/hook.py');
  mkdirSync(bin, { recursive: true }); mkdirSync(dirname(script), { recursive: true });
  writeFileSync(join(bin, 'python3'), '#!/bin/sh\nexit 9009\n', { mode: 0o755 }); // like the Windows Store alias
  writeFileSync(join(bin, 'python'), `#!/bin/sh\nexec "${real}" "$@"\n`, { mode: 0o755 });
  writeFileSync(script, 'import sys\nprint("ran", sys.stdin.read().strip(), *sys.argv[1:])\n');
  const { hooks } = JSON.parse(pluginHooksFile({ name: 'x', displayName: 'X', skills: ['x'],
    hooks: [{ event: 'Stop', script: 'scripts/hook.py', args: ['--stop'] }] }, plugin));
  const out = execFileSync('sh', ['-c', hooks.Stop[0].hooks[0].command], { encoding: 'utf8', input: 'event',
    env: { ...process.env, HOME: home, CLAUDE_PLUGIN_ROOT: plugin, PLUGIN_ROOT: '' } });
  assert.equal(out.trim(), 'ran event --stop');
});

