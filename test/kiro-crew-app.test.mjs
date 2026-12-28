import assert from 'node:assert/strict';
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';
import Ajv2020 from 'ajv/dist/2020.js';
import { kiroCrewAppFiles, maxSkillDescription } from '../scripts/kiro-crew-app.mjs';
import { parseSkillFrontmatter } from '../scripts/skill-frontmatter.mjs';
import { stampSkillProvenance } from '../scripts/skill-provenance.mjs';

const root = fileURLToPath(new URL('../', import.meta.url));
const read = (path) => readFileSync(join(root, path), 'utf8').replace(/\r\n/g, '\n');
const json = (path) => JSON.parse(read(path));
const catalog = json('distribution/catalog.json');
const listing = json('distribution/kiro-crew.json');
const core = catalog.installPackages.find(({ name }) => name === 'qodo');
const app = json('kiro-crew/app.json');
const descriptionLine = /^description: .+$/m;

function pngHeader(path) {
  const bytes = readFileSync(join(root, path));
  assert.equal(bytes.subarray(0, 8).toString('hex'), '89504e470d0a1a0a', `${path}: not a PNG`);
  assert.ok(bytes.length < 8 * 1024 * 1024, `${path}: Crew does not serve art over 8 MiB`);
  return { width: bytes.readUInt32BE(16), height: bytes.readUInt32BE(20), colorType: bytes[25] };
}

test('the Crew app manifest carries the store listing and only declares skills', () => {
  assert.equal(app.name, 'qodo');
  assert.equal(app.displayName, 'Qodo');
  assert.equal(app.version, catalog.package.version);
  for (const field of ['description', 'tags', 'highlights', 'useCases', 'configuration']) {
    assert.deepEqual(app[field], listing[field]);
  }
  assert.deepEqual(app.skills, core.skills.map((name) => `skills/${name}`));
  for (const field of ['agents', 'backend', 'crons', 'hooks', 'mcpServers', 'permissions', 'setup', 'ui']) {
    assert.ok(!(field in app), `${field}: the README promises an app without executable code`);
  }
  assert.ok(app.links.length <= 6 && app.links.every(({ url }) => url.startsWith('https://')));
});

test('Crew skills differ from the canonical ones only in provenance and description', () => {
  assert.deepEqual(readdirSync(join(root, 'kiro-crew/skills')).sort(), [...core.skills].sort());
  for (const name of core.skills) {
    const { version } = catalog.skills.find((skill) => skill.name === name);
    const actual = read(`kiro-crew/skills/${name}/SKILL.md`);
    const expected = stampSkillProvenance(read(`skills/${name}/SKILL.md`), {
      name, version, packageName: 'qodo', distribution: 'marketplace', host: 'kirocrew',
    });
    assert.equal(actual.replace(descriptionLine, ''), expected.replace(descriptionLine, ''));
    const { description } = parseSkillFrontmatter(actual);
    assert.ok(description.length <= maxSkillDescription,
      `${name}: add a description of at most ${maxSkillDescription} characters to distribution/kiro-crew.json`);
    assert.doesNotMatch(description, /:(?:\s|$)|\s#/, `${name}: not a plain YAML scalar`);
    if (listing.skillDescriptions[name]) assert.equal(description, listing.skillDescriptions[name]);
  }
});

test('Crew provenance never resolves to the Kiro IDE or an unknown distribution', () => {
  for (const name of core.skills) {
    const text = read(`kiro-crew/skills/${name}/SKILL.md`);
    assert.match(text, /--distribution marketplace --host kirocrew/);
    assert.doesNotMatch(text, /--host kiro(?:-|\s|$)|--distribution (?!marketplace)/m);
  }
});

test('store art exists in the sizes Crew requires', () => {
  assert.deepEqual(pngHeader(`kiro-crew/${app.iconPath}`), { width: 512, height: 512, colorType: 2 });
  const hero = pngHeader(`kiro-crew/${app.heroImage}`);
  assert.equal(hero.width * 9, hero.height * 16);
  assert.ok(app.screenshots.length > 0);
  for (const path of app.screenshots) {
    const { width, height } = pngHeader(`kiro-crew/${path}`);
    assert.ok(width >= 1200 && width > height, `${path}: use a landscape image at least 1200px wide`);
  }
});

test('the Crew README covers trust, sign-in and the commands that are safe to allow', () => {
  const readme = read('kiro-crew/README.md');
  for (const text of ['kirocrew app enable qodo', 'Node.js 20.6 or later', 'Set up Qodo', 'Review my uncommitted changes',
    'project button', '`qodo --version`', '`qodo read ...`', 'redirected to a file', 'Do not allow `qodo *`']) assert.ok(readme.includes(text), text);
  for (const name of core.skills) assert.ok(readme.includes(`| \`${name}\` |`), `${name}: add it to the README table`);
  for (const [, path] of readme.matchAll(/\]\((?!https:)([^)]+)\)/g)) {
    assert.ok(existsSync(join(root, 'kiro-crew', path)), `${path}: broken README link`);
  }
  const allowed = [...read('kiro-crew/qodo-read-only.permissions.yaml').matchAll(/^ {6}- "(.+)"$/gm)].map(([, rule]) => rule);
  const qodoRules = ['qodo', '~/.qodo/bin/qodo', '$QODO_HOME/bin/qodo']
    .flatMap((command) => ['--version', 'read *', 'review status *'].map((rest) => `${command} ${rest}`));
  assert.deepEqual(allowed.sort(), ['cd *', 'sleep *', ...qodoRules].sort());
});

test('generation rejects misplaced descriptions and never blocks on a missing one', () => {
  const skill = `skills/qodo-review/SKILL.md`;
  const build = (skillDescriptions) => kiroCrewAppFiles({
    root, catalog, author: { name: 'Qodo' }, permissions: '      - "qodo read *"\n', listing: { ...listing, skillDescriptions },
    packageFiles: new Map([[skill, read(skill)]]),
  });
  assert.equal(build({}).get(skill), read(skill));
  assert.throws(() => build({ 'qodo-get-rules': 'Use for rules.' }), /outside qodo: qodo-get-rules/);
  assert.match(build({ 'qodo-review': 'Use $& to review.' }).get(skill), /^description: Use \$& to review\.$/m);
});

test('the schema rejects descriptions that would break unquoted YAML', () => {
  const validate = new Ajv2020({ strict: true }).compile(json('distribution/kiro-crew.schema.json'));
  const accepts = (text) => validate({ ...listing, skillDescriptions: { 'qodo-review': text } });
  for (const text of ['Review the following:', 'Use this: now', 'Use this:\tnow', 'Use it #now', 'Use it\t#now']) {
    assert.equal(accepts(text), false, JSON.stringify(text));
  }
  for (const text of ['Use for PR#12 at 10:30.', ...Object.values(listing.skillDescriptions)]) assert.equal(accepts(text), true, text);
});
