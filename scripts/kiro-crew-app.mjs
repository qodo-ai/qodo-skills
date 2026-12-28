/** Project the core package into a Kiro Crew app: app.json, store art, README and skills. */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';

export const kiroCrewRoot = 'kiro-crew';
// The CLI rewrites `kiro-*` hosts to the Kiro IDE and drops provenance for distributions it does
// not know, so Crew is `marketplace` plus a host without the hyphen. See docs/kiro-crew.md.
export const kiroCrewHost = 'kirocrew';
/** Crew recommends skill descriptions under 200 characters and shows an agent at most 300. */
export const maxSkillDescription = 200;

/**
 * Add what one review repeats: agents run `cd <repo> && qodo ...` and `sleep 10 && qodo review status`,
 * and Kiro checks each part of a chained command on its own. Submitting a review still asks.
 */
export function kiroCrewPermissions(profile) {
  const reads = [...profile.matchAll(/^ {6}- "(.+) read \*"$/gm)].map(([, command]) => command);
  if (!reads.length) throw new Error('Kiro permission profile has no read rules');
  const extra = ['cd *', 'sleep *', ...reads.map((command) => `${command} review status *`)];
  return `${profile.trimEnd()}\n${extra.map((rule) => `      - ${JSON.stringify(rule)}\n`).join('')}`;
}

const art = {
  iconPath: 'assets/icon.png',
  heroImage: 'assets/hero.png',
  screenshots: ['assets/screenshot-review.png'],
};

function withDescription(name, content, description) {
  const end = content.indexOf('\n---', 4);
  const current = content.slice(0, end).match(/^description: (.+)$/m)?.[1];
  if (!current) throw new Error(`${name}: SKILL.md needs a single-line description`);
  // Without a Crew description, keep the full text so that a new skill cannot block a release.
  // test/kiro-crew-app.test.mjs enforces the limit in the pull request that adds the skill.
  if (!description) return content;
  return content.slice(0, end).replace(/^description: .+$/m, () => `description: ${description}`) + content.slice(end);
}

function manifest(pkg, listing, skills, author) {
  return {
    name: listing.name,
    version: pkg.version,
    displayName: listing.displayName,
    description: listing.description,
    author: author.name,
    license: pkg.license,
    tags: listing.tags,
    highlights: listing.highlights,
    useCases: listing.useCases,
    configuration: listing.configuration,
    links: [
      { label: 'Website', url: pkg.homepage },
      { label: 'Support', url: pkg.supportUrl },
      { label: 'Privacy', url: pkg.privacyPolicyUrl },
      { label: 'Terms', url: pkg.termsOfServiceUrl },
    ],
    ...art,
    skills: skills.map((name) => `skills/${name}`),
  };
}

