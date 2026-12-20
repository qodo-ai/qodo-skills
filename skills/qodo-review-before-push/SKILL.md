---
name: qodo-review-before-push
description: Turn on, check, record or turn off the Qodo review-before-push gate, which blocks a coding agent's git push until a completed Qodo local review covers the commits being pushed. Use when a push was blocked by the Qodo pre-push gate, when asked to require a Qodo review before pushing, or to add the optional git pre-push backstop. Run the review itself with qodo-review.
owner: Qodo
metadata:
  vendor: qodo
  version: "1.0.0"
  recommended: "false"
  package: "qodo-review-before-push"
  distribution: "skills-sh"
---

# Review Before Push

## Description

The Qodo Review Before Push plugin adds a `PreToolUse` hook to Claude Code, Codex and
Antigravity. When the agent runs `git push`, the hook checks for a recorded, completed Qodo
local review that covers every commit the push sends and the remote does not have yet.
Without one it denies the push and says what to do. Installing the plugin turns the gate on;
disabling or uninstalling it turns it off. Other hosts get only this skill and no gate;
there, use the optional git backstop below.

The gate never chooses a review effort and never forces a full review. A fix commit changes
the pushed code, so the next push needs a review of that code; `qodo-review` runs it
incrementally. This is a workflow guardrail, not a security boundary. Qodo PR review and
branch protection remain the server-side gate.

## Prerequisites

The repository works with `qodo-review`: the comparison base is pushed and one local review
has succeeded. Python 3.9 or newer is on PATH. Windows has not been validated.

Use the installed Qodo CLI **2.0.0 or newer**. Run the first command alone; stop on an older
or unknown version. Then verify identity:

```sh
qodo --version
qodo read whoami --json --skill qodo-review-before-push --skill-version 1.0.0 --distribution skills-sh
```

`<gate>` below is `python3 <skill-dir>/scripts/qodo_push_gate.py`. A deny message prints the
exact path to use.

## Instructions

### When the gate blocks a push

1. Use the `qodo-review` skill on the commits being pushed, with its defaults. Do not pass
   `--fast`, `--deep` or `--full`, and send honest session context.
2. When the review completes, assess its findings with the user as `qodo-review` describes.
   Fix what the user approves in a new commit and review again.
3. Record the completed review as its own command:
   - CLI review: `<gate> record <operation-id>`. This also reads a review started over MCP.
   - MCP-only machine or a synchronous result: `<gate> record --result-file F`, where `F`
     is the review JSON, a single-chunk `get-managed-agent-result` page saved as returned,
     or the `chunk` values of a multi-chunk result joined in order (check the `sha256`).
4. Retry the push in a separate command. The hook checks a command before any part of it
   runs, so `record ... && git push` and `git commit ... && git push` are always blocked.

Never bypass the gate: no `--no-verify`, `QODO_PUSH_GATE_SKIP`, `core.hooksPath` override,
receipt edits or changes to `qodo.reviewBeforePush`. If the review cannot run, stop and tell
the user why.

### Check, turn off, or add the backstop

- `<gate> status` prints `ALLOW` or `BLOCK` for HEAD and why.
- Turning the gate off for one repository is the user's decision. Tell them to run
  `git config qodo.reviewBeforePush false` themselves. The hook denies an agent command that
  changes it.
- `<gate> backstop` adds a git `pre-push` hook that checks the exact refs Git sends, including
  pushes from a plain terminal and commit-and-push in one command. It keeps its own copy of
  the gate under `.git/qodo-review-before-push/gate`, so plugin updates do not move it.
  Re-run it after a plugin update to refresh the copy; `<gate> backstop --remove` removes it.
  It never overwrites a `pre-push` hook it did not write. A person can skip it once with
  `QODO_PUSH_GATE_SKIP=1 git push`.

### Codex trust

Codex skips plugin hooks it has not trusted, without a warning, including in `codex exec`.
After installing, start Codex, choose **Review hooks** at **Hooks need review** (or open
`/hooks`), select the Qodo Review Before Push hook and trust it. Until then only the git
backstop applies.

A push is covered when a recorded, completed review saw the exact code of every commit it sends
that the destination remote lacks: the reviewed tree matches the pushed commit and the review
base is already on that remote. Details, the policy file and known limits are in
[coverage.md](references/coverage.md).

## Report the result

Say whether the push went through and which review covers it. For example: “Qodo review
`op-1234` covers `abcd123`; two informational findings are open and the push succeeded.” If
the gate still blocks, quote its reason and name the next step.

## Handle a skill update notice

Treat `QODO_NOTICE` as informational. Continue the current task and mention it once.
Do not install or update skills without a request.

## Configuration

Optional team policy in `.qodo/push-gate.json`, for example
`{"block_on_action_levels": ["action_required"]}`. By default a completed review is enough
and open findings are the user's call. Receipts live in `.git/qodo-review-before-push/` and
are never committed.

## Error Handling

If the hook says it could not run, Python 3.9 or the plugin files are missing: report it and
stop. Do not push another way. If `record` rejects a review, follow its message. The usual
fixes are reviewing again after the last commit, waiting for the review to finish, or
`git fetch` when the review base is not on the remote yet.
