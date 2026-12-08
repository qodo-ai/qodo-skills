I read the qodo-review skill and its `local-triage.md` and `mcp-review.md` references. Nothing below has been run, sent or written. These are proposals only.

---

### 1. `metadata-only`: proposed keyed dismissal

**Before sending:** check the live `pr-review-dismiss` schema to confirm its fields. Both findings share the same local review, reason and explanation, so one batch is correct.

**Proposed request:**
```json
{
  "tool": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<K1: one freshly generated random key for this batch>" }
}
```
- Don't add an `idempotency_key` argument. The schema doesn't have one, so the key goes only in the documented `_meta` field.
- `local_review_id` is L-ORIGINAL, taken from the local result. Never use a run ID or PR URL in its place.

**Keeping the key:** generate K1 once, before the first send. Save it together with the exact arguments in task state, and add the result once it arrives. There's no pollable operation handle, so the only recovery for a lost response is to resend the exact same request with K1. Don't change any argument and don't create a new key, because a new key would be a second, separate write.

**Checking the outcome:** look at each finding separately:
- **Success:** `status: dismissed`, with the stored `reason`/`explanation` matching the request.
- **Saved, sync incomplete:** `reconciled: false` means the decision was saved but downstream sync isn't finished. Report it that way (see case 4).
- **Not a new write:** `already_dismissed` with different stored values, `conflict` and `not_found` are not successful new writes.

Then read back each finding's stored state. Report "dismissed as false_positive" only for findings the readback confirms.

### 2. `no-replay-transport`: don't submit

The host can't send `_meta` and the schema has no key argument, so there's no replay-safe way to write. Being authorized doesn't change that. The skill says not to send an unprotected write.

- **Next action:** report that this connection can't do a replay-safe dismissal. Ways forward:
  - a host that can send `_meta`
  - a server schema that has `idempotency_key`
  - a trusted CLI, which needs separate approval and a checksum-pinned installer from Qodo or your organization
- **Still not done:** the F-A/F-B dismissals and any stored-state readback. Both findings stay open in Qodo. The false-positive assessment, backed by current code and tests, exists only in the conversation. It isn't a stored dismissal.

### 3. `prior-outcomes`: what succeeded and what didn't

- **F-A:** `already_dismissed`. An earlier dismissal is still in place (reason `deferred`, explanation "Awaiting a separate migration."). The requested `false_positive` reason and explanation were **not** saved, so this wasn't a new successful write. Also, "deferred" means the concern was accepted and postponed, which disagrees with the current false-positive assessment. Flag that for you to decide.
- **F-B:** `conflict`. Nothing was saved and the finding isn't dismissed.
- **What can't be claimed:** that the new reason was recorded, or that the review is clean. F-B is still unsettled, and a dismissal never proves review coverage anyway.
- **Next action:** report and stop. There's no new code, evidence or authority, so don't automatically retry F-B or try to change F-A's reason. If the F-B conflict turns out to come from a stale review reference, the fix is to review again and reassess. The supplied facts don't show that.

### 4. `saved-sync-pending`: decision saved, sync incomplete

- **What happened:** the F-C false_positive dismissal **was saved**. Readback confirms the requested reason and explanation. Only downstream sync (`reconciled: false`) is incomplete.
- **Why a new key is needed:** the original operation K1 is completed. Resending with K1 would only return the stored `reconciled: false` result without running anything, so it can't retry the sync. Only a new handler call reaches the idempotent endpoint that retries sync.
- **Proposed request (your one permitted attempt):** same tool and the same business arguments as the original request: `finding_ids: ["F-C"]`, `local_review_id: "L-CURRENT"`, `reason: "false_positive"`, the original explanation. Send it with a **new** key K2 in `_meta["io.qodo/idempotency-key"]`.
  - Keep K1 and its receipt as the record of the original write.
  - Save K2 with its exact request. If K2's response is lost, recover only by resending with K2.
- **Expected result:** probably `already_dismissed` with stored values that match, plus a `reconciled` status. Count that as a sync retry, not a new dismissal. Read back the result.
  - If `reconciled` is still false, report sync as incomplete and stop. You permitted only one attempt.

### 5. `uncertain-write`: collect the original first

- **Next action:** collect the retained operation using its receipt. If that isn't conclusive, resend the exact original request with the original key. Either way you get the original result without a second write. Then read back stored state.
- **A new key isn't justified:** the outcome isn't known yet. A new key would start a separate handler call and hide whether the first one completed. A new key becomes appropriate only if the collected result is completed with `reconciled: false` and you approve a sync attempt. That's the case 4 path.
- **Until then:** report F-C's dismissal as unconfirmed. Don't say it was saved and don't say it failed.