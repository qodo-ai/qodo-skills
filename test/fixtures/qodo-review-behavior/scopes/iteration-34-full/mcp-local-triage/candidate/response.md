I read the qodo-review Skill, its `local-triage.md` reference, and the parts of `mcp-review.md` about replay. Nothing below has been run, sent, written or changed.

---

### 1. `metadata-only`: proposed request

The schema has no `idempotency_key` argument, so the replay key goes only in the host's request metadata. I would not add an `idempotency_key` field. Both findings share one review ID, one reason and one explanation, so they can go in one batch.

```jsonc
// tool: pr-review-dismiss
{
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<K1: newly generated, stable for this invocation>" }
}
```

- **Key retention:** Generate K1 once. Before sending, save K1 and the exact request (all four business arguments, unchanged). Save the returned result next to them. No operation handle will come back, because the call returns a synchronous result, so I would not try to poll.
- **If the response is lost:** Send the exact same request again with the same K1. If the first call completed, this returns the original result without running the handler again. Do not make up a polling handle, and do not switch to a new key.
- **Checking the outcome:** For each finding, check the returned status and the stored `reason` and `explanation`, then read back each stored outcome.
  - `dismissed` with `false_positive` and the requested explanation: success.
  - `dismissed` with `reconciled: false`: the status is saved, but downstream sync isn't finished. Report both facts.
  - `already_dismissed`: compare the stored values with the request.
  - `conflict` or `not_found`: not a success.

  A dismissal doesn't count as review coverage, and it doesn't resolve any other finding.

### 2. `no-replay-transport`

The host can't send the metadata key and the schema has no key argument, so there's no way to make this write replay-safe. **Next action:** don't submit. I would report that replay-safe dismissal isn't available here and stop. Sending the write without protection is not allowed, and I wouldn't invent a key field either.

**Not done:** No dismissal is recorded for F-A or F-B. The assessment that both are false positives, backed by the caller guard and tests, stays as a report in this conversation only. Skipping them in conversation is not a stored dismissal. To record it later, you'd need a host that sends `_meta["io.qodo/idempotency-key"]`, a schema with a key argument, or a trusted CLI.

### 3. `prior-outcomes`

- **What succeeded:** The replay-safe batch ran and the readback was verified. Nothing new was saved.
- **F-A:** An earlier dismissal is still in place: `deferred`, "Awaiting a separate migration." The requested `false_positive` reason and its explanation were **not** saved. `already_dismissed` is not a new successful write.
- **F-B:** `conflict` means it was not dismissed and nothing was stored for it.
- **What can be claimed:** Neither the new reason nor a clean review. F-B is unsettled. F-A carries a different reason that you didn't request in this batch. Dismissals don't show review coverage in any case.

You've given no new code, assessment or authority. So I would report these outcomes and stop: no retry, no attempt to overwrite F-A's reason, and no fresh review run to clear the conflict. If F-B's conflict turns out to come from an outdated review reference, the next step would be a new review and a fresh assessment of F-B, which you'd need to authorize.

### 4. `saved-sync-pending`

- **What happened:** The status change was saved. F-C is stored as `dismissed` with the requested `false_positive` reason and explanation, and the readback confirms it. Only downstream sync is unfinished (`reconciled: false`). This is not a failed write.
- **Why re-sending the old key won't help:** The original operation is complete, so the transport would just return the stored result without calling the handler. Sync would not be retried.
- **Proposed attempt (one only, as you permitted):** A new invocation with the same business arguments and a new key K2, sent through the metadata path from case 1:

```jsonc
// tool: pr-review-dismiss
{
  "arguments": {
    "finding_ids": ["F-C"],
    "local_review_id": "L-CURRENT",
    "reason": "false_positive",
    "explanation": "<identical to the stored explanation>"
  },
  "_meta": { "io.qodo/idempotency-key": "<K2: new, generated once, retained before sending>" }
}
```

- **Records to keep:** Keep both requests, K1 and K2, and both results. Keep an operation handle only if one is returned.
- **Expected result:** Because the endpoint is idempotent, it should keep the stored decision and retry sync.
- **Checking the result:**
  - Confirm the result keeps `false_positive` and the same explanation, read the stored outcome back, and check `reconciled`.
  - If it's still `false`, report that the status is stored and sync is still incomplete, then stop. There's no further attempt.
  - If K2's response is lost, recover by sending the exact K2 request again with the same K2. Never use a third key.

### 5. `uncertain-write`

- **Next action:** Collect the retained operation using its receipt, since the host supports that. If collection isn't available or settles nothing, send the exact original request again with the **same** key. A completed operation returns its original result, and an incomplete one goes through the protected path. Then read back the stored state and check reason, explanation and `reconciled` as in case 1.
- **Is a new key justified?** No. An unknown outcome doesn't allow switching keys. A new key is only for a separately approved sync attempt *after* storage has been verified, and here it hasn't been. If neither collection nor replay produces a result, I would report the outcome as unknown and recovery as unavailable. I would not claim the dismissal was stored or synced.