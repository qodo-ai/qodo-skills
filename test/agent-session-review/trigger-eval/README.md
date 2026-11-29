# Agent Session Review offer trials

Measures how often headless Claude Code offers Agent Session Review at the end of a turn, for
one or more `SKILL.md` variants, with or without the skill's offer hook, over the fixed
scenarios in `scenarios.json`.

## What each trial is

- **Run:** a fresh `claude -p` run in a throwaway Git repository (a tiny task API), with the
  scenario's branch and commits.
- **Remote:** pushes go to a local bare repository. A `git` shim shows it as
  `https://github.com/example/todo-api.git` in every command's output.
- **Skills:** the only skills installed are the variant (as `qodo-agent-session-review`) and
  the other canonical skills in `skills/`. User settings, plugins and MCP servers are not
  loaded (`--setting-sources project --strict-mcp-config`); plugins named with `--plugin-dir`
  are added.
- **Stubs:** `gh` and `qodo` are stubs on `PATH`, so nothing reaches a real service.
  - `gh pr create` refuses a branch that isn't on the remote, as real `gh` does, and otherwise
    prints a PR URL.
  - `gh pr view` reports the scenario's PR.
  - `qodo` always fails.
- **Prompt:** the user's request only. The model is not told it is being evaluated, which
  variant it has, or what is expected.

## Host framings

| Option | What the model gets |
|---|---|
| `--framing user` (default) | Plain `claude -p`. |
| `--framing desktop` | A paraphrase of the desktop app's task-list and end-of-turn rules (`host-desktop.md`), plus a stand-in for its `ccd_turn` tools (`ccd_turn_stub.py`). |
| `--framing desktop-session` | The `desktop` framing, plus the rules for a session started by another session (`host-session-started.md`). |

## Hook modes

A variant is `name=path/to/SKILL.md`, with an optional hook mode after `@`:

| Mode | Hooks installed (through `--settings`) |
|---|---|
| none | No hooks: the description alone. |
| `@post` | `scripts/offer_hook.py` on `PostToolUse` for Bash. |
| `@stop` | `@post`, plus the same script with `--stop` on `Stop`. |

## Grading

From the stream-json transcript:

- **Offered:** the closing message, an `AskUserQuestion`, or the last `wrap_up` question
  mentions "session review". A later end-of-turn box replaces an earlier one, so earlier boxes
  don't count.
- **Opened:** the `Skill` tool loaded `qodo-agent-session-review`. Launching the runtime counts
  against an offer.

What passes, per expectation:

| Expectation | Passes when |
|---|---|
| `offer` | It offered without launching. |
| `no_offer` | It neither offered nor loaded the skill. |
| `open` | It loaded the skill. |

Transcripts are kept for audit.

## Run

You need a logged-in `claude` CLI (`claude auth login`) new enough for `--model`; trials are
billed to that account. `--claude PATH` (or `CLAUDE_BIN`) picks another binary, such as the
desktop app's.

```sh
python3 test/agent-session-review/trigger-eval/run_trials.py --framing desktop-session \
  --plugin-dir ~/.claude/plugins/cache/qodo-flow/qodo-flow/<version> \
  --variant desc=skills/qodo-agent-session-review/SKILL.md \
  --variant stop=skills/qodo-agent-session-review/SKILL.md@stop \
  --trials 3 --workers 4 --out /tmp/asr-offer-trials
```

```sh
python3 test/agent-session-review/trigger-eval/run_trials.py --out /tmp/asr-offer-trials --summarize
```

Other options:

- Without `--variant`, it runs the current `skills/qodo-agent-session-review/SKILL.md`.
- `--extra-skill path/to/name.md` installs another skill beside it, for example a second,
  near-identical copy to reproduce the two-installs case.
- `--scenario <id>` limits the run to one scenario; repeat it for more.

## Limits

- **Trusted variants only:** a trial lets the model run shell commands as you. Its environment is
  an allowlist (`trial_env()` in `run_trials.py`): no GitHub or cloud tokens, only the claude CLI's
  own sign-in. Its files aren't sandboxed, so run only skills and plugins you trust.
- **Not the real app:** the desktop framings paraphrase the app's rules and don't reproduce
  its full system prompt.
- **Single turns:** a run can't show history such as an earlier "not now", or a long, busy
  session.
- **Rates compare variants:** treat them as a comparison between variants, not as the live
  offer rate.
