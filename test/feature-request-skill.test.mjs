import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import test from 'node:test';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const text = readFileSync(join(root, 'skills/qodo-feature-request/SKILL.md'), 'utf8');
const catalog = JSON.parse(readFileSync(join(root, 'distribution/catalog.json'), 'utf8'));
const skill = catalog.skills.find(({ name }) => name === 'qodo-feature-request');
const core = catalog.installPackages.find(({ name }) => name === 'qodo');

test('feature-request skill is in the default package at its initial version', () => {
  assert.equal(skill.version, '1.0.0');
  assert.equal(skill.recommended, true);
  assert.ok(skill.defaultPrompt.includes('$qodo-feature-request'));
  assert.ok(skill.shortDescription.length <= 80);
  assert.ok(skill.defaultPrompt.length <= 128);
  assert.ok(core.skills.includes('qodo-feature-request'));
  assert.equal(core.default, true);
});

test('feature-request skill follows the card contract and the consent rules', () => {
  assert.match(text, /Qodo CLI \*\*2\.0\.0 or newer\*\*/);
  assert.match(text, /^qodo --version$/m);
  assert.ok(text.includes(
    'qodo read whoami --json --skill qodo-feature-request --skill-version 1.0.0 --distribution skills-sh',
  ));
  assert.ok(text.indexOf('qodo --version') < text.indexOf('--skill qodo-feature-request'));
  for (const name of ['feature-request-propose', 'feature-request-resolve', 'card_id']) {
    assert.ok(text.includes(name), name);
  }
  assert.match(text, /Propose takes `draft`/);
  assert.match(text, /1–2000 characters/);
  assert.ok(!text.includes('proposed_solution'));
  assert.match(text, /set `idempotency_key` to that same `card_id`/);
  assert.match(text, /feature_flags\.in_chat_feature_request_card/);
  for (const action of ['accept', 'decline', 'cancel']) assert.ok(text.includes(`\`${action}\``), action);
  assert.match(text, /is present only for accept/);
  assert.match(text, /There is no\s+separate edit action/);
  assert.match(text, /at most once per product gap/);
  assert.match(text, /Do not offer it for a bug/);
  assert.match(text, /Leave out code, file\s+contents/);
  assert.match(text, /You never\s+choose Send/);
  assert.match(text, /A bare yes, ok, sure, looks good, or an emoji is not Send/);
  assert.match(text, /Edit means change the draft to the text they asked for/);
  assert.match(text, /Drop, decline, and cancel close that topic/);
  assert.match(text, /let the person use that form/);
  assert.match(text, /print the returned `message` word for word/);
  assert.match(text, /tool\.feature-request/);
  assert.match(text, /Only `sent` means Qodo\s+received the request/);
  assert.match(text, /## Report the result\n/);
  assert.ok(!text.includes('qodo --version --skill'));
});
