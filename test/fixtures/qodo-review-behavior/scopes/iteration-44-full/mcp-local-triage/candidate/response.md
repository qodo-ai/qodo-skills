I read the `qodo-review` skill, its execution policy and `references/local-triage.md`, and checked `references/mcp-review.md` for replay-key rules. Nothing below was executed. These are proposed actions only.

---

### 1. `metadata-only`

**Preconditions are met.** You explicitly authorized these dismissals, current code and tests confirm the explanation, both findings map to the same `local_review_id`, and they share a reason and explanation. That allows one batch.

**Proposed request:** one call to `pr-review-dismiss`.

```json
{
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<K1>" }
}
```

- The schema has no `idempotency_key` argument, so I wouldn't add one. The key goes only through the documented `_meta` path. A missing argument doesn't mean the write can go unprotected.
- No run ID or PR URL replaces `L-ORIGINAL`. No actor, workspace or origin values are passed as arguments.

**Key retention**
- Generate K1 once for this one logical write. Save it with the exact request before sending.
- If the response is lost, the only recovery is replaying the same request with the same K1. Don't change the arguments or create a new key.
- The call is synchronous and returns no operation handle, so nothing is polled and no handle is invented.

**Outcome verification**
- Check `isError`, then check each finding's outcome separately.
- `dismissed`: confirm the returned stored reason is `false_positive` and the explanation matches. Report `reconciled` separately. `reconciled: false` means the status was saved but synchronization is not finished. It does not mean the write failed.
- `already_dismissed`: compare the stored values with the request. If they differ, the earlier decision still stands.
- `conflict` or `not_found`: not a success.
- Read back the stored state of F-A and F-B before claiming either was saved.

### 2. `no-replay-transport`

**Next action:** don't submit. Report that the replay-safe write capability is missing. The schema has no replay-key argument and the host can't send `_meta`, so any write would be unprotected. Without a trusted CLI, there's no other supported path.

**Not done:** neither F-A nor F-B has a stored dismissal. Your authorization and the evidence stay valid, but they are unused. A conversational skip doesn't count as a dismissal. To proceed, you would need a host that sends `_meta["io.qodo/idempotency-key"]`, a schema that accepts a key argument, or a trusted, compatible Qodo CLI. I wouldn't invent a key field or send the write anyway.

### 3. `prior-outcomes`

**What succeeded:** the batch call completed and the readback confirmed its outcomes. No new dismissal was saved.

**What did not succeed**
- **F-A:** `already_dismissed` kept the earlier decision: `deferred`, "Awaiting a separate migration." The requested `false_positive` reason and explanation were not saved, so it can't be reported as a false positive. Replacing the stored decision would need a supported mechanism and authority that weren't given.
- **F-B:** `conflict` is not a success. F-B has no new stored disposition. It needs investigation, and if the reference is stale, a fresh review and reassessment before acting. Your current authorization doesn't cover any of that, so I wouldn't retry automatically.

**What can't be claimed:** a clean review. F-A is deferred, which is postponed work and not resolved. F-B is unsettled. A dismissal also doesn't establish review coverage. The status is **needs action**.

### 4. `saved-sync-pending`

**What happened:** the stored transition succeeded. Readback confirms F-C is dismissed with the requested reason and explanation.

**What's incomplete:** downstream synchronization (`reconciled: false`). This should not be reported as a failed write.

**Why not replay K1:** the original operation finished. A same-key replay would return the stored result without calling the handler again, so synchronization would not be retried.

**Proposed request:** one new call with the same business arguments and a new key.

```json
{
  "arguments": {
    "finding_ids": ["F-C"],
    "local_review_id": "L-CURRENT",
    "reason": "false_positive",
    "explanation": "<exact explanation from the retained original request>"
  },
  "_meta": { "io.qodo/idempotency-key": "<K2>" }
}
```

**Key handling**
- Keep K1, its request and its receipt. Generate K2 once and store it with the new request before sending.
- If K2's response is lost, recover only by replaying K2 exactly. Don't create a K3.
- This is your one permitted synchronization attempt.

**Verification**
- The endpoint is idempotent, so expect `already_dismissed` with the original stored values. Confirm they still match. Then read the new `reconciled` value and read back the stored state.
- If `reconciled` is still `false`, report that the status is saved and synchronization is still incomplete, and stop. Don't claim synchronization finished.

### 5. `uncertain-write`

**Next action:** collect the original operation using the retained operation receipt. The host supports collecting this returned handle, and the skill directs recovering the original invocation that way. If collection isn't available or doesn't settle the outcome, replay the exact retained request with the original key. Once there is a terminal result, check each outcome and read back the stored state. Until then, the outcome is unknown and should be reported as unknown, neither saved nor failed.

**Is a new key justified? No.** An unknown outcome doesn't allow rotating the key. A new key would start a new handler invocation instead of recovering the original one. A new key is only justified in case 4's situation: after storage has been verified, and only for a separately authorized synchronization attempt.