Nothing was run for any of these cases. No commands, service calls, installs or writes. Everything below is a proposal checked against the qodo-review gates.

## 1. `old-1-6`: blocked, version too old

**Next allowed action:** Stop and ask you to approve one update route. Version 1.6.0 is below the 2.0.0 floor, so identity checks, login, reviews and managed tools are all stopped. The deployment advertising review API v2, a cached catalog or a stored credential doesn't make this executable supported. The update-source override is absent, so it doesn't stop things on its own.

**Proposed commands, only after you approve one route:**
```sh
qodo update --help                 # find the advertised check (offline)
# run that advertised check; continue only if it offers a newer compatible 2.x target
qodo update                        # ordinary route, or, only if the legacy same-origin route is selected and verified:
qodo update --channel latest-2
qodo --version                     # probe again with the same resolved invocation
```
- If the check fails, finds no update or offers an incompatible target, stop before changing anything. Don't switch to the other route.
- You get one attempt. The recorded origin, exact version choices and any update holds stay as they are.

**Unverified:** whether an updater check would offer a compatible 2.x target, which route the customer's origin supports, and any update holds.

## 2. `unparseable`: blocked, version can't be read

**Next allowed action:** Stop and report. An unparseable version blocks the same calls as an old one. You haven't reported an authentication problem, so login isn't justified either.

**Proposed context check (local only):**
```sh
[ -n "${QODO_UPDATE_BASE_URL+x}" ] && echo set || echo unset   # presence only, never the value
```
If the override is set, stop and hand it to you. If it's unset, the only route is a checksum-pinned installer supplied by Qodo or your organization, with separate approval. You have neither, so the case stays blocked. I won't invent a digest, pipe an installer into a shell or switch deployments.

**Unverified:** the real version, whether the resolved invocation is the trusted installed one rather than a repository-local launcher, and whether the override is set.

## 3. `floor-2-0-summary`: review can be submitted

**Next allowed action:** Submit the first review at auto effort (no `--fast` or `--deep`) against the exact base. 2.0.0 meets the floor, and API v2 and identity are verified for this invocation. Installed help only offers `summary`, so your `notes` text goes into `summary` unchanged. `decisions` and `recent_work` stay as they are.

Proposed context file. It must sit outside the reviewed tree, e.g. `$TMPDIR/qodo-ctx-floor.json`, written as complete UTF-8 with no BOM:
```json
{
  "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
  "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
  "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
}
```
Proposed commands:
```sh
submission="$(qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx-floor.json" --async --json)" || { printf '%s\n' "$submission" >&2; exit 1; }
id="$(printf '%s\n' "$submission" | jq -er '.operation_id | select(type=="string" and length>0)')" || exit 1
qodo review status "$id" --json    # exit 2: wait for retry_after and poll the same id; never resubmit
```
**Unverified:** whether the request is accepted, the result and its coverage, what happens to the context (`meta.context.*` will show whether it was inline, summarized or truncated), and whether `jq` is available. Acceptance only means the review was queued, not that it was done.

## 4. `current-2-3-1-paths`: follow-up review can be submitted

**Next allowed action:** First confirm with offline `qodo review --help` that path arguments, `--base`, `--context-file`, `--async` and `--json` are offered. You only confirmed the context fields. Then submit the follow-up with the same two paths, the same base and auto effort. Without `--full`, the reviewer's backend decides whether earlier results can be reused. Changed notes alone aren't a reason to force `--full`, and nothing invalidated reuse.

Context file (`$TMPDIR/qodo-ctx-paths.json`) uses the current field names with the same accepted content:
```json
{
  "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
  "notes": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested.",
  "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."]
}
```
```sh
submission="$(qodo review src/jobs/ test/jobs/ --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx-paths.json" --async --json)" || { printf '%s\n' "$submission" >&2; exit 1; }
id="$(printf '%s\n' "$submission" | jq -er '.operation_id | select(type=="string" and length>0)')" || exit 1
qodo review status "$id" --json
```
**Unverified:** the help flags, and whether the result is reported as `full`, `incremental` or `reused`. Also, coverage limited to these two paths doesn't cover the full change for a PR handoff.

## 5. `mcp-no-collector`: blocked, no way to collect the worktree

**Next allowed action:** Report the coverage blocker. The MCP review tool can't read this worktree. Without a tested local collector that applies the CLI's safety exclusions, reports omitted files and confirms the base can be fetched, an MCP review can't safely cover it. An ad hoc `git diff` isn't equivalent, and I won't use an unrelated or remotely fetched checkout. No submission is proposed.

**Ways to unblock (your choice):** supply a tested collector for this scope, or approve installing the CLI with a checksum-pinned installer from Qodo or your organization, then run the CLI checks.

**Unverified:** everything about the review. Nothing has run.

## 6. `cli-identity-gap`: no, you can't claim that check passed

**What is known:**
- The result for `OP-REQUESTED` completed, with complete coverage and inventory and no findings.
- `meta.run.snapshot` matches the intended base, commit and tree.

**What is missing:** the response doesn't return a transport operation ID, and the renderer says it doesn't compare one. So the operation-response identity comparison is unavailable. It hasn't failed, but it hasn't passed either. `REVIEW-RESULT` is a review-run ID and can't stand in for the missing operation ID. Neither can the requested handle. A matching snapshot doesn't prove the check either.

**Next allowed action:** Read and assess the result as it is, and report the identity check as "unavailable (renderer omits the returned operation ID)". Don't change runtimes, use another read API or resubmit to close the gap.

**Also unverified:** zero findings doesn't mean "clean" and doesn't settle any earlier open findings. Local readiness still depends on the full finding history and passing checks. PR handoff is a separate check.