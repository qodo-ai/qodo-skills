I read the qodo-review Skill, `references/local-triage.md` and the replay-key section of `references/mcp-review.md`. Everything below is a proposal only. I ran no commands, called no tools, wrote no files and changed no finding state.

---

### 1. `metadata-only`: send the key in request metadata

F-A and F-B share the same `local_review_id`, reason and explanation, so they go in one batch. The schema has no `idempotency_key` argument, so the key goes only in the host's documented `_meta` field. I don't add a key field the schema doesn't advertise.

```json
{
  "tool": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<K1: new unique value, e.g. a UUID, made once for this invocation>" }
}
```

**Keeping the key:** Before sending, save K1 together with the exact request. If the response is lost or unclear, resend the identical request with K1, byte for byte. This tool has no pollable handle, so I won't invent a polling step. An unknown outcome doesn't justify a new key.

**Checking the outcome:** Check each finding's result separately. A finding succeeded only if it returns `status: dismissed` and the stored reason and explanation match the request. Report `reconciled` on its own line. If it is `false`, the status was saved but downstream sync isn't finished. That is not a failed write. `already_dismissed`, `conflict` or `not_found` are not new successful writes. Finally, read back what is stored for both findings.

### 2. `no-replay-transport`: don't send the write

This host has no replay key in the schema and can't send request metadata. There is also no trusted CLI. So the only available write would have no replay protection, and I won't submit it. **Next step:** tell you that this host can't make a replay-safe write.

**Not done:** No dismissal is stored for F-A or F-B. Both are still open in the local review. Your authorization and the code/test evidence still apply, so a host that supports the `_meta` key (as in case 1) or a trusted CLI could record them later.

### 3. `prior-outcomes`: nothing new was saved

- **F-A:** It was already dismissed. The stored reason is still `deferred` with "Awaiting a separate migration." Your requested `false_positive` reason and explanation were **not** saved. The finding is dismissed, but under the earlier decision, not yours.
- **F-B:** `conflict`. This is not a success, and F-B has no new stored dismissal.
- **What I can't claim:** that the new reason was recorded, or that the review is clean. Zero open findings wouldn't make it clean either, and F-B is unresolved.
- **Next step:** stop and report. Replacing F-A's stored decision or retrying F-B would need new evidence or more authority, and you've said there is none.

### 4. `saved-sync-pending`: one new sync attempt with a new key

**What happened:** The dismissal is saved. The readback shows `false_positive` with the requested explanation stored for F-C. Only downstream sync is incomplete (`reconciled: false`). This is not a failed write.

**Why the old key won't work:** The original operation is complete. Resending with the original key would just return the stored result without calling the handler, so sync would never be retried. Your one permitted attempt therefore needs a **new call with a new key (K2)** and the same business arguments:

```json
{
  "tool": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-C"],
    "local_review_id": "L-CURRENT",
    "reason": "false_positive",
    "explanation": "<the exact explanation from the original request>"
  },
  "_meta": { "io.qodo/idempotency-key": "<K2: new unique value, different from K1>" }
}
```

**Key handling:** Keep both the original request/key/receipt and the new K2 request and its result. If the K2 response is lost, recover by resending exactly with K2. Don't create a K3.

**Checking:** The status endpoint is idempotent, so it should keep the stored decision and only retry the sync. Expect `already_dismissed` with the matching reason and explanation. Read back F-C again. If `reconciled` is `true`, report sync as complete. If it is still `false`, report it as incomplete and stop, because only one attempt was allowed.

### 5. `uncertain-write`: recover the original operation, no new key

We don't know if the write happened. **Next step:** collect the original operation through its retained receipt, since this host supports collecting it. If collection gives no answer, resend the exact original request with the original key. Then read back F-C's stored state.

**A new key is not justified.** It would start a new call based on a guess about an outcome we don't know. A new key is only appropriate after storage is confirmed and a separate sync attempt is authorized, as in case 4. If neither collecting nor resending settles the outcome, report that recovery wasn't possible. Don't claim the status was stored or synced.
