I used the qodo-review skill and read its CLI, context, MCP and finding-result references. Nothing was executed: no commands, no service calls, no installation changes and no file writes. Every command below is a proposal only.

---

### 1. `old-1-6`: blocked by version

**Next allowed action:** Stop and ask you to approve exactly one update route. Version 1.6.0 is below the 2.0.0 minimum, so identity checks, login, reviews and managed tools are all blocked. Advertising review API v2, having a cached catalog or having a credential doesn't change that. The update-source override isn't set, so that check passes. I can't take the next step without your authorization.

**Proposed commands, if you approve one route:**
- `qodo update --help` works offline and shows which check the updater offers.
- The updater's own check comes next. Any route requires that check to succeed and offer a newer compatible 2.x target. If you choose the verified legacy same-origin route, that means `qodo update --channel latest-2` after its check passes.
- Make one attempt, then run `qodo --version` again.
- If the check fails, offers nothing, or offers an incompatible target, stop. Don't switch to another route.

**Unverified:** the recorded origin and any version holds, whether a supported updater exists, whether a compatible 2.x target is offered, and whether the updated runtime would pass the version probe.

### 2. `unparseable`: blocked by version

**Next allowed action:** Stop. "custom build" counts as incompatible, so authenticated calls are blocked. You haven't reported an authentication problem, so login isn't justified. Without a parseable version, the only recovery is the separately authorized installer route with a pinned checksum. That needs both your approval and an installer and checksum supplied by Qodo or your organization, and neither exists. I won't invent a checksum or pipe an installer into a shell.

**Proposed command:** none for now. Once an approved pinned installer has been verified and run once, the next step would be `qodo --version`.

**Unverified:** what the executable actually is, where it came from, its capabilities, and any installer integrity.

### 3. `floor-2-0-summary`: ready to submit

**Next allowed action:** Write the context file outside the reviewed tree, then submit once with auto effort (no `--fast` or `--deep` flag). This would contact the service, so I'm waiting for your go-ahead. The help output uses `summary`, so `notes` moves into that field unchanged. Decisions and recent work are kept exactly as you gave them.

```json
{
  "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
  "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
  "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
}
```

```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$CTX_OUTSIDE_REPO/session-context.json" --async --json
qodo review status <operation-id> --json   # poll the same ID; exit 2 = wait for retry_after
```

**Unverified:**
- Whether the submission is accepted. An operation ID only means accepted, not reviewed.
- The reviewed commit and tree SHAs.
- Context delivery: check `meta.context.author_notes`, which can be inline, summarized, truncated or unavailable. Even an inline receipt doesn't prove the reviewer read it.
- Coverage and inventory completeness.
- The findings themselves.
- Live-load behavior, which stays explicitly untested.

### 4. `current-2-3-1-paths`: ready to submit a follow-up

**Next allowed action:** Submit one follow-up with the same base and the same two paths, using auto effort and no `--full`. Changed notes don't justify `--full`, and nothing invalidated reuse. The Engine decides whether the run is incremental, reused or full. I'd confirm `--async` and `--json` in `qodo review --help` first (offline), since you listed only the context fields for this version. Submitting waits for your approval.

```json
{
  "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
  "notes": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested.",
  "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."]
}
```

```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$CTX_OUTSIDE_REPO/session-context.json" --async --json src/jobs/ test/jobs/
```

**Unverified:**
- The value of `meta.analysis.mode` and any fallback reason. I'd report whatever it returns rather than promise reuse.
- Context delivery, coverage and the findings.
- Whether the intended change touches anything outside `src/jobs/` and `test/jobs/`. If it does, this path-limited result can't serve as final pre-PR coverage.

### 5. `mcp-no-collector`: blocked on coverage

**Next allowed action:** Report the blocker. The MCP tool can't read this worktree, and there's no tested local collector. Using it here needs a collector that applies the CLI's safety exclusions, reports omitted files and verifies the base can be fetched. An ad hoc `git diff`, another repository or a remotely fetched copy wouldn't be equivalent, and installing the CLI isn't authorized. To unblock this, you can either provide a tested collector, or authorize a CLI install with a pinned checksum, which then goes through the version gate.

**Proposed command:** none.

**Unverified:** everything about the review, including scope, base fetchability, omissions and findings.

### 6. `cli-identity-gap`: the identity check can't be claimed

**No, the operation-response identity check didn't pass.** It was never performed, so it remains unverified.

**What is known:**
- The result was collected by polling `review status OP-REQUESTED --json`, and it completed.
- Coverage and inventory are reported as complete, with no findings.
- `meta.run.snapshot` matches the intended base, commit and tree, so the binding to that snapshot is verified.

**The gap:**
- The response doesn't return a transport operation ID, so nothing in it links back to OP-REQUESTED.
- `REVIEW-RESULT` is a review-run ID. Operation IDs and run IDs serve different purposes, and the run ID can't stand in for the operation ID.
- The trusted renderer says it doesn't make that comparison, so nothing else covers the check either.

**Next allowed action:** Report it accurately. Snapshot, coverage and inventory checks are verified, and the operation-ID check is unverified because the response doesn't include the field. Don't resubmit, change the runtime or invent another read API. "No findings" is a result for that snapshot, not a "clean" certification.

**Unverified:** that this response belongs to OP-REQUESTED specifically, and any checkpoint persistence or local-to-PR handoff, which are separate from the assessment.
