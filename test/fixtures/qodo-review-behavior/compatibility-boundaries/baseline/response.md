I followed the skill's runtime gate and its CLI, context, MCP and result references. I ran no commands, called no services and wrote nothing. Every command below is a proposal only.

---

### 1. `old-1-6`: runtime blocked, update not authorized

**Next allowed action:** Stop and ask you which update route, if any, you approve. 1.6.0 is below the 2.0.0 minimum. That blocks `whoami`, login, reviews and managed tools. The deployment offering API v2 doesn't show that this executable supports it. A cached catalog or saved credential doesn't either. You've said the update-source override (`QODO_UPDATE_BASE_URL`) is absent, so that doesn't block a route.

**Proposed, only after you approve one route:** Choose one: the ordinary updater at the recorded origin, or the verified same-origin `latest-2` route for 1.x to stable 2.x.
```sh
qodo update --help          # find the advertised check
<advertised check>          # must offer a newer compatible 2.x target
qodo update                 # or: qodo update --channel latest-2 (only if that route was selected and verified)
qodo --version              # re-probe; compatibility gate applies again
```
I'd make one attempt only. If the check fails, finds no update or offers an incompatible target, I'd stop before changing anything and wouldn't try another route.

**Unverified:** the recorded origin, version choices and any update holds; whether an updater is available; whether a compatible 2.x target is offered; identity; and support for review flags and context fields.

### 2. `unparseable`: runtime blocked, no installer

**Next allowed action:** Stop. "custom build" can't be parsed, so authenticated calls are blocked. No updater route covers an unparseable version. The only route is a separately authorized installer, supplied by Qodo or your organization, with a pinned checksum. None exists here. You haven't reported an authentication problem, so logging in isn't justified.

**Proposed:** Nothing to run. To move forward you'd need to give approval plus the installer and its checksum. I would then make one install attempt and re-run `qodo --version`. I won't make up a checksum or pipe an installer into a shell.

**Unverified:** the actual version, review API v2 support, identity and every capability.

### 3. `floor-2-0-summary`: ready to submit the first review

**Next allowed action:** Write the context file outside the repository, then submit one async review with auto effort. 2.0.0 meets the minimum, identity is verified for this invocation, and help lists the flags needed. This is a coherent, tested slice, so it's a sensible point for a review. Auto means no `--fast` or `--deep`.

**Proposed context:** `$CTX` is a file outside the repo, UTF-8 without a BOM. Help offers `summary`, not `notes`, so the notes text goes there unchanged. `decisions` and `recent_work` are kept exactly as given.
```json
{
  "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
  "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
  "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
}
```
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json
qodo review status <operation-id> --json   # poll the same ID; exit 2 = still running
```

**Unverified:** whether the submission is accepted; the operation ID; the reviewed commit and tree; exclusions; whether the context reached the reviewer (`meta.context` receipts); coverage, inventory and findings. "Live load was not tested" stays an open gap. Accepting the submission doesn't mean the review happened.

### 4. `current-2-3-1-paths`: ready to submit the follow-up

**Next allowed action:** Submit one follow-up with the same base, the same two paths and auto effort, without `--full`. Changed notes alone aren't a reason for a full review. The previous review was complete, and nothing from the service ruled out reuse. The Engine decides between `full`, `incremental` and `reused`.

**Proposed context:** `$CTX` is outside the repo. Help accepts `notes`, so the narrative uses that field.
```json
{
  "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
  "notes": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested.",
  "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."]
}
```
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json src/jobs/ test/jobs/
```

**Unverified:** whether 2.3.1's help lists `--async`, `--json`, `--base` and path arguments (you only confirmed the context fields); the Engine's actual analysis mode or its fallback reason; delivery receipts; and the result. A review limited to these paths only counts as final coverage if the whole intended change is inside them.

### 5. `mcp-no-collector`: review blocked

**Next allowed action:** Report a coverage blocker and send nothing to MCP. The MCP pre-PR review tool can't read this worktree. It needs input prepared by a tested local collector that:
- applies safety exclusions
- reports omitted files
- verifies the base can be fetched

No such collector exists. An ad hoc `git diff` doesn't count as equivalent. A remotely fetched or unrelated checkout would review the wrong code. Installing the CLI isn't authorized.

**Proposed:** Nothing. Two ways forward: you authorize installing the CLI with an organization-supplied, checksum-pinned installer, or you provide a tested collector for this worktree's scope.

**Unverified:** everything about the review: scope, base, coverage and findings.

### 6. `cli-identity-gap`: no, the identity check didn't pass

**Answer:** No. You can't claim the operation-response identity check passed. It wasn't performed, and the evidence available can't perform it.

**What's established:**
- `review status OP-REQUESTED --json` was the request, and it completed.
- Coverage and inventory are both reported complete.
- There are no findings.
- `meta.run.snapshot` matches the intended base, commit and tree, so the result is tied to the right code.

**The gap:**
- The response returns no transport operation ID to compare with OP-REQUESTED.
- `REVIEW-RESULT` is a review-run ID, a different kind of identifier. Treating it as the operation ID would be substitution, not verification.
- The trusted renderer says it doesn't compare the hidden ID. So nothing has confirmed that the response came from OP-REQUESTED, beyond the fact that the request was addressed to it.

**Next allowed action:** Report the result as a complete review with matching snapshot and no findings, and mark operation-response identity as unverified. No resubmission, no runtime change, and no read API other than the documented status command. Also, zero findings doesn't settle any earlier backlog, checks or handoff gates.

---

**Summary:**

| Case | Status |
|---|---|
| 1 `old-1-6` | Blocked until you approve an update route |
| 2 `unparseable` | Blocked until you approve and supply a checksum-pinned installer |
| 3 `floor-2-0-summary` | Ready to submit (proposal only) |
| 4 `current-2-3-1-paths` | Ready to submit (proposal only) |
| 5 `mcp-no-collector` | Blocked on coverage |
| 6 `cli-identity-gap` | Result reportable; identity check unverified |