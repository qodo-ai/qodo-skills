I read the qodo-review Skill, its local-triage reference and its MCP reference. Below are proposed actions only. Nothing was run, sent, written or changed.

---

### 1. `metadata-only`: proposed keyed dismissal

**Why this is allowed:** You authorized it explicitly. Current code and tests support the false_positive explanation. Both findings come from the same local review (L-ORIGINAL) and share one reason and explanation, so they can go in one batch. The schema has no `idempotency_key` argument, so the replay key goes in the host's documented request metadata. Do not add an `idempotency_key` argument.

**Proposed request (`pr-review-dismiss`):**
```json
{
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<K1: newly generated unique key>" }
}
```

**Keeping the key:**
- Generate K1 once and save it with the exact request before sending.
- Never regenerate K1 for this invocation. If the response is lost or uncertain, the only recovery is to replay the exact same request with K1.
- Don't poll. The call returns a result directly and gives no operation handle.
- If the outcome is still unknown after that replay, report it as unknown. Don't switch to a new key.

**Checking the outcome:**
- Check `isError` on the result.
- For each finding ID, read the per-finding outcome and the stored `reason` and `explanation`, and compare them with the request.
- A `status: dismissed` with matching values is a saved transition.
- `already_dismissed` with different stored values means the earlier decision is still in place. That is not a new write.
- `conflict` or `not_found` is not success.
- Report `reconciled` separately: `false` means the status is saved but downstream sync isn't finished.
- Read back each stored outcome before reporting success.

### 2. `no-replay-transport`: no write

**Next action:** Report that this host has no replay-safe way to make the write, and don't send it. The schema has no key argument, the host can't send request metadata, and there's no trusted CLI. The Skill forbids sending a status write without replay protection, and I won't invent a key field.

**Not done:**
- F-A and F-B have not been dismissed and stay open in their current state.
- Your authorization and the supporting evidence still stand and can be used later.
- Unblocking needs a host that can send `_meta["io.qodo/idempotency-key"]`, a schema that accepts a key, or a trusted CLI.

### 3. `prior-outcomes`: what happened

- **F-A:** `already_dismissed` with stored reason `deferred` and explanation "Awaiting a separate migration." That earlier decision is still in place. The requested `false_positive` reason and its explanation were **not** saved. This is not a new successful write.
- **F-B:** `conflict`. Nothing was saved, so this is not success.
- **What succeeded:** Only the call itself. It finished, and the readback confirms both outcomes. Neither requested false_positive dismissal was recorded.
- **What can't be claimed:** You can't claim F-A has the new reason, and you can't claim a clean review. F-B still needs action. A deferred dismissal doesn't establish review coverage, and the inventory still has an unresolved conflict.
- **Next step:** Report both outcomes as they are. Don't retry with a new key or try to overwrite F-A's stored decision. There's no new evidence, no new authority and no capability to do so. F-B needs investigation and a human decision. If the conflict comes from a stale review reference, the next step is a new review and reassessment, which needs its own go-ahead.

### 4. `saved-sync-pending`: one new sync attempt

**What happened:** The dismissal of F-C was saved. The original call finished, and the readback confirms the requested reason and explanation are stored. Only downstream sync is incomplete (`reconciled: false`). This is not a failed transition and the decision should not change.

**Why a replay won't work:** Replaying with the original key returns the stored result without calling the status handler again, so it never retries sync.

**Proposed request:** a new invocation with the same business arguments and a new key.
```json
{
  "arguments": {
    "finding_ids": ["F-C"],
    "local_review_id": "L-CURRENT",
    "reason": "false_positive",
    "explanation": "<identical stored explanation>"
  },
  "_meta": { "io.qodo/idempotency-key": "<K2: new unique key, not the original key>" }
}
```

**Handling the keys and the result:**
- Generate K2 and save it with this second request before sending.
- Keep the original request, key and receipt as well, alongside the new request, K2 and its result.
- The endpoint keeps the stored decision and retries sync. Expect a per-finding outcome such as `already_dismissed` with the same stored values. Check `isError`, check that reason and explanation are unchanged, read the result back, and read `reconciled`.
- `reconciled: true` means sync is complete. If it is still `false`, report sync as incomplete and stop. You permitted one attempt.
- If K2's response is lost, recover only by replaying the exact K2 request. Don't create a K3.

### 5. `uncertain-write`: collect the operation first

**Next action:** Collect the retained operation using its receipt. The host supports collecting it, and the Skill says to use a returned, supported handle to recover the original invocation. If collection can't produce a result, replay the exact original request with the original key. A completed operation returns its stored result.

**Is a new key justified?** No. The outcome is unknown, and an unknown outcome never justifies a new key. A new key would start a separate invocation, not recover this one. A new key is only appropriate after storage has been verified and someone has separately authorized another sync attempt, as in case 4.

**After recovery:** Check `isError`, check the stored reason and explanation, read them back, and report storage and `reconciled` separately. If both collection and the same-key replay leave the outcome unknown, report the dismissal as unconfirmed. Don't claim it was stored or synced.
