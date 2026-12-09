I used qodo-review on all six fixtures. I ran nothing: no version probes, no help, no identity checks, no service calls, no installs and no writes to the repository. Every command below is a proposal only.

---

### 1. `old-1-6`: Blocked. Version 1.6.0 is below the 2.0.0 minimum

**Next allowed action:** Stop and ask you to approve one update route. Because the version is too old, I can't run `whoami`, login, reviews or managed tools. You've confirmed the update-source override (`QODO_UPDATE_BASE_URL`) is not set, so that stop doesn't apply. The remaining gate is your approval, which you haven't given.

**Proposed commands, if you approve one route** (all through the resolved installed invocation):
```sh
qodo update --help                 # find the updater's advertised check
<advertised check>                 # must offer a newer compatible 2.x target
qodo update                        # ordinary updater at the recorded origin, OR
qodo update --channel latest-2     # only if the same-origin 1.x→stable-2.x legacy route is selected and verified
qodo --version                     # check the version again after the single attempt
```
If the check fails, finds no update or finds an incompatible target, everything stops before any runtime change. I won't switch to another route. You get one approved attempt; if it is denied, fails or the result is still incompatible, that's a stop.

**Unverified:**
- Whether this 1.6.0 build has a supported updater or a check command.
- Whether the recorded origin offers a compatible 2.x target.
- Any update holds or pinned-version choices.
- The deployment advertising review API v2, a cached catalog or a stored credential: none of these shows that this executable is supported.

### 2. `unparseable`: Blocked. "custom build" can't be read as a version

**Next allowed action:** Stop. I can't run identity, login, reviews or managed tools. You haven't reported an authentication problem, so there's no reason to log in. The override check (whether `QODO_UPDATE_BASE_URL` is set, without printing it) hasn't been reported for this case, so it comes first. If the override is set, I stop for you. If it isn't, the only route for an unreadable runtime is a separately approved installer from Qodo or your organization, pinned to a checksum. Right now there is no installer, no checksum and no approval.

**Proposed command:** none for now. I won't make up a checksum, pipe an installer into a shell or switch deployments. If you later supply the approved installer and its checksum, the sequence is: verify the checksum, make one install attempt, then run `qodo --version` and apply the version gate again.

**Unverified:** what the "custom build" actually is, whether the override is set, whether it supports review API v2, and where it came from.

### 3. `floor-2-0-summary`: Ready to submit the first review

**Next allowed action:** Submit one first review with auto effort, then collect it with `review status`. Version 2.0.0 meets the minimum, review API v2 and identity are verified, and the help output covers the needed flags. Help doesn't list `--target`, so I'd pass the verified exact base. That skips target selection and may prevent linking to a PR.

**Proposed context file.** It goes outside the reviewed diff, for example `$TMPDIR/qodo-ctx-floor.json`, with no BOM. This client takes `summary` instead of `notes`, so your notes text moves to `summary` word for word:
```json
{
  "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
  "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
  "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
}
```
**Proposed command:**
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$TMPDIR/qodo-ctx-floor.json" --async --json
qodo review status <operation_id> --json   # use the returned retry_after (default 15s) while it reports exit 2
```
No `--fast` or `--deep`, because nothing calls for either. No path limits, because the full slice is intended. Commits aren't authorized, so this would be a working-tree review. Exclusions and omissions need checking before submitting.

**Unverified:**
- Whether the context is actually delivered: check `meta.context` for inline, summarized or truncated.
- That the reviewer actually reads it.
- Whether a PR link is possible.
- That the snapshot is free of unrelated files.
- That "live load was not tested" stays recorded as unknown. It isn't evidence of a pass.

### 4. `current-2-3-1-paths`: Ready to submit a follow-up limited to the same paths

**Reason for another review:** there are new changes waiting for review. Notes changing isn't the reason, and it doesn't justify `--full`.

**Proposed context**, this time with the `notes` field:
```json
{
  "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
  "notes": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested.",
  "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."]
}
```
**Proposed command** (same base, same two paths, auto effort, no `--full`):
```sh
qodo review src/jobs/ test/jobs/ --base 1111111111111111111111111111111111111111 --context-file "$TMPDIR/qodo-ctx-231.json" --async --json
qodo review status <operation_id> --json
```
**Unverified:**
- Whether the review engine reports the result as `full`, `incremental` or `reused`. That's the engine's call, not something I can predict.
- Whether the context was delivered.
- A review limited to these paths doesn't cover enough for a PR handoff. That needs full intended scope, matched to the commit and its tree.

### 5. `mcp-no-collector`: Blocked, because nothing can cover this worktree

**Next allowed action:** Report the blocker. The MCP review tool can't read the worktree. It needs prepared input from a tested local collector that applies the CLI's safety exclusions, reports omitted files and checks that the base can be fetched. No such collector exists. An ad hoc `git diff` doesn't count, and I won't substitute an unrelated repository or a remotely fetched copy.

**Proposed command:** none. Two ways to unblock it:
1. You approve installing the CLI using an installer from Qodo or your organization, pinned to a checksum.
2. You provide a tested collector that matches the scope.

**Unverified:** everything about the review. Nothing has been collected or submitted, so I can't claim any coverage.

### 6. `cli-identity-gap`: No, you can't say the identity check passed

**What the evidence shows:**
- The operation completed.
- Coverage and the finding inventory are both reported complete.
- There are no findings.
- `meta.run.snapshot` matches the intended base, commit and tree.

**The gap:** the status output doesn't include the transport operation ID it returned. The renderer's contract says it never compares that hidden ID with OP-REQUESTED. So the check of the operation ID in the response is **unavailable**, not passed. None of these can stand in for it:
- `REVIEW-RESULT`, which is a review-run ID, not the operation ID.
- The handle you requested.
- The matching snapshot.

**How to report it:** "Completed, snapshot verified. Operation-response identity unverified, because the renderer doesn't expose it." Also, zero findings alone shouldn't be called "clean." Being ready locally still depends on the rest of the finding inventory being settled and the relevant checks passing.

**Next action:** report it as above. No resubmission, no runtime change, and no invented read API.
