I followed the qodo-review skill and its reference files. I didn't run any Qodo commands, call any services, change the runtime or write files. Every command below is proposed, not run.

---

### 1. `old-1-6` — blocked: runtime too old, update not authorized

**Next allowed action:** Stop and ask whether you approve a runtime update. 1.6.0 is below the 2.0.0 minimum, so no identity check, login, review or managed-tool call can run. Advertising review API v2 doesn't make this executable compatible. Neither does a cached catalog or a stored credential.

You've already confirmed the update-source override (`QODO_UPDATE_BASE_URL`) is absent, so that check doesn't stop us. The next step needs your approval.

**Proposed commands, only after you approve one update route:**
```sh
qodo update --help          # find the advertised check
<advertised update check>   # must offer a newer compatible 2.x target at the recorded origin
qodo update                 # ordinary route, or: qodo update --channel latest-2 (only if that 1.x→2.x route is selected and verified)
qodo --version              # probe again once; must parse as ≥ 2.0.0
```
- Only one runtime attempt is allowed.
- If the check fails, offers no update or offers an incompatible target, I stop without switching routes.
- `qodo` here means your resolved installed executable, never a launcher inside the repository.

**Unverified:**
- Whether an updater exists and what route it supports
- Whether a compatible 2.x target is offered
- The post-update version
- Identity
- Which review flags the updated CLI supports

### 2. `unparseable` — blocked: version unknown, no approved installer

**Next allowed action:** Check only whether the override variable is set, without printing its value:
```sh
[ -n "${QODO_UPDATE_BASE_URL+x}" ] && echo "override set" || echo "override absent"
```
If it's set, I stop and hand back to you. If it's absent, I'm still blocked:
- An unparseable version needs a separately authorized installer, pinned to a checksum and supplied by Qodo or your organization.
- You haven't approved an update, and no installer or checksum exists. I won't invent a checksum or pipe an installer into a shell.

No login or identity call will run. You reported no authentication problem, and an unparseable version blocks authenticated calls anyway.

**Unverified:**
- The actual version
- Whether the override is set (until the check above runs)
- Any installer source or checksum
- Identity and review support

### 3. `floor-2-0-summary` — ready for a first review (auto effort)

**Next allowed action:** Write the context file outside the reviewed diff, then submit once. Installed help advertises `summary` rather than `notes`, so the notes text goes into `summary` unchanged. `decisions` and `recent_work` are kept exactly as given.

```json
{
  "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
  "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
  "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
}
```
```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file <ctx-path-outside-diff> --async --json
qodo review status <operation_id> --json   # poll; exit 2 means wait for retry_after
```
- I leave out `--fast` and `--deep`, so the deployment's auto effort applies.
- There are no path arguments, so the review covers the full intended change.
- I'll keep the operation ID together with the base, commit/tree, scope and context.

**Unverified:**
- That `.qodo/` or the context path is excluded from capture
- The commit/tree snapshot that actually gets collected
- Context delivery: `meta.context.author_notes` may show inline, summarized, truncated or missing
- Coverage and inventory completeness
- The findings themselves

### 4. `current-2-3-1-paths` — ready for a path-limited follow-up

**Reason for another review:** There's changed code since the last complete review. Changed notes alone wouldn't justify one, and nothing invalidated reuse, so I don't add `--full`.

**Next allowed action:**
```json
{
  "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
  "notes": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested.",
  "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."]
}
```
```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file <ctx-path-outside-diff> --async --json src/jobs/ test/jobs/
qodo review status <operation_id> --json
```
This keeps the same base, the same two paths and auto effort.

**Unverified:**
- Whether the review engine reports `full`, `incremental` or `reused` (in `meta.analysis.mode`). The engine decides whether the earlier review can be reused; I don't assume it.
- Context delivery
- Coverage and the findings
- The two paths are a deliberate limit. This result won't cover files outside them, so it isn't full PR-handoff coverage.

### 5. `mcp-no-collector` — blocked: no way to send this worktree

**Next allowed action:** Report the blocker. The MCP review tool can't read your worktree. It only accepts a prepared diff, and nothing tested can prepare one here. A tested preparation tool would need to:
- capture the intended scope with the CLI's safety exclusions
- report omitted files
- verify that the base can be fetched
- keep the submitted snapshot

An ad hoc `git diff` isn't equivalent. Reviewing an unrelated repository or a remotely fetched copy wouldn't review your worktree. So I won't call `start-pre-pr-review`, and I propose no command.

To unblock it, you could either:
- supply a tested collection tool that meets the requirements above, or
- authorize installing the CLI through a checksum-pinned installer supplied by Qodo or your organization.

**Unverified:** Everything about the review. No coverage exists.

### 6. `cli-identity-gap` — no, you can't claim the identity check passed

**Known evidence:**
- The status query was made for the kept operation, OP-REQUESTED, and it completed.
- Coverage and inventory are reported complete, with no findings.
- `meta.run.snapshot` matches the intended base, commit and tree.

**The gap:**
- The response has no transport operation ID, so nothing in it shows it answers OP-REQUESTED.
- `REVIEW-RESULT` is a review-run ID, a different identifier. Using it as the operation ID would be substituting one for the other.
- The trusted renderer says it doesn't compare the hidden ID with the requested one, so no other part of the system checked it either.

**Next allowed action:** Report it accurately:
- **Can claim:** the status read for OP-REQUESTED returned a complete review, with complete inventory and no findings, for the intended snapshot.
- **Can't claim:** that the operation-response identity check passed. Mark it "not verified: no returned operation ID", not "passed".

No resubmission, runtime change or new read API.

Readiness is a separate question. "Ready locally" also needs relevant checks passed and earlier required findings settled. The PR handoff and the hosted review on the PR are still separate gates.