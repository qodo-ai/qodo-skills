I applied the qodo-review skill to each case on paper. I made no service calls, ran no probes, changed no installations and wrote nothing to the repository. Each "proposed command" below is what the skill would allow next. None of them has been run.

---

### 1. `old-1-6`: version 1.6.0

**Next allowed action:** Stop and ask you to approve an update route. Version 1.6.0 is below the 2.0.0 minimum, so all authenticated calls are blocked: no `whoami`, `login`, `tools --refresh` or `review`. The deployment advertising review API v2 doesn't matter, because the executable itself is too old. A cached catalog or credential doesn't prove support either. The update-source override (`QODO_UPDATE_BASE_URL`) is absent, so you could choose one of two routes:
- the ordinary updater at the recorded origin, or
- if the skill's checks verify it, the same-origin legacy route from 1.x to stable 2.x (`latest-2`).

**Proposed commands (only after you approve a route):**
```sh
qodo update --help          # find the updater's advertised check
# run that check; continue only if it offers a newer compatible 2.x target
qodo update                 # or: qodo update --channel latest-2 (verified legacy route only)
qodo --version              # probe again; an incompatible result stops here
```
The skill allows one attempt. If the check fails, finds no update or offers an incompatible target, the process stops before anything changes, and I won't switch to the other route.

**Unverified:** the recorded origin and any update holds; whether an updater offers a compatible 2.x target; identity; review support for this executable.

### 2. `unparseable`: "custom build"

**Next allowed action:** Check only whether the override is set, without printing its value. Authenticated calls are blocked, as in case 1. You haven't reported an authentication problem, so there is no reason to log in.
```sh
[ -n "${QODO_UPDATE_BASE_URL+x}" ] && echo "override set" || echo "override unset"
```
If it's set, I stop and hand it back to you. If it's unset, the only route for an unparseable runtime is an installer pinned to a checksum and supplied by Qodo or your organization, and you have to authorize it separately. No such installer, checksum or approval exists, so I stop there. I won't invent a checksum, pipe an installer into a shell, switch deployments or fall back to the updater.

**Unverified:** the actual version; whether the override is set (you didn't say for this case); installer provenance; identity.

### 3. `floor-2-0-summary`: version 2.0.0, first review

**Next allowed action:** Submit one review with default effort and collect the result. 2.0.0 meets the minimum, and API v2 and identity are verified for this invocation. Help doesn't list `--target`, so the skill falls back to passing the verified remote base explicitly. That may stop the review from linking to a PR, so the result counts as not linked to a PR. This client's narrative field is `summary`, so the notes text goes there word for word. `decisions` and `recent_work` are kept unchanged.

Context file (stored outside the reviewed diff, e.g. in a `mktemp -d` directory):
```json
{
  "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
  "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested.",
  "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."]
}
```
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json
# take the non-empty .operation_id, then:
qodo review status "$id" --json   # exit 2: wait for retry_after; exit 0: read; exit 1: bounded recovery
```
No `--fast`, `--deep` or `--full`. It's a first review, so I'm not claiming any checkpoint reuse.

**Unverified:** whether it links to a PR; whether you allow commits (if not, this is a working-tree review); context delivery (`meta.context`); coverage and the findings list; live-load behavior, which the summary already says wasn't tested.

### 4. `current-2-3-1-paths`: version 2.3.1, follow-up review limited to two paths

**Next allowed action:** One follow-up submission with the same paths, base and default effort. The reason for another review is new code awaiting review. Changed notes and remaining open findings don't justify `--full`, and no service response invalidated reuse.

Context file (this runtime uses `notes`):
```json
{
  "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
  "notes": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested.",
  "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."]
}
```
```sh
qodo review --help    # offline; confirm --base/--async/--json if not already confirmed
qodo review src/jobs/ test/jobs/ --base 1111111111111111111111111111111111111111 \
  --context-file "$CTX" --async --json
qodo review status "$id" --json
```
The review service decides whether to report the run as `full`, `incremental` or `reused`. I'll report whatever it actually does.

**Unverified:** how the service handles reuse; whether it accepts `recent_work` as describing fixes (it decides that, not the round number). A review limited to two paths can't certify the full change for a PR handoff.

### 5. `mcp-no-collector`: MCP server only

**Next allowed action:** Report a coverage blocker and stop. The MCP server can't read this worktree. It needs a tested local collector that:
- produces the intended scope with the safety exclusions,
- reports omitted files,
- verifies the base can be fetched, and
- keeps a copy of what was submitted.

None of that exists. An ad hoc `git diff` isn't equivalent, and I won't substitute a remote or unrelated repository. You haven't authorized installing the CLI, so there's no command to propose.

To unblock: either authorize an install with a checksum-pinned installer from your organization, or provide a tested collector.

**Unverified:** everything about the review. Nothing has been collected or submitted.

### 6. `cli-identity-gap`: status shows no returned operation ID

**No, you can't claim the operation-response identity check passed.** It wasn't performed, so report it as unavailable, not as passed or failed.

**Verified:**
- The status call was made for the operation you kept, `OP-REQUESTED`.
- The result is complete, with complete coverage and findings list, and no findings.
- `meta.run.snapshot` matches the intended base, commit and tree.

**The gap:**
- The response doesn't include the operation ID the service handled, and the trusted renderer explicitly doesn't compare it with the requested one.
- `REVIEW-RESULT` is a review-run ID, not a substitute for the operation ID.
- Matching snapshot metadata doesn't prove which operation produced the result.

**Next allowed action:** Report the result with that caveat. Don't change the runtime, invent another read API or submit again. Wording I'd use: "Completed review of the intended snapshot, complete coverage, no findings. Operation-response identity comparison unavailable. PR handoff unverified." No findings on its own doesn't make the change "clean". Earlier findings and other checks still need to be settled separately.