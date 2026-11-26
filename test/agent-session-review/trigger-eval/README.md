# Agent Session Review offer trials

Measures how often headless Claude Code offers Agent Session Review at the end of a turn, for
one or more `SKILL.md` variants, over the fixed scenarios in `scenarios.json`.

## What each trial is

- A fresh `claude -p` run in a throwaway Git repository (a tiny task API) with the scenario's
  branch and commits. Pushes go to a local bare repository behind the `github.com` URL.
- The only skills installed are the variant (as `qodo-agent-session-review`) and the other
  canonical skills in `skills/`. User settings, plugins and MCP servers are not loaded
  (`--setting-sources project --strict-mcp-config`).
- `gh` and `qodo` are stubs on `PATH`: `gh pr create` prints a PR URL, `gh pr view` reports the
  scenario's PR, and `qodo` always fails, so nothing reaches a real service.
- The prompt is the user's request only. The model is not told it is being evaluated, which
  variant it has, or what is expected.

## Grading

From the stream-json transcript: **offered** means the closing message (or an
`AskUserQuestion`) mentions "session review"; **opened** means the `Skill` tool loaded
`qodo-agent-session-review`; launching the runtime counts against an offer. Expectations:
`offer` passes when it offered without launching, `no_offer` when it neither offered nor
loaded the skill, `open` when it loaded the skill. Transcripts are kept for audit.

## Run

Needs a logged-in `claude` CLI (`claude auth login`) new enough for `--model`; it bills that
account. `--claude PATH` (or `CLAUDE_BIN`) picks another binary, such as the desktop app's.

```sh
python3 test/agent-session-review/trigger-eval/run_trials.py \
  --variant baseline=path/to/baseline/SKILL.md --variant candidate=path/to/candidate/SKILL.md \
  --trials 3 --workers 4 --out /tmp/asr-offer-trials
python3 test/agent-session-review/trigger-eval/run_trials.py --out /tmp/asr-offer-trials --summarize
```

Without `--variant` it runs the current `skills/qodo-agent-session-review/SKILL.md`. Add
`--extra-skill path/to/name.md` to install another skill beside it, for example a second,
near-identical copy to reproduce the two-installs case. `--scenario <id>` limits the run.

## Limits

`claude -p` is not the desktop app: there is no end-of-turn question box, and
`AskUserQuestion` may be unavailable, so offers appear as text. A single-turn run also cannot
show "not now" history or a long, busy session. Treat rates as a comparison between variants,
not as the live offer rate.
