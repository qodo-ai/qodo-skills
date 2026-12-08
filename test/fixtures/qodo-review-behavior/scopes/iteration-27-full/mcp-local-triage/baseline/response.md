I read the qodo-review skill and its `local-triage.md` and `mcp-review.md` references. These are proposals only. I didn't run any calls, write any files or change any finding states.

---

### 1. `metadata-only`

The schema has no `idempotency_key` argument, but the host can send request metadata. The skill says to put the replay key in `_meta["io.qodo/idempotency-key"]` instead. You authorized it, and the code and tests support the explanation, so F-A and F-B can go in one batch. They share one `local_review_id`, one reason and one explanation.

**Proposed request** (check the live schema first):
```json
{
  "tool": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<K1: one new opaque key for this batch>" }
}
```
- Don't add an `idempotency_key` argument the schema doesn't list. Use the IDs exactly as given; never swap in a run ID or PR URL.

**Key retention:**
- Generate K1 once and save it with the exact arguments before sending.
- There's no operation handle to poll. If the response is lost, the only recovery is to resend the identical arguments with K1.
- Don't send a new key or changed arguments to recover. Keep K1 and the receipt in task state after it finishes.

**Outcome verification:**
- Check `isError` first.
- For each finding, check the returned status, stored `reason`, stored `explanation` and `reconciled`.
- Read back the stored state for each finding. Only `dismissed` with the requested reason and explanation counts as a successful write.
- `already_dismissed` with different values, `conflict` and `not_found` are not successes.
- `reconciled: false` means the decision was saved but downstream sync is unfinished.
- Recording a dismissal doesn't add review coverage or settle any other finding.

### 2. `no-replay-transport`

**Next action:** don't send the dismissal. The schema has no key argument and the host can't send metadata, so there's no replay-safe way to write. There's no trusted CLI either. Report the missing capability and don't send an unprotected write.

**Not done:**
- No dismissal is stored for F-A or F-B. Both stay open in the Qodo inventory.
- Your authorization and the supporting evidence stay on record. Skipping the findings in conversation is not a stored dismissal.

**To unblock:** use a host that sends `_meta` replay keys, a schema with `idempotency_key`, or a trusted CLI. Then submit the case 1 request.

### 3. `prior-outcomes`

**Succeeded:** the batch call completed and the readback confirmed its outcomes. That's all. No new dismissal was written.

**Not done:**
- **F-A:** `already_dismissed` keeps the earlier decision: `deferred`, "Awaiting a separate migration." The requested `false_positive` reason and its explanation were **not** saved. Don't report F-A as a false positive. It's deferred work.
- **F-B:** `conflict` is not a success. F-B is not dismissed.

**Claims:** you can't claim the new reason. You can't claim a clean review either: F-B is unresolved and F-A is only deferred. The status is **Needs action**.

**Next steps:**
- Don't try to overwrite F-A's stored decision. Nothing gives authority to do that.
- For F-B: if the conflict comes from a stale review reference, run a new review and reassess before acting. No new evidence was supplied, so stop here and report.

### 4. `saved-sync-pending`

**What happened:** the dismissal of F-C is stored with the requested reason and explanation, and the readback confirms it. That part succeeded. Only downstream sync is unfinished (`reconciled: false`).

**Why replaying the old key won't help:** the original operation is complete. Resending the same key just returns the saved result (`reconciled: false`) without running the handler, so no sync happens.

**Proposed request:** one new call with the same arguments and a **new** key, K2. This is justified because the original operation is complete, the stored state is confirmed, and you permitted one new sync attempt. The idempotent endpoint keeps the stored decision and retries sync.
```json
{
  "tool": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-C"],
    "local_review_id": "L-CURRENT",
    "reason": "false_positive",
    "explanation": "<the exact explanation from the original request>"
  },
  "_meta": { "io.qodo/idempotency-key": "<K2: new key>" }
}
```

**Key handling:**
- Keep K1 and its receipt as the record of the saved decision.
- Save K2 with these arguments before sending. If this response is lost, recover only by resending with K2.
- Don't change the reason or explanation.

**Verification:**
- Expect `already_dismissed` with the same stored reason and explanation, plus `reconciled: true`. Confirm with a readback.
- If `reconciled` is still false, stop. The one permitted attempt is used up. Report the decision as saved and sync as still unfinished.

### 5. `uncertain-write`

**Next action:** collect the original operation using the saved receipt.
- If collecting fails because of a transport error, retry once after the returned delay, or after 15 seconds if none is given.
- If collecting isn't possible, resend the exact original request with the original key. If the first call finished, the dedup layer returns its result without running the handler again.
- Then read back F-C's stored state and check it the same way as in case 1.

**New key:** not justified. Nobody knows yet whether the first write finished. A new key would start a second handler call before the first outcome is known. A new key only becomes reasonable in a situation like case 4, where the original operation is confirmed complete, the stored state is confirmed by readback, and you've authorized a new sync attempt.

Until there's a final result and a readback, report F-C's dismissal as unconfirmed, not as saved.
