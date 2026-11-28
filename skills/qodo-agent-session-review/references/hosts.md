# Hosts and prerequisite recovery

Resolve the installed skill directory from this SKILL.md, not the workspace, current directory
or CLAUDE_PLUGIN_ROOT (which may hold several skills). POSIX: `python3 -B "<skill>/scripts/launch.py"`.
PowerShell: `python -B '<skill>/scripts/launch.py'`; confirm that interpreter is Python 3.9+.
Arguments are passed directly, without shell evaluation. Keep the server process alive in the
host's supported background session; do not use a process timeout that kills an active review.
Use a local desktop host that can open the browser. If automatic opening fails, restart from
that host after fixing its browser association; the printed URL alone cannot authorize a browser.
Do not expose the ephemeral browser access key. Headless browser handoff is not qualified in V1.

The launcher probes the installed `qodo` command, then `qodo read whoami`, then `qodo read tools`.
It never logs in, installs dependencies, or updates. Read its gate-specific error. Use qodo-setup
for an authorized setup. A CLI below 2.x needs explicit major-install authorization; a failed
version parse is not permission to upgrade. Never print credentials or update-origin URLs.
When PATH lacks the CLI, the launcher also checks the existing `QODO_HOME/bin` (default
`~/.qodo/bin`). An explicit `QODO_AGENT_SESSION_REVIEW_CLI` selection wins and is never replaced
silently. The legacy `REVIEW_COCKPIT_QODO` alias remains accepted.
Windows uses the native executable or invokes the official adjacent `qodo.mjs` with the
launcher's configured Node path (then PATH); dynamic arguments never pass through a batch
shell. No runtime is installed.
Preserve deployment-specific login and the recorded origin. An unavailable Python interpreter
requires user-owned installation; no nested agent, package manager or bootstrap runs on launch.

Read tools only through the CLI catalog gateway. Unsupported provider sections and failed reads
must stay visible as unavailable. Stop on permission denial rather than using another account,
gh, provider APIs, a local clone or an alternate workspace. The runtime's product mode disables
provider publication; changing configuration does not authorize bypassing it.

`review-prs` is legacy request wording. This package does not install or overwrite a review-prs
alias, standalone checkout, ~/.claude/skills root or ~/.agents/skills root. Ask to use
qodo-agent-session-review explicitly if another installed skill owns that name.

Generation/resource retention is tested for advertised hosts; real browser/process lifetime
acceptance must be reported per host. Optional Ask Qodo requires an already available supported
host adapter; never silently install or launch another coding agent during setup.

## Offer reminder per host

The skill's description is the trigger on every host. Where the package can ship a hook,
`scripts/offer_hook.py` also reminds the agent after a PR opens or a push reaches an open
GitHub PR (and, at the end of the turn, if the question was never asked). It never starts the
review; `QODO_AGENT_SESSION_REVIEW_OFFER=off` silences it.

| Host | Offer reminder |
|---|---|
| Claude Code plugin | `hooks/hooks.json`, loaded with the plugin: `PostToolUse` on Bash, `Stop`, and `UserPromptSubmit` (so a push made before the turn began never counts). |
| Codex plugin | The same `hooks/hooks.json`, listed in `.codex-plugin/plugin.json`. Codex skips plugin hooks until the user reviews and trusts them in `/hooks`; tell the user, never bypass trust. |
| Kiro Power, Antigravity plugin, skills-only installs | Description only. These packages ship no hooks. |

Hook commands run in the host's shell (Git Bash on Windows) with the first of `python3`, `python` or
`py` that is Python 3.9 or newer, so a Windows install with only `python` works; with none, they do
nothing.
