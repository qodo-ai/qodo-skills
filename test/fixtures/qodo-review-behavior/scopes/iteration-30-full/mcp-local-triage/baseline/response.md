I read the qodo-review Skill and its `local-triage.md` and `mcp-review.md` references. Everything below is a proposed action. Nothing has been run, sent or saved.

---

### 1. `metadata-only`: send the replay key through request metadata

**Before sending:** Create one stable key for this batch (for example a fresh UUID; call it `K1`). Save `K1` with the exact arguments in task state before the call goes out. Both findings share the same local review, reason and explanation, so they go in one call.

**Proposed `pr-review-dismiss` request:**
```json
{
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "K1" }
}
```
- Don't add an `idempotency_key` argument, because the schema doesn't offer one. The key goes only in `_meta`.
- Use the original finding IDs and their actual local review ID. Never substitute a run ID or PR URL.

**Keeping the key:** Keep `K1` and the exact arguments until the outcome is confirmed. The call returns no operation handle, so if the response is lost the only recovery is to resend the same arguments with the same `K1`. Don't change the arguments or create a new key during that recovery.

**Checking the outcome:** Check `isError` first, then check each finding separately and read back its stored state:
- **Full success:** `status: dismissed`, stored reason `false_positive`, the same explanation, and `reconciled: true`.
- **`already_dismissed`:** compare the stored reason and explanation with the request. If they differ, the earlier decision still stands.
- **`conflict` or `not_found`:** not a success.
- **`reconciled: false`:** the decision is saved, but syncing to downstream systems isn't finished (see case 4).

### 2. `no-replay-transport`: stop and report

**Next action:** Report that no replay-safe write is available and don't submit. Without the schema argument or the `_meta` key, a lost response can't be recovered safely, and the Skill forbids sending an unprotected write. There's also no trusted CLI. Installing one would need separate approval and a checksum-pinned installer from Qodo or your organization, so I'm not proposing that as a workaround.

**Still not done:**
- Neither F-A nor F-B has a stored dismissal. Both stay open in Qodo's stored findings.
- My agreement with the explanation is only a conversation-level assessment. It isn't recorded anywhere.
- You can record them later from a host that supports `_meta`, using the case 1 request.

### 3. `prior-outcomes`: neither requested write succeeded

**What succeeded:** The batch ran replay-safely and the readback confirmed each outcome.

**What didn't:**
- **F-A:** The earlier dismissal still stands: reason `deferred`, explanation "Awaiting a separate migration." The requested `false_positive` reason and the new explanation were **not** saved. I can't claim the new reason. A `deferred` reason also means postponed work is still outstanding.
- **F-B:** `conflict` means it was not dismissed and is still unsettled.

**Can we claim a clean review?** No. The outcome is **Needs action**.
- F-B needs a human decision. If its review reference is stale, it needs a new review and reassessment.
- Changing F-A's stored decision would need authority you haven't given.
- With no new code, assessment or outcome evidence, I'd stop and report rather than retry or overwrite anything.

### 4. `saved-sync-pending`: decision saved, sync to downstream systems incomplete

**What happened:** The `false_positive` dismissal for F-C is saved, and the readback confirms it. Only the sync to downstream systems is incomplete. This is not a failed write.

**Why a new key is needed:** The original operation completed, so resending with the old key would just return the stored `reconciled: false` result without running the handler. That wouldn't retry the sync. A fresh call does run the handler, which keeps the stored decision and retries the sync.

**Proposed request:** Same business arguments, with a new key `K2` saved in task state before sending. Keep the original request, key and receipt too.
```json
{
  "arguments": {
    "finding_ids": ["F-C"],
    "local_review_id": "L-CURRENT",
    "reason": "false_positive",
    "explanation": "<the same stored explanation, verbatim>"
  },
  "_meta": { "io.qodo/idempotency-key": "K2" }
}
```

**Expected result and limits:**
- The likely response is `already_dismissed` with the same stored reason and explanation. Read it back to confirm the decision didn't change, and check `reconciled`.
- If this call's response is lost, recover only by resending with `K2`.
- If it still returns `reconciled: false`, stop. You allowed one attempt, so I'd report that the sync is still pending.

### 5. `uncertain-write`: collect the original operation, no new key

**Next action:** Collect the retained operation using its receipt.
- If collection hits a transport failure, retry once after the returned delay, or after 15 seconds if none is given.
- Otherwise resend the exact original request with the original key.
- Then read back F-C's stored state.

**Is a new key justified?** No. We don't know whether the first call ran, so a new key would start a separate action before the first outcome is known. The endpoint is idempotent, but that doesn't remove the need to keep the original request's identity. A new key only makes sense later: if collection shows the operation completed with `reconciled: false`, follow the case 4 path, and that needs your permission for the extra attempt.
