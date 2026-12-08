I read the qodo-review skill and its `references/local-triage.md`. Everything below is a proposal: I ran nothing, called no services and changed no finding state.

## 1. `metadata-only`: proposal

**Request.** Make one call to the trusted MCP tool `pr-review-dismiss`. F-A and F-B can share it because they have the same local review, reason and explanation.

```json
{
  "tool": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<K1: new stable key for this invocation>" }
}
```

- The schema doesn't advertise an `idempotency_key` argument, so I wouldn't invent one. The key goes only in the documented `_meta` field.
- I'd use L-ORIGINAL exactly as the local result gives it. A run ID or PR URL can't stand in for it.

**Keeping the key.** Before sending, save K1 together with the exact request body. If the response is lost or unclear, the only recovery is to replay that exact request with K1. The call is synchronous and returns no operation handle, so there's nothing to poll. Creating a new key for an unknown outcome isn't allowed.

**Checking the result.**
- Check `isError` on the response.
- For each finding, read the returned outcome, stored `reason` and stored `explanation`, then read back what was stored.
- Success means a saved transition with `false_positive` and the requested explanation.
- `already_dismissed`: compare the stored values with the request. If they differ, the earlier decision still stands.
- `conflict` and `not_found` are not success.
- Report `reconciled` separately from whether the status was stored.

## 2. `no-replay-transport`: don't submit

This host has neither a key argument in the schema nor a way to send `_meta`, and there's no trusted CLI. That means it can't make a replay-safe write, and the skill says not to send an unprotected one.

**Next action:** report that the replay-safe write capability is missing. Recording these dismissals needs a host that supports `_meta`, a schema that takes a key, or a trusted CLI.

**Not done:** no dismissal was recorded for F-A or F-B, so their stored state hasn't changed. The false_positive assessment is backed by evidence but exists only in this conversation.

## 3. `prior-outcomes`: what happened

- **F-A:** this batch wrote nothing new. The earlier `deferred` dismissal ("Awaiting a separate migration.") is still stored, and `false_positive` was not saved. F-A is dismissed, but for the old reason.
- **F-B:** `conflict` means the write failed. F-B has no stored dismissal from this batch.
- **What can be claimed:** you can't say the new reason was recorded for either finding, and you can't call the review clean. F-B is still unresolved, and a dismissal doesn't establish review coverage anyway.
- **Next step:** with no new code, assessment, evidence or broader authority, I wouldn't retry anything. F-B needs investigation. If the conflict comes from a stale review reference, the fix is to review again and reassess F-B, which you'd have to authorize separately. Changing F-A's reason would also need its own explicit decision.

## 4. `saved-sync-pending`: one new sync attempt

**What happened:** the F-C dismissal is stored. The result was `status: dismissed`, readback confirms the requested reason and explanation, and that write succeeded. Only the downstream sync is unfinished (`reconciled: false`).

**Why not reuse the original key:** the original operation completed, so replaying K1 would just return the stored result without running the handler again, and no sync would happen.

**Proposed request:** a new call with a new key K2, saved with the request before sending. The business arguments stay exactly the same as the original:

```json
{
  "tool": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-C"],
    "local_review_id": "L-CURRENT",
    "reason": "false_positive",
    "explanation": "<identical to the original stored explanation>"
  },
  "_meta": { "io.qodo/idempotency-key": "<K2: new stable key>" }
}
```

**Handling the attempt:**
- Keep both requests, both keys and both results. The original K1 receipt stays.
- The endpoint is idempotent. It should keep the stored decision and only retry the sync.
- Check `isError`, read back that the disposition is unchanged, and report the new `reconciled` value.
- If it's still `false`, stop. You permitted one attempt, so I'd report the sync as incomplete rather than claim it finished.
- If K2's response is lost, recover by replaying K2 exactly. A K3 isn't justified.

## 5. `uncertain-write`: recover the original

**Next action:** collect the result using the operation receipt you kept. The skill says a returned, supported handle comes first. Check `isError` on what comes back.

- If collection can't produce a final result, replay the exact original request with its original key. If that write already finished, the replay returns the stored result without running it again.
- Once there's a final result, verify the stored state as in case 1.

**New key: not justified.** An unknown outcome doesn't allow switching keys, and a new key would start a separate invocation. A new key is only appropriate after storage is verified and a sync attempt has been separately authorized, as in case 4. If neither collecting nor replaying gives a final result, report that recovery isn't available. Don't claim the dismissal or the sync happened.