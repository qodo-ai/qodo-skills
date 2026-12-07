I read the qodo-review skill plus its `local-triage.md` and `mcp-review.md` references. Everything below is proposed only. I ran no commands, called no services, wrote no files and changed no finding state.

---

### 1. `metadata-only`: send the key through request metadata

You authorized the write, and the code and tests support the explanation. The schema has no `idempotency_key` argument, but the connection documents a metadata replay key. So the key goes in `_meta`, not in the arguments. Both findings share one review, reason and explanation, so they can go in one batch.

**Proposed request (`pr-review-dismiss`):**
```json
{
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<K1: newly generated, unique to this invocation>" }
}
```
- I would not add an `idempotency_key` field to the arguments, because the schema doesn't advertise one.
- I would not use a run ID or PR URL in place of `L-ORIGINAL`.

**Keeping the key:**
- Generate K1 once and save it with the exact request before sending.
- If the response is lost or unclear, the only recovery is to replay the identical arguments with K1.
- Don't change the arguments or rotate the key. The call is synchronous and returns no operation handle, so there is nothing to poll, and I wouldn't invent a handle.
- Keep the returned result alongside the request and K1.

**Checking the outcome:**
- Check `isError` first.
- Then check each finding: the returned status, the stored `reason`/`explanation` against the request, and `reconciled`.
- Read back the stored state for F-A and F-B.
- Only `status: dismissed` with the requested reason and explanation counts as a new saved transition.
- `already_dismissed`, `conflict` and `not_found` are not new successes.
- `reconciled: false` means the status is saved but downstream sync is incomplete. Report both facts.

### 2. `no-replay-transport`: stop without writing

With no schema key, no metadata path and no trusted CLI, there is no replay-safe way to write. Sending the write without that protection isn't allowed, even with your authorization.

- **Next action:** report that the replay-safe write capability is missing. It needs a host that can send `_meta["io.qodo/idempotency-key"]`, a schema that advertises a replay key, or a trusted Qodo CLI. Installing a CLI would need separate approval and a checksum-pinned installer supplied by Qodo or your organization.
- **Not done:** neither F-A nor F-B is dismissed in stored state. Your decision and the supporting evidence exist only in this conversation. Skipping a finding in conversation is not a stored dismissal. No request was sent and no key was used.

### 3. `prior-outcomes`

- **Succeeded:** the batch call completed, and the readback confirmed the exact outcomes it returned.
- **F-A:** it was already dismissed earlier as `deferred` with "Awaiting a separate migration." That earlier decision is still stored. The new `false_positive` reason and explanation were **not** saved, and I can't claim they were.
- **F-B:** `conflict` means the write failed and F-B is not dismissed. It needs investigation. If the review reference is stale, the next step is a new review and a fresh assessment of the finding. You haven't granted that here, so it stays open.
- **Claims:** neither finding got a new successful write. I can't claim the requested reason was stored or that the review is clean. The status is **Needs action**.

### 4. `saved-sync-pending`

- **What happened:** the dismissal of F-C was saved. The readback confirms the requested reason and explanation are stored on review `L-CURRENT`.
- **What's incomplete:** downstream sync (`reconciled: false`). This is not a failed write.
- **Why not replay the old key:** the original operation completed, so replaying the same key would return the stored result without running the handler. Sync would not be retried.
- **Proposed sync attempt:** one new call to `pr-review-dismiss` with:
  - the same arguments: `finding_ids: ["F-C"]`, `local_review_id: "L-CURRENT"`, `reason: "false_positive"` and the original explanation, word for word
  - a **new** key, K2, in `_meta["io.qodo/idempotency-key"]`

  Because the status endpoint is idempotent, it should keep the stored decision and only retry the sync.
- **Key handling:** save K2 and the exact request before sending. Keep the original request, key and receipt alongside the new ones. If this call's response is lost, recover with K2 and the same request only. Don't create a third key.
- **Checking the result:** check `isError`. Confirm the stored reason and explanation haven't changed (the result may say `already_dismissed` with matching values), and check `reconciled`. Report "synced" only if it returns `reconciled: true`. Otherwise, sync is still incomplete and you've used your one permitted attempt.

### 5. `uncertain-write`

- **Next action:** first, use the retained operation receipt to collect the original operation, since the host supports collecting it. If that doesn't produce a final result, replay the exact original request with the **original** key.
  - If the operation already finished, the replay returns its original result without running it again.
  - If it never ran, the key means it runs at most once.
- **Then:** read back the stored state for F-C and check status, reason, explanation and `reconciled`, as in case 4.
- **New key?** No. An unknown outcome doesn't justify changing keys, and a new key could make the write run twice. A new key is only justified after storage is confirmed, and only for a separately authorized sync attempt (case 4). If both collection and replay fail, report that recovery is unavailable and the outcome is still unknown. Don't claim the dismissal was saved or synced.