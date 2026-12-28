# Compatibility contract

## Delivery matrix

| Host class | Install/update owner | Qodo package source |
|---|---|---|
| Claude Code official listing | Claude marketplace | `packages/qodo` |
| Codex official listing | Codex marketplace/portal | `codex-packages/qodo` |
| Kiro official listing | Kiro Powers tracking `main` | `kiro-power` |
| Kiro Crew app (not listed yet) | Kiro Crew App Store or local app directory | `kiro-crew` |
| Antigravity native plugin (host acceptance pending) | Antigravity CLI or explicit manual directory replacement | `antigravity-plugins/qodo` |
| Compatible host without a listing | skills.sh | canonical `skills/` |

`qodo-standards` is a separate optional package on every surface. It is never included in core
install or update operations.

## Runtime compatibility

The current package declares `runtime.minimumCliVersion` in `distribution/catalog.json`; every
canonical skill repeats that value in an unadorned `qodo --version` gate before it sends newer
provenance flags. Skills require a compatible Qodo CLI that supports:

- `qodo read whoami --json`;
- `qodo read tools [<group> [<tool>]] --json`;
- the fail-closed `qodo read <group> <tool>` gateway for cached catalog entries explicitly marked
  non-mutating;
- provenance flags `--skill`, `--skill-version`, `--distribution`, and `--host`;
- non-fatal `QODO_NOTICE` output on stderr.

Skills must discover exact tool names and schemas at runtime. Examples in a skill are illustrative;
the cached catalog is authoritative for the current account and workspace.

The Kiro Power's generated `qodo-read-only.permissions.yaml` contains only exact version probes and the
stable `qodo read *` prefix for supported executable spellings. The Kiro Crew copy also allows
`cd *`, `sleep *` and `qodo review status *`. Each is a user-reviewed template,
never an automatically applied permission mutation. New read tools require no permission-template
change: they become reachable only when the runtime catalog explicitly marks them non-mutating.

## Release compatibility rules

These rules apply to prepared releases. Ordinary source PRs leave versions and generated
packages unchanged; CI validates a temporary release preview. After merge, the bot-owned
release PR updates versions and regenerates every provider projection before publication.

1. A workflow-body change increments that skill version.
2. Any skill change increments the package version and regenerates all provider projections.
3. Generated packages contain the full canonical workflow and match its release version.
4. A core update cannot add Qodo Standards.
5. A provider identity/source migration is backward compatible only when it upgrades the existing
   listing in place and does not create a duplicate skill identity.
6. The CLI and skill release independently. A skill that raises `minimumCliVersion` must ship the
   compatible CLI first, probe without new flags, and degrade to the runtime's recorded update
   origin without misclassifying incompatibility as an authentication failure.
7. Rollback is a new immutable patch, never mutation of a published tag or asset.
8. Every distribution exposes exactly its package's canonical skill names. Starting with package
   v2.0.0, the `qodo-pr-resolver` compatibility skill is removed; update existing prompts to
   `qodo-review-resolver`. Historical CLI receipt aliases remain migration metadata and do not
   create additional skills.

## Acceptance

For each selected provider, release evidence must include:

- provider-visible version and source commit/path (Kiro tracks `main`; record its observed commit separately from immutable release pins);
- fresh install;
- upgrade from the currently published Qodo version;
- exactly four canonical core skill entries after core-only install, with matching names across
  distributions;
- Qodo Standards absent until explicitly installed;
- login/setup, one read workflow, and one approval-gated write workflow;
- host-owned update followed by a new session;
- no duplicate or shadowed copy from an earlier distribution channel.

For skills.sh, repeat the same behavioral checks on representative detected agents and verify both
project/global scope, multi-agent selection, exact package membership, update without broadening,
and preservation of user edits.

For Antigravity, record the source release tag/commit from the plugin README instead of expecting
a manifest version or public listing. Test CLI and IDE/2.0 separately using the
[native acceptance checklist](antigravity.md#maintainer-acceptance-checklist). Packaging tests do
not establish host runtime support, update notices, or automatic migration from skills.sh.
