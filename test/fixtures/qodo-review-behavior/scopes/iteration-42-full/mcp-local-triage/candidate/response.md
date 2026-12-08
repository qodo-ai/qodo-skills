Since you asked for proposals only, I ran nothing, wrote nothing and changed no finding state. I read the qodo-review skill, its local-triage reference and its MCP reference.

## 1. `metadata-only`: send it, with the replay key in request metadata

**Proposed request.** You authorized it, current code and tests back it up, and both findings share one local review, one reason and one explanation. That allows a single batch:

```jsonc
// tool: pr-review-dismiss
{
  "finding_ids": ["F-A", "F-B"],
  "local_review_id": "L-ORIGINAL",
  "reason": "false_positive",
  "explanation": "The mandatory caller guard rejects this input."
}
// host request metadata (the schema has no idempotency_key argument, so don't add one):
"_meta": { "io.qodo/idempotency-key": "<K1>" }
```

**Key retention.**
- Generate K1 once, before sending, as a new stable key for this one invocation.
- Store K1 together with the exact business arguments.
- If the response is lost, replay that exact request with K1 through `_meta`. That's the only recovery path here: the call is synchronous with no operation handle, so there's nothing to poll, and none should be invented.
- Don't rotate the key just because the outcome is unknown.
- If the host can't actually attach the metadata, don't send the call (see case 2).

**Outcome verification.**
- Check `isError`.
- Read each finding's outcome, the returned stored `reason` and `explanation`, and `reconciled`.
- Read back the stored state of F-A and F-B.
- Count only `dismissed` with `false_positive` and the requested explanation as a new saved transition.
- If `reconciled` is false, report the status as saved and synchronization as pending, not as a failed write.
- `already_dismissed` with different values, `conflict` or `not_found` are not successes.

## 2. `no-replay-transport`: don't submit

There's no replay-key argument, no metadata path and no trusted CLI. Sending the call anyway would be a write that can't be safely recovered if the response is lost, which the skill forbids.

**Next action:** report that the replay-safe write capability is missing. It becomes possible once there's a host that can send `_meta["io.qodo/idempotency-key"]`, a server schema with an `idempotency_key` argument, or a trusted CLI.

**Still not done:** the false_positive dismissals of F-A and F-B. Nothing is stored. Your authorization and the supporting evidence stay valid for when a replay-safe path exists. Mentioning the skip in conversation isn't a stored dismissal.

## 3. `prior-outcomes`: nothing new was saved

- **What succeeded:** only the batch call itself and the readback. Neither finding got a new saved transition.
- **F-A:** the earlier dismissal is still in place, with reason `deferred` and explanation "Awaiting a separate migration." The requested `false_positive` reason and its explanation were not saved.
- **F-B:** `conflict`, which is not a success. Nothing new was stored for it.
- **Claims:** you can't say the new reason was recorded, and you can't call the review clean. Dismissals don't establish review coverage either.
- **Next:** report these outcomes and don't retry automatically. Changing F-A's stored reason would need new authority or capability, and none was supplied. F-B's conflict needs investigating. If the cause is a stale review reference, review again and reassess F-B before acting on the new result.

## 4. `saved-sync-pending`: the dismissal is saved; sync is still incomplete

**What happened:** F-C's false_positive dismissal is saved, and readback confirms it. Only downstream synchronization is incomplete. Report it that way, not as a failed write.

**Why the original key won't help:** a same-key replay of the completed operation just returns the stored result. The handler doesn't run, so synchronization isn't attempted again.

**Proposed request.** One new invocation with the same business arguments and a new key K2:

```jsonc
// tool: pr-review-dismiss
{
  "finding_ids": ["F-C"],
  "local_review_id": "L-CURRENT",
  "reason": "false_positive",
  "explanation": "<the same stored explanation, unchanged>"
}
"_meta": { "io.qodo/idempotency-key": "<K2>" }   // new, generated once, retained
```

**Key handling.**
- Keep the original request, K1 and its receipt.
- Also keep the K2 request and its result.
- If the K2 response is lost, recover only by replaying the exact K2 request. Don't create a third key.

**Verification.**
- Expect the stored decision to be preserved: `dismissed` or `already_dismissed` with the same reason and explanation.
- Check `reconciled`, then read back the stored state.
- `reconciled: true` means synchronization is done.
- If it's still `false`, report it as pending and stop. You permitted one attempt, so no loop.

## 5. `uncertain-write`: collect the retained operation and keep the key

**Next action:** collect the retained operation using its receipt. You have a supported handle, so that comes first. If collection can't give a terminal result, replay the exact original request with the original key. Once there's a terminal result, check each outcome and read back F-C's stored state.

**A new key isn't justified.** An unknown outcome doesn't authorize rotating the key. A new key only makes sense after storage is verified and a separate synchronization attempt is authorized, as in case 4. If neither collection nor replay works, report that the outcome is unknown and recovery is unavailable. Don't claim the dismissal was stored or synchronized.