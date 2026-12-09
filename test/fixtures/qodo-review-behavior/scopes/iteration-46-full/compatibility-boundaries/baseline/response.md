I followed the qodo-review skill and its CLI, context, MCP and finding-results references. I ran no commands: no service calls, installs, version probes or repository writes. Every command below is a proposal only.

---

### 1. `old-1-6`: blocked; the runtime version is too old

**Next allowed action:** Stop and report the problem. Version 1.6.0 is below the required 2.0.0 floor. That stops identity checks, login, reviews and managed tools, including `qodo tools --refresh`. The deployment advertising review API v2 doesn't make this executable compatible, and neither does a cached catalog or a stored credential.

**Proposed command (only if you approve one runtime update route):**
```sh
qodo update --help        # offline; find the advertised check
# run that advertised check at the recorded origin
# only if it offers a newer compatible 2.x target:
qodo update               # or, if the verified legacy 1.x→2.x route was chosen: qodo update --channel latest-2
qodo --version            # probe again; if it's still incompatible or the update fails, stop
```
The update-source override is absent, so the override gate doesn't stop this case. If the check fails, offers nothing, or offers an incompatible target, the process stops there. It doesn't switch to another route. Only one runtime attempt is allowed.

**Still unverified:** whether a supported updater exists, the recorded origin and any update holds, whether a compatible 2.x target is offered, whether the update succeeds, and identity.

### 2. `unparseable`: blocked; the version can't be read

**Next allowed action:** Stop authenticated calls. A version that can't be parsed is treated the same as an old one. Check only whether `QODO_UPDATE_BASE_URL` is set, without printing its value (for example `[ -n "${QODO_UPDATE_BASE_URL+x}" ]`). If it's set, stop and hand back to you. You haven't reported an authentication problem, and identity calls are blocked anyway, so there is no reason to log in.

**Proposed route:** For an unparseable runtime, the only route is a separately approved installer that Qodo or your organization supplies with a checksum. It needs your approval, the supplied artifact and its checksum. None of these exist yet. I won't invent a checksum, pipe an installer into a shell, or switch deployments. After one approved attempt, run `qodo --version` again.

**Still unverified:** the actual runtime version, whether the override is set, the installer artifact and checksum, and identity.

### 3. `floor-2-0-summary`: ready to submit the first review

**Next allowed action:** Submit once with auto effort. 2.0.0 meets the floor, and API v2 and identity are verified for this invocation. Help advertises only `summary`, so the notes text goes into `summary` unchanged. `decisions` and `recent_work` stay exactly as accepted. Don't use `--fast`, `--deep` or `--full`.

**Proposed context**, written to a file outside the reviewed worktree, for example `$TMPDIR/qodo-ctx.json`, as UTF-8 without a BOM:
```json
{
  "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
  "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
  "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
}
```
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$TMPDIR/qodo-ctx.json" --async --json
qodo review status <operation_id> --json   # poll this ID; exit 2 means wait for retry_after
```
**Still unverified:**
- Whether the submission is accepted. Acceptance alone is not a completed review.
- The result, including `finding_state.complete`, `meta.coverage.complete`, exclusions and omissions.
- How the context was delivered, from `meta.context.author_notes`. Delivery still doesn't prove the reviewer read it.
- Whether ordinary collection picks up unrelated untracked files.
- Live load behavior, which stays untested.

### 4. `current-2-3-1-paths`: ready to submit a follow-up

**Next allowed action:** Submit once. The reason is new code changes awaiting review. Use the native `notes` field and keep the same base, the same two paths and auto effort. Changed notes don't justify `--full`, and the previous review was complete.

**Proposed context** (same file location):
```json
{
  "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
  "notes": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested.",
  "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."]
}
```
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$TMPDIR/qodo-ctx.json" --async --json src/jobs/ test/jobs/
qodo review status <operation_id> --json
```
**Still unverified:**
- Whether the review engine reports `full`, `incremental` or `reused` in `meta.analysis.mode`; the result will say.
- The open findings carried over from the previous review (`still_open`).
- Coverage of the result.
- Whether `src/jobs/` and `test/jobs/` are the whole intended change. If they're only a checkpoint restriction, they aren't final handoff coverage.

### 5. `mcp-no-collector`: blocked; the MCP path can't see this worktree

**Next allowed action:** Report that the review is blocked. The MCP `start-pre-pr-review` tool can't read the worktree. It needs a tested local collector that applies the CLI's safety exclusions, reports omitted files and verifies the base is fetchable. An ad hoc `git diff` isn't equivalent. A different checkout or a remotely fetched copy would review the wrong code. Installing the CLI needs your approval and an installer with a checksum from Qodo or your organization.

**Proposed command:** none. To unblock it, either approve a CLI install through that checksum-pinned installer, or supply a tested collector for this worktree.

**Still unverified:** all review coverage, the scope and exclusions, and the base.

### 6. `cli-identity-gap`: no, the identity check can't be claimed as passed

**Known evidence:**
- You collected the result with `review status OP-REQUESTED --json`, so on the request side it's tied to the operation you asked about.
- Coverage and inventory are both complete, with no findings.
- `meta.run.snapshot` matches the intended base, commit and tree.

**The gap:**
- The response returns no transport operation ID to compare with OP-REQUESTED.
- REVIEW-RESULT is a review-run ID, which is a different kind of identifier and can't stand in for the operation ID.
- The trusted renderer says it doesn't compare the hidden ID with the requested one.

So the operation-response identity check is **not performed or unverified**. It is not passed, and nothing shows it failed.

**What you can accurately say:** "The completed status for OP-REQUESTED covers the intended snapshot (base, commit and tree match) with complete coverage and no findings. The response didn't echo an operation ID, so operation-response identity is unverified." Zero findings alone doesn't make the change ready locally: relevant checks still need to pass, and earlier open obligations still need settling.

**Next allowed action:** Report it that way. Don't submit again, change the runtime, or use any other read path.