function readme(catalog, listing) {
  const { package: pkg, runtime } = catalog;
  return `# ${listing.displayName} for Kiro Crew

${listing.description}

![A Qodo review in a Kiro Crew chat](${art.screenshots[0]})

## Get started

1. **Install and trust the app.** Crew blocks every third-party app until you trust it. When you
   enable ${listing.displayName}, Crew asks you to trust this app alone. From a terminal, enable it with
   \`kirocrew app enable ${listing.name}\` after you trust it in the dashboard. The trust prompt shows
   every third-party app the same basic list, including code access that this app does not use.
2. **Set up Qodo.** You need Node.js 20.6 or later on your PATH. In a new chat, ask \`Set up Qodo\`.
   The agent installs the Qodo Agentic Toolbox CLI if it is missing and opens the sign-in page. If you
   already use version ${runtime.minimumCliVersion} or newer of the CLI on this machine, your sign-in carries over.
3. **Run a review.** In a dashboard chat, use the project button below the message box to choose
   your Git repository. Then ask \`Review my uncommitted changes\`. The commit you compare against must
   already be pushed to your Git provider, and your Qodo account needs access to the repository. Your
   own changes can stay local.

A chat without a project works in Crew's own folder, not in your repository.

Use the dashboard. An agent in a terminal chat (\`kirocrew chat\`) does not get the list of installed
skills and can answer without Qodo. There, name the skill and the repository: \`Use the qodo-review
skill to review my uncommitted changes in /path/to/repository\`.

If your organization uses Qodo on-premises, get the installation command from the Home page of your
Qodo portal and the sign-in command from your administrator.

## What you can ask

| Ask | Skill |
| --- | --- |
| Review my uncommitted changes | \`qodo-review\` |
| What did Qodo flag on this pull request? | \`qodo-review-resolver\` |
| How does this service work, and what depends on it? | \`qodo-codebase-wisdom\` |
| Save the decisions behind this change for its reviewers | \`qodo-review-notes\` |
| Set up Qodo | \`qodo-setup\` |

To choose a skill yourself, type \`$\` and its name in the message, for example \`$qodo-review\`.

## Which commands to allow

In Normal mode, Crew asks before commands it does not treat as read-only, so one review asks
several times. These are the only commands to consider allowing permanently:

| Command | Why |
| --- | --- |
| \`${runtime.command} --version\` | Prints the installed version |
| \`${runtime.readCommand} ...\` | Runs only the tools that Qodo marks as read-only |
| \`${runtime.command} review status ...\` | Collects the result of a review that is already running |
| \`cd ...\`, \`sleep ...\` | Agents chain these with the commands above, and Crew checks every command in a chain |

Keep approving everything else yourself:

- \`${runtime.command} review\` without \`status\` sends your changes to Qodo and can use Qodo credits.
- Any other \`${runtime.command}\` command can change data, such as the status of a finding.
- Do not allow \`${runtime.command} *\`. It covers all of the above.

To allow them, copy the rules from
[\`qodo-read-only.permissions.yaml\`](qodo-read-only.permissions.yaml) into
\`~/.kiro/settings/permissions.yaml\`. The app never edits that file. Before you add the rules, know
what they do:

- A command that matches a rule runs without Crew's own checks, in every chat.
- A chain or pipe runs without asking only when the rules allow every command in it. For example,
  \`cd ... && ${runtime.readCommand} ...\` runs, but Crew asks if any other command is added.
- Crew does not ask when the output of an allowed command is redirected to a file, for example
  \`${runtime.readCommand} ... > notes.json\`. An allowed command can therefore overwrite any file the
  agent can write. If that matters to you, do not add the rules.

## What the app contains

The app contains only skills and no executable code: no install script, hook, backend, MCP server or
scheduled job. The Qodo Agentic Toolbox CLI is a separate program and is not bundled. It handles sign-in and
all communication with Qodo.

Agents run in Crew's sandbox. Its strict setting hides credential folders such as \`~/.config/gh\`,
so GitHub CLI steps can fail there.

## Support

- [Support](${pkg.supportUrl})
- [Privacy policy](${pkg.privacyPolicyUrl})
- [Terms of service](${pkg.termsOfServiceUrl})

Generated from [Qodo skills](${pkg.repository}) v${pkg.version}. Report changes there instead of editing these files.
`;
}

/** `packageFiles` is the generated core package; only its stamped skills are reused. */
export function kiroCrewAppFiles({ root, catalog, listing, author, packageFiles, permissions }) {
  const pkg = catalog.package;
  const { skills } = catalog.installPackages.find((entry) => entry.name === listing.package);
  const unknown = Object.keys(listing.skillDescriptions).filter((name) => !skills.includes(name));
  if (unknown.length) throw new Error(`kiro-crew.json describes skills outside ${listing.package}: ${unknown.join(', ')}`);
  const files = new Map([
    ['app.json', `${JSON.stringify(manifest(pkg, listing, skills, author), null, 2)}\n`],
    ['LICENSE', readFileSync(join(root, 'LICENSE'), 'utf8')],
    ['README.md', readme(catalog, listing)],
    ['qodo-read-only.permissions.yaml', kiroCrewPermissions(permissions)],
  ]);
  for (const path of [art.iconPath, art.heroImage, ...art.screenshots]) {
    files.set(path, readFileSync(join(root, 'distribution', 'assets', 'kiro-crew', path.slice('assets/'.length))));
  }
  for (const [path, content] of packageFiles) {
    const name = path.match(/^skills\/([^/]+)\//)?.[1];
    if (!name) continue;
    files.set(path, path === `skills/${name}/SKILL.md`
      ? withDescription(name, content, listing.skillDescriptions[name]) : content);
  }
  return files;
}
