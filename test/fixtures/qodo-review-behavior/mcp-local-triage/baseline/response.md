I read the qodo-review Skill and its local-triage and MCP references. These are proposals only: I ran nothing, wrote nothing and changed no finding state.

## 1. `metadata-only`: proposed write

You authorized the write, current code and tests support the explanation, both findings map to the same local review, and they share one reason and explanation. So F-A and F-B can go in one batch.

**Proposed request** to the trusted MCP tool `pr-review-dismiss`:
```json
{
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<K1: one stable key generated once for this batch>" }
}
```
- The key goes only in `_meta`, because the schema has no `idempotency_key` argument. I would not invent one.
- The request uses the original finding IDs and the real `local_review_id`. It never uses a run ID or a PR URL.
- No actor, workspace or origin values are passed. The server supplies those.

**Keeping the key:** generate K1 before sending. Keep K1 and the exact arguments until a terminal result has been read and verified. If the response is lost, the only recovery is to replay those same arguments with K1. Don't generate a new key and don't change any argument, because that could start a second, separate write.

**Checking the outcome:** check `isError`, then look at each finding's result. Only `status: dismissed` with the requested reason and explanation stored counts as a new saved write. Then read back each finding's stored state.
- `reconciled: false`: the decision is saved, but downstream sync is not finished.
- `already_dismissed`: compare the stored reason and explanation with the request. If they differ, the earlier decision still stands.
- `conflict` or `not_found`: not a success.

## 2. `no-replay-transport`

**Next action:** don't submit. There's no replay-key argument and no metadata path, so the only possible call has no replay protection. The Skill forbids that. Report that this host can't make a replay-safe write.

**Still not done:** both F-A and F-B dismissals. Nothing is stored. The false-positive assessment is only a conversation-level decision, not a stored dismissal. It can be recorded later from a host that supports `_meta["io.qodo/idempotency-key"]`, a schema that adds a key argument, or a trusted CLI.

## 3. `prior-outcomes`

**What succeeded:** nothing was newly written. The batch call finished and a readback confirmed what it returned, but neither result is a new successful write.
- **F-A:** an earlier dismissal is still in place, with reason `deferred` and explanation "Awaiting a separate migration." The requested `false_positive` reason and its explanation were **not** saved. F-A is dismissed, but as deferred work, not as a false positive.
- **F-B:** `conflict`. Nothing was dismissed. F-B is still unsettled.

**What can't be claimed:**
- That the new reason was recorded.
- That both findings were dismissed.
- A clean review. F-B is unresolved. F-A is only deferred, so the migration it waits on is still pending. And a dismissal doesn't establish review coverage anyway.

**Next step:** report the result as "Needs action". Changing F-A's reason, or resolving F-B's conflict (for example by reviewing again and reassessing if its review reference is stale), needs new evidence or authority. Neither has been supplied.

## 4. `saved-sync-pending`

**What happened:** the dismissal succeeded and is stored. The readback confirms F-C is dismissed as `false_positive` with the requested explanation. Only downstream sync is unfinished (`reconciled: false`).

**Still incomplete:** downstream sync for F-C.

**Proposed retry:** one new call with exactly the same business arguments and a **new** key, K2:
```json
{
  "arguments": {
    "finding_ids": ["F-C"],
    "local_review_id": "L-CURRENT",
    "reason": "false_positive",
    "explanation": "<the same explanation as the original request>"
  },
  "_meta": { "io.qodo/idempotency-key": "<K2: new key>" }
}
```
- **Why a new key is justified:** the original operation is finished. Replaying K1 would just return the stored `reconciled: false` result without running the handler, so sync would never be tried again. A new key starts a new handler run. The status endpoint is idempotent and keeps the stored decision, so this retries sync without changing the decision.
- **Keys and receipts:** keep the original request, K1 and its receipt unchanged. Store K2 with the new request. If K2's response is lost, recover only by replaying K2, never with a third key.
- **Checking the result:** expect `dismissed` or `already_dismissed` with the same stored reason and explanation. Read back again. If `reconciled` is still `false`, stop and report sync as incomplete, because only one attempt was permitted.

## 5. `uncertain-write`

**Next action:** collect the original operation using the receipt you kept. If collection isn't possible or fails, replay the exact request with the original key. Under that same key the transport either returns the original result or runs the request once. Then read back F-C's stored state and check it as in case 1.

**A new key is not justified.** It's unknown whether the first write ran, and a new key would start a separate handler run instead of recovering the first one. A new key only makes sense once you have a terminal result showing the write completed with `reconciled: false`, which is case 4. Until a result or readback is obtained, report F-C's dismissal as unconfirmed, not saved.
