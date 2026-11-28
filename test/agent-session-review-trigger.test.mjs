import assert from 'node:assert/strict';
import { cpSync, existsSync, mkdtempSync, readFileSync, rmSync } from 'node:fs';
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
const offerWording = [/open a pull request or push commits to one/, /ask first/, /only docs, comments or formatting/, /no PR exists yet/];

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
    assert.equal(hooks.PostToolUse[0].matcher, 'Bash', host);
    assert.match(hooks.PostToolUse[0].hooks[0].command, /^if \[ -f "\$\{PLUGIN_ROOT:-\$CLAUDE_PLUGIN_ROOT\}\/skills\/qodo-agent-session-review\/scripts\/offer_hook\.py" \]; then .* \|\| :; fi$/);
    assert.match(hooks.Stop[0].hooks[0].command, /offer_hook\.py" --stop \|\| :; fi$/);
    assert.match(hooks.UserPromptSubmit[0].hooks[0].command, /offer_hook\.py" \|\| :; fi$/);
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
