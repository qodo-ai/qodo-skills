import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import test from 'node:test';
import { readYamlScalar } from '../scripts/skill-frontmatter.mjs';

const root = dirname(dirname(fileURLToPath(import.meta.url)));
const skill = readFileSync(join(root, 'skills/qodo-agent-session-review/SKILL.md'), 'utf8').replace(/\r\n/g, '\n');
const frontmatter = skill.match(/^---\n([\s\S]*?)\n---/)[1];
const rawDescription = frontmatter.match(/^description: (.+)$/m)[1];
const offerSection = skill.match(/\n## When to offer a session review\n([\s\S]*?)\n## /)[1];

// Hosts pick a skill from its description alone, so the offer moments must survive YAML loading.
const offerWording = [/[Oo]ffer (it|this)/, /PR/];

test('When the description is loaded as YAML, then it keeps every word and the offer moments', () => {
  const { value, error } = readYamlScalar(rawDescription);
  assert.equal(error, undefined);
  assert.equal(value, rawDescription.trim());
  for (const wording of offerWording) assert.match(value, wording);
  assert.ok(value.length <= 1024, `description is ${value.length} characters; hosts cap it at 1024`);
});

test('When the body is loaded, then its offer section names the PR moments and the docs-only exclusion', () => {
  for (const wording of [/PR/, /[Mm]aterial/, /docs-/]) assert.match(offerSection, wording);
});

test('When a plain description contains " #", then YAML drops the rest of it', () => {
  assert.deepEqual(readYamlScalar('Use for PRs, offer it after PR #175 merges.'), { value: 'Use for PRs, offer it after PR' });
  assert.deepEqual(readYamlScalar('"Use for PRs, offer it after PR #175 merges."'), { value: 'Use for PRs, offer it after PR #175 merges.' });
  assert.deepEqual(readYamlScalar("'It''s ready'"), { value: "It's ready" });
  assert.ok(readYamlScalar('Use for: PRs').error);
  assert.ok(readYamlScalar('*Use for PRs').error);
});
