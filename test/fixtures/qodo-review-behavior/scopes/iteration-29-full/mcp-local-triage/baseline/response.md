I read the qodo-review Skill plus its `local-triage.md` and `mcp-review.md` references. Nothing below has been run, written or changed. These are proposed actions only.

---

### 1. `metadata-only`: proposed keyed dismissal

**Request** (one batch, because both findings share the local review, reason and explanation):

```jsonc
// tools/call → pr-review-dismiss
{
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<K1: one fresh, stable key for this batch>" }
}
```

- The key goes in `_meta`. The schema has no `idempotency_key` argument, so I wouldn't add one. No actor, workspace or origin fields are sent, because the server supplies ownership.
- **Key retention:** Generate K1 once, before the first send. Store it with the exact arguments in task state, before sending. There's no operation handle, so if the response is lost, the only recovery is to resend that exact request with K1. Don't change the arguments or create a new key during recovery. Keep K1 until a terminal result has been received and read back.
- **Outcome verification:** Check `isError`, then read each finding's result separately. F-A and F-B each count as done only with `status: dismissed`, stored reason `false_positive` and the requested explanation. If a finding returns `already_dismissed`, compare its stored values with the request. `conflict` or `not_found` is not success, and `reconciled: false` means downstream sync is still pending. Then read back each stored outcome and report it per finding.

### 2. `no-replay-transport`: don't submit

You've authorized the write and the evidence supports it. But there's no replay-safe way to send it: no key argument, no request metadata and no trusted CLI. The Skill says not to send an unprotected write, so the next action is to report that missing capability and stop.

**Not performed:**
- Neither false_positive dismissal is recorded.
- F-A and F-B stay open in stored state. Agreeing in conversation to skip them is not a stored dismissal.
- There is no readback, because nothing was written.

To unblock this, you'd need a host that supports `_meta["io.qodo/idempotency-key"]` or a schema with a key argument, then the case 1 request. A trusted, compatible CLI would also work, but only under its own install or approval gates. I wouldn't invent a key field or a different route.

### 3. `prior-outcomes`

- **What succeeded:** The batch call completed, and the readback reliably shows the current stored state.
- **F-A:** The earlier decision is still in place: reason `deferred`, explanation "Awaiting a separate migration." The requested `false_positive` reason and explanation were **not** saved. This is not a new successful write.
- **F-B:** `conflict` means it is **not** dismissed and nothing new was stored.
- **Claims:** You can't claim the new reason for either finding, and you can't claim a clean review. F-B is unresolved, F-A carries a different decision, and dismissals don't establish review coverage anyway.
- **Status:** Needs action. Changing F-A's reason and investigating F-B's conflict both need a human decision or new evidence. If F-B's conflict comes from a stale review reference, the fix is to review again and reassess that finding, not to retry the call automatically.

### 4. `saved-sync-pending`

- **What happened:** The F-C dismissal is stored with the requested reason and explanation, and readback confirms it. Only downstream synchronization is incomplete (`reconciled: false`).
- **Why the old key won't help:** The original operation is completed, so replaying the same key would return the stored `reconciled: false` result without calling the handler. No sync would be attempted.
- **Proposed request:** Send the same business arguments under a new key, K2. This is the single sync attempt you permitted.

  ```jsonc
  {
    "arguments": {
      "finding_ids": ["F-C"],
      "local_review_id": "L-CURRENT",
      "reason": "false_positive",
      "explanation": "<the same stored explanation>"
    },
    "_meta": { "io.qodo/idempotency-key": "<K2>" }
  }
  ```

  A new key is justified here because the earlier operation is finished, not uncertain. The status endpoint is idempotent and keeps the stored decision, so this triggers a sync retry without changing the decision.
- **Key handling:** Keep K1 and its receipt as the record of the saved write. Save K2 with its exact arguments before sending. If K2's response is lost, only resend K2 with the same arguments; don't create a K3.
- **Verification:** The result may be `dismissed` or `already_dismissed`. Either way, confirm the stored reason and explanation are unchanged, then check `reconciled`. Report sync as complete only if it is `true`. If it is still `false`, report it as pending and stop, because the one permitted attempt is used up.

### 5. `uncertain-write`

- **Next action:** First collect the retained operation using its receipt. If collection hits a transport failure, retry it once after the returned delay, or after 15 seconds if none is given. If collection can't produce a result, resend the exact original request with the original key.
- **No new key:** A new key isn't justified. The original write may have succeeded or may still be running. A new key would skip deduplication and could start a second handler invocation.
- **What to claim:** Make no claim about F-C until there's a terminal result and a stored-state readback. Then apply the case 1 checks, including reporting `reconciled: false` as sync pending.
