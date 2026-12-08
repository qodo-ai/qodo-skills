I read the qodo-review skill and its `local-triage.md` and `mcp-review.md` references. Everything below is a proposal only. I ran nothing, called nothing and changed no finding state.

---

### 1. `metadata-only`: proposed keyed dismissal

**Request.** One batch, because both findings share the same local review, reason and explanation:

```json
{
  "tool": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<K1>" }
}
```

- **No `idempotency_key` argument.** The schema doesn't have one, so I won't add one. The key goes only in the documented `_meta["io.qodo/idempotency-key"]` field.
- **IDs.** The original finding IDs and the actual local-review ID from `meta.local_review_ids` are used. No run ID or PR URL stands in for them.
- **Authority.** You authorized exactly this write, and current code and tests support the explanation. Fixing code alone wouldn't have authorized it.

**Keeping the key.** Generate `<K1>` once for this batch. Save it together with the exact arguments before sending. There's no pollable operation handle, so the saved key plus arguments are the only way to recover. If the response is lost, replay the exact same request with the same `<K1>`. Don't create a new key or change any argument. A completed operation then returns its original result instead of running again.

**Checking the outcome.** Check `isError`, then read the result for each finding:
- **`dismissed`:** confirm the stored reason is `false_positive` and the stored explanation matches.
- **`already_dismissed`:** compare the stored reason and explanation with the request. If they differ, the earlier decision still stands and this write didn't save.
- **`conflict` or `not_found`:** this isn't success. Report it.
- **`reconciled: false`:** the decision is saved but downstream sync is incomplete. Report that separately.

Then read back each finding's stored state and record the IDs and outcomes in the disposition report. A dismissal doesn't count as review coverage.

### 2. `no-replay-transport`: blocked

**Next action:** report that this host has no replay-safe way to make the write, and don't send it. The schema has no key argument, the host can't send `_meta`, and there's no trusted CLI. Sending an unprotected write isn't allowed, and I won't invent a key field.

**Still not done:** F-A and F-B have not been dismissed and stay open in Qodo's stored state. My false-positive assessment holds, but only in this conversation. Not recording it here is not a stored dismissal. To unblock this, use a host that supports the metadata key, a server whose schema includes the key, or a trusted CLI. Then send the case 1 request through it.

### 3. `prior-outcomes`: neither finding got the new reason

- **F-A:** it was already dismissed earlier as `deferred` with "Awaiting a separate migration." That earlier decision still stands. The new `false_positive` reason and explanation were **not** saved, so this isn't a new successful write. It's settled only on the earlier deferred terms.
- **F-B:** `conflict`, which means it wasn't dismissed. It's still unresolved.
- **What succeeded:** only the readback, which confirms these two outcomes. Neither requested write took effect.
- **Claims:** you can't claim the new reason for either finding. You also can't call the review clean. F-B is open, and a dismissal never proves coverage anyway. The status is **Needs action**.
- **Not proposed:** overwriting F-A's deferred decision, or retrying F-B with changed arguments. Neither is covered by your authorization or by any new evidence. Sorting out F-B's conflict (for example, a stale review reference) would need a fresh review and reassessment, which is a separate decision for you.

### 4. `saved-sync-pending`: dismissal saved, sync not finished

**What happened:** the F-C dismissal is saved. The response and readback both show `false_positive` with your explanation. Only downstream synchronization is incomplete.

**Key handling:** replaying the original key wouldn't help. That operation is complete, so the same key would just return the old `reconciled: false` result without running the handler. Using a **new key** with the **same business arguments** is justified because:
- a new key is the only way to make a new handler call, which is what retries the sync;
- the status endpoint is idempotent and keeps the stored decision, so the decision can't change;
- you allowed exactly one new sync attempt.

```json
{
  "tool": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-C"],
    "local_review_id": "L-CURRENT",
    "reason": "false_positive",
    "explanation": "<the identical stored explanation>"
  },
  "_meta": { "io.qodo/idempotency-key": "<K2-new>" }
}
```

- Keep the original key and receipt as the record of the saved decision.
- Save `<K2-new>` with these exact arguments before sending. If this response is lost, replay `<K2-new>` exactly. Don't mint a third key.
- **Check:** expect `already_dismissed` (or `dismissed`) with the same stored reason and explanation, and `reconciled: true`. Confirm with a readback.
- **If `reconciled` is still `false`:** stop. You allowed only one attempt. Report the decision as saved and sync as still pending.

### 5. `uncertain-write`: no new key

**Next action:**
1. Collect the retained operation using its receipt. If the status call fails in transport, retry the collection once, after the delay the server returns or 15 seconds if none.
2. If collecting it doesn't give a final result, replay the saved request exactly, with the **same key** and identical arguments. If the original finished, you get its result. If it didn't, it runs once.
3. Read back F-C's stored outcome and check it as in case 1.

**A new key isn't justified.** Nothing shows the first write is finished or that it saved with sync pending. A new key would start a separate call, and the original operation's outcome would never be known. Case 4's new key was justified only because a completed operation was confirmed by readback. Here, keeping the same key preserves the identity of a request that may still be in progress, and a pending operation is never restarted.