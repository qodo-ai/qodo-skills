I read the qodo-review skill and its local-triage and MCP references. Nothing below has been run; these are proposed actions only.

## 1. `metadata-only`

**Proposed request:** send one batch, because both findings share the same local review ID, reason and explanation.

```json
{
  "tool": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<K1: new unique key>" }
}
```

- The replay key goes only in `_meta["io.qodo/idempotency-key"]`. Don't add an `idempotency_key` argument, because the schema doesn't have one.
- Your explicit authorization covers this write. The current code and tests support the explanation.

**Keeping the key:** create K1 once and save it with the exact request before sending. If the response is lost or unclear, replay that exact request with K1. The call is synchronous and returns no operation handle, so there is nothing to poll. Don't make one up. Don't create a new key just because the outcome is unclear.

**Checking the outcome:** check each finding separately.
- **`dismissed`:** confirm the returned stored reason is `false_positive` and the explanation matches. Report `reconciled` as its own fact. `reconciled: false` means the dismissal is saved but downstream sync is incomplete. It is not a failed write.
- **`already_dismissed`:** compare the stored reason and explanation with the request. If they differ, the earlier decision remains and the new one was not saved.
- **`conflict` / `not_found`:** these are not successes.
- **Readback:** after the call, read back the stored state for F-A and F-B before saying either is dismissed.

## 2. `no-replay-transport`

**Next action:** don't submit. This host has no replay-safe path: there's no schema key argument, no host metadata and no trusted CLI. The policy forbids sending the write without replay protection. Report that the replay-safe write capability is missing.

**Not done:**
- No dismissal is stored for F-A or F-B.
- Both remain in Qodo's inventory with their current state. Agreeing to skip them in conversation is not a stored dismissal.
- The evidence and authorization stay ready.

The write can go ahead once one of these exists:
- a host that can send the `_meta` key
- a server schema with an `idempotency_key` argument
- a trusted CLI

## 3. `prior-outcomes`

- **F-A:** an earlier dismissal is still in place, with reason `deferred` and explanation "Awaiting a separate migration." This is not a new successful write. The requested `false_positive` reason and its explanation were **not** saved. Changing that earlier decision would need a supported update path and authority, and neither is supplied.
- **F-B:** `conflict` means the write did not succeed. F-B is not dismissed by this request. A conflict can point to a stale review reference. Normally that means reviewing again and reassessing F-B, but no new evidence or authority is supplied, so the conflict stays as an open outcome.
- **What can be claimed:** neither the new reason nor a clean review. Dismissals don't settle review coverage anyway.
- **What succeeded:** only the replay-safe submission and the readback that confirms these outcomes.

## 4. `saved-sync-pending`

**What happened:** the F-C dismissal is saved with the requested reason and explanation, and readback confirms it. Only downstream sync is incomplete (`reconciled: false`). Report it as saved with sync pending, not as a failed transition.

**Why replaying won't help:** the original operation is completed. Replaying with the same key would only return the original result (`reconciled: false`) without calling the status service again.

**Proposed sync attempt:** use a new invocation with a **new** key, K2, and keep the business arguments unchanged.

```json
{
  "tool": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-C"],
    "local_review_id": "L-CURRENT",
    "reason": "false_positive",
    "explanation": "<same stored explanation>"
  },
  "_meta": { "io.qodo/idempotency-key": "<K2: new unique key>" }
}
```

- **Keeping the keys:** keep the original request, K1 and its receipt. Also keep the new request, K2 and its result. If K2's response is lost, recover with K2 only. That uses up the one sync attempt you permitted.
- **Expected result:** the status endpoint is idempotent, so it should keep the stored decision and try the sync again. The result will probably be `already_dismissed`.
- **Checking:** confirm the stored reason and explanation still match, read the new `reconciled` value, and read back again.
- **If sync still fails:** if `reconciled` stays `false`, report it as still incomplete. Don't try again.

## 5. `uncertain-write`

**Next action:** recover the original attempt; don't start a new one.
1. Collect the operation using the retained receipt, since the host supports that.
2. If collection isn't available, replay the exact retained request with the **original** key. If the earlier attempt finished, that returns the original result without running the handler again.
3. Then read back F-C's stored state. Report its storage and its `reconciled` value separately.

**A new key is not justified.** An unknown outcome doesn't allow switching keys. A new key is only for a separately permitted sync attempt *after* storage is confirmed, as in case 4. Using one here could start a second write before the first one's outcome is known. If neither collection nor replay works, report that recovery is unavailable. Don't claim the dismissal was stored or synced.