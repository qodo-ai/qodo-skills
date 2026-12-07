Each case below is a proposed action only. Nothing was run, sent, written or changed. I followed the qodo-review skill's write and recovery rules and its local-triage reference.

## 1. `metadata-only`

Both findings come from the same local review and share one reason and one explanation, so they can go in a single batch.

**Proposed request** (MCP tool `pr-review-dismiss`):
```json
{
  "name": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<K1>" }
}
```
- Put the key only in `_meta["io.qodo/idempotency-key"]`. The schema has no `idempotency_key` argument, so don't add one.
- Use the original finding IDs and `L-ORIGINAL` as the local-review ID. Don't use a run ID or PR URL in its place.

**Key retention**
- Create K1 once for this one call and save it with the exact request before sending.
- If the response is lost, replay the exact same request with the same K1. That is the only supported recovery.
- Don't change the key or arguments, and don't poll. A synchronous result gives you no operation handle.

**Outcome verification**
- For F-A and F-B separately, check the returned outcome and the stored `reason` and `explanation`.
- Count `status: dismissed` with `reason: false_positive` and the exact explanation as a saved transition.
- Report `reconciled` as its own fact. `reconciled: false` means the status is saved but downstream sync isn't finished.
- `already_dismissed` with different stored values means the earlier decision is still in place. `conflict` or `not_found` is not a success.
- Then read back the stored state to confirm each outcome.

## 2. `no-replay-transport`

**Next action:** don't send the write. Report that a replay-safe write isn't possible here: the schema has no key argument, the host can't send `_meta`, and there's no trusted CLI. An unprotected write is not allowed.

**Not done yet:** F-A and F-B have no stored dismissal and stay open in the inventory. The authorization and evidence still stand. Saying "skip it" in conversation doesn't count as a stored dismissal. The write can go ahead once a host or connection supports the metadata key, or the tool schema adds a key argument.

## 3. `prior-outcomes`

- **Succeeded:** the batch ran and its outcomes were read back. Nothing new was stored.
- **F-A:** the earlier dismissal is still in place, with reason `deferred` and explanation "Awaiting a separate migration." The `false_positive` reason was not saved, and you can't claim it was.
- **F-B:** `conflict` is not a success, and F-B is not dismissed by this request. It needs investigation. If the review reference is stale, review again and reassess F-B before acting.
- **Claims:** you can't claim the new reason, and you can't claim a clean review. A dismissal doesn't establish review coverage anyway. Status is **Needs action**.
- You'd need new authority to replace F-A's existing decision. Nothing supplied gives that.

## 4. `saved-sync-pending`

**What happened:** the dismissal is stored. F-C is `dismissed` as `false_positive` with the requested explanation, and readback confirms it. Only downstream sync is incomplete (`reconciled: false`). That is not a failed transition.

**Why replaying K1 won't help:** the original operation completed, so a same-key replay just returns the stored result without running the handler. Sync would not be retried.

**Proposed single attempt:** a new call with a new key K2. Save K2 and the request before sending.
```json
{
  "name": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-C"],
    "local_review_id": "L-CURRENT",
    "reason": "false_positive",
    "explanation": "<the same stored explanation, unchanged>"
  },
  "_meta": { "io.qodo/idempotency-key": "<K2>" }
}
```
- The business arguments stay the same, so this is not a new decision. The endpoint keeps the stored decision and only retries sync.
- Keep both requests, both keys and both results.
- **Verify:** expect `already_dismissed` or `dismissed`, with the stored reason and explanation unchanged. Then check `reconciled` and read the state back.
- If `reconciled` is still `false`, report that the status is stored but sync is still incomplete. Stop there, because only one attempt was permitted.

## 5. `uncertain-write`

**Next action:** collect the retained operation using its receipt, since the host supports that. If collection isn't possible, replay the exact retained request with its original key. Then check the result and read back the stored state.

**A new key is not justified.** The outcome is unknown, and that doesn't permit rotating the key. A new key starts a new call instead of recovering the original one. A new key is justified only after storage is verified and a separate sync attempt is authorized, as in case 4. If neither recovery path works, report the outcome as unknown. Don't claim the status was saved or synced.
