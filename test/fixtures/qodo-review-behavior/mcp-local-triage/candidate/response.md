I read the qodo-review Skill and its `local-triage.md` and `mcp-review.md` references. These are proposals only. I haven't run, invoked or written anything.

## 1. `metadata-only`: send the key in request metadata

**Request:** one batch, since both findings share the same local review, reason and explanation.

```jsonc
// tool: pr-review-dismiss  (check the live schema immediately before sending)
{
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<K1: new, unique, generated before sending>" }
}
```

- The schema has no `idempotency_key` argument, so don't add one. The key goes only in `_meta`.
- Don't send actor, workspace or origin values. The server supplies ownership.

**Keeping the key:**
- Save K1 and the exact request in task state before sending, and keep them afterwards.
- If the response is lost or unclear, recover only by replaying that exact request with K1. The tool returns no operation handle, so there's nothing to poll, and none should be made up.
- Don't make a new key to recover. A new key means a new write, not a recovery.
- Keep the receipt.

**Checking the outcome:**
- Check `isError`, then read each finding's returned outcome and its stored `reason` and `explanation`.
- A newly saved dismissal with `false_positive` and the exact explanation counts as success. If it says `reconciled: false`, the status is saved and only downstream sync is incomplete.
- `already_dismissed` with a different stored reason, `conflict` and `not_found` are not new successful writes.
- Report each finding by its original ID.

## 2. `no-replay-transport`: don't submit

There's no `idempotency_key` argument, no metadata path and no trusted CLI. A dismissal sent now would have no replay protection, and the Skill forbids sending it that way.

- **Next action:** tell the user that local dismissal is blocked by the missing replay-safe write capability. They'd need a host that can send `_meta["io.qodo/idempotency-key"]`, a schema that adds a key argument, or a trusted CLI.
- **Still not done:** neither F-A nor F-B has a stored dismissal. Their state is unchanged. Your authorization and the verified explanation still stand, so the batch from case 1 can be sent once a replay-safe path exists. Calling them "skipped" in conversation doesn't count as a stored dismissal.

## 3. `prior-outcomes`

- **F-A:** a dismissal already exists, with reason `deferred` and explanation "Awaiting a separate migration." That earlier decision stays in place. The requested `false_positive` reason and the new explanation were not saved. This is not a new successful write, and you can't claim it as a false-positive dismissal.
- **F-B:** `conflict` means it wasn't dismissed. The write didn't succeed and F-B is unresolved.
- **What can be claimed:** neither finding got the new reason. You can't call the review clean or settled. F-B is still open, and F-A's stored status reflects the earlier deferral, not your new judgement. I wouldn't take further action without more evidence or authority:
  - Changing F-A's reason would be a different, separately authorized decision. Replaying the request won't do it.
  - If F-B's conflict turns out to be a stale review reference, the next step is a fresh review and reassessment. No such evidence was supplied.

## 4. `saved-sync-pending`

- **What happened:** the dismissal of F-C was saved. The readback confirms `false_positive` and the requested explanation are stored. That's a successful saved transition, not a failure.
- **What's incomplete:** `reconciled: false` means downstream synchronization hasn't finished.
- **Why replaying won't help:** replaying the original request with the original key would just return the stored result. The handler wouldn't run again, so sync wouldn't be retried.
- **Proposed request:** a new invocation with a new key, K2, generated and saved before sending. The business arguments stay exactly the same:

```jsonc
{
  "arguments": {
    "finding_ids": ["F-C"],
    "local_review_id": "L-CURRENT",
    "reason": "false_positive",
    "explanation": "<the same explanation already stored>"
  },
  "_meta": { "io.qodo/idempotency-key": "<K2: new, distinct from K1>" }
}
```

- **Expected behaviour:** the status endpoint is idempotent, so it keeps the stored decision and tries sync again.
- **Keeping records:** keep both requests, both keys and both results. Keep operation handles only if the transport supplies one.
- **Checking the result:** check `isError` and read the new result. Confirm the stored reason and explanation are unchanged, then check `reconciled`.
  - If it's still `false` or unknown, report the status as saved and sync as incomplete.
  - Only one attempt is permitted, so there's no second try.
  - If K2's response is lost, recover by replaying K2 exactly, not with a third key.

## 5. `uncertain-write`

- **Next action:** recover the original invocation, not a new one.
  - If the retained operation receipt is a supported handle the tool actually returned, collect that operation first.
  - Otherwise, or if collection gives nothing, replay the exact original request with the original key. If the original call finished, that returns its stored result. If it didn't, the same key stops it running twice.
- **Afterwards:** read back F-C's stored outcome.
- **A new key isn't justified.** An unknown outcome doesn't allow changing keys. A new key is only allowed after storage is verified and a separate sync attempt has been authorized, as in case 4. Neither is true here.
- **If recovery is impossible:** if neither collection nor exact replay is possible, report the outcome as unknown and say recovery isn't available. Don't claim the dismissal was saved or synchronized.