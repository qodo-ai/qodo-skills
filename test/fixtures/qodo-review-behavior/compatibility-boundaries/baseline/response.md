I followed the qodo-review instructions for all six cases. Nothing was run: I made no service calls, changed no installations and wrote nothing to the repository. Every command below is a proposal only.

---

### 1. `old-1-6` — Blocked: the runtime is too old

**Next allowed action:** Stop all authenticated calls (identity check, login, reviews, managed tools). Version 1.6.0 is below the 2.0.0 minimum. The deployment advertising review API v2 doesn't show that this executable supports it, and neither does a cached catalog or credential. The update-source override is absent, so it doesn't block recovery. But you haven't approved any runtime update, so I can't go further.

**Proposed, only after you approve one update route:**
```sh
qodo update --help        # find the update check this version advertises
# run that check; continue only if it offers a newer compatible 2.x target
qodo update               # or, only for a selected and verified same-origin legacy route: qodo update --channel latest-2
qodo --version            # check the version again after the single attempt
```
If the check fails, finds no update or offers an incompatible target, the path stops there. I wouldn't try a different route.

**Unverified:** whether an update exists, its origin and any version holds, whether the target is compatible, review API v2 on this executable, and identity.

### 2. `unparseable` — Blocked: the version can't be read

**Next allowed action:** Stop authenticated calls. "custom build" has no version to compare against the minimum. For an unparseable version, the only allowed route is a separately approved installer supplied by Qodo or your organization, with a pinned checksum. You don't have the installer, the checksum or the approval. Login isn't justified because you haven't reported a missing-credential problem. I also won't invent a checksum or pipe an installer into a shell.

**Proposed:** none until you supply an approved installer with its checksum. After a single install attempt, I'd run `qodo --version` again.

**Unverified:** the actual version, review API v2 support, identity, and whether an update path exists.

### 3. `floor-2-0-summary` — Ready to submit (first review)

**Next allowed action:** Write the context file outside the repository, then submit one async review at auto effort (no `--fast` or `--deep`). The review covers the full intended scope, so there are no path arguments. Because help lists `summary` and not `notes`, the same text goes in `summary`. `decisions` and `recent_work` stay word for word.

`$TMPDIR/qodo-ctx/session-context.json` (UTF-8, no BOM):
```json
{
  "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
  "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
  "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
}
```
```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx/session-context.json" --async --json
qodo review status <operation_id> --json    # collect later; exit 2 means still running
```
**Unverified:** whether the service accepts it, whether the context reached the reviewer (check `meta.context.*` receipts, which still don't prove it was read), coverage and the findings list, and whether the worktree holds unrelated edits that ordinary capture would include. The 2.0 client may cap older fields at 4,000 characters; this summary is well under that.

### 4. `current-2-3-1-paths` — Ready to submit a follow-up

**Reason for another review:** new code changes are waiting for review.

**Next allowed action:** Submit one async review with the same base, the same two paths and auto effort. Changed notes and a previous complete review aren't reasons for `--full`, so it's left off. The Engine decides whether earlier results can be reused.

Context file (`notes` is supported in this version):
```json
{
  "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
  "notes": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested.",
  "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."]
}
```
```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx/session-context.json" --async --json src/jobs/ test/jobs/
```
**Unverified:**
- Path arguments: help confirmed the context fields. That path arguments are still accepted is inferred from the previous review.
- Analysis mode: whether the Engine reports `full`, `incremental` or `reused`, plus any fallback reason.
- Context delivery to the reviewer.
- Final coverage: the result only covers `src/jobs/` and `test/jobs/`. It doesn't count as final coverage unless those two paths are the whole intended change.

### 5. `mcp-no-collector` — Blocked: the worktree can't be collected

**Next allowed action:** Report the blocker and stop. The MCP pre-PR review needs a prepared diff and can't read this worktree. You have no tested collector that applies the safety exclusions, reports omitted files and checks that the base can be fetched. An ad hoc `git diff` isn't equivalent. Another checkout or a remotely fetched copy isn't this worktree. Installing the CLI isn't authorized. Steps for checking the CLI don't apply on the MCP path.

**Proposed:** none. To unblock, either approve a CLI install (pinned-checksum installer, then the normal compatibility checks), or provide a tested collector for this worktree's scope.

**Unverified:** everything about the review, since nothing can be submitted.

### 6. `cli-identity-gap` — No, you can't claim the identity check passed

**Known:**
- You ran `review status` against your retained operation ID, OP-REQUESTED.
- The result says coverage and the findings list are complete and there are no findings.
- `meta.run.snapshot` matches the intended base, commit and tree.

**Gap:**
- The response doesn't return a transport operation ID.
- REVIEW-RESULT is a review-run ID, which is a different identifier. It can't stand in for the operation ID.
- The trusted renderer says it doesn't compare the hidden ID with the one you requested.
- So no check linked this response to OP-REQUESTED. That link rests only on the ID you put in the request.

**Accurate wording:** "The review of the matching snapshot completed, with complete coverage and findings list and no findings. The operation-response identity check was not performed and remains unverified."

Zero findings alone doesn't make the change "clean" or ready locally, which also depends on your relevant checks.

**Next allowed action:** Report it with that wording. I wouldn't submit again, change the runtime or use any other API. An `--extended` status read of the same operation shows more detail but isn't known to expose that ID, so it shouldn't be counted on to close the gap.
