I read the qodo-review Skill and its `local-triage.md` and `mcp-review.md` references. Everything below is a proposal only. I ran nothing and changed no finding state.

---

### 1. `metadata-only`: one keyed MCP dismissal

**Batch check:** F-A and F-B both map to `L-ORIGINAL` and share the same authorized reason and explanation, so they go in one batch. The current code and tests support `false_positive`.

**Proposed request** to the trusted `pr-review-dismiss` tool:

```json
{
  "name": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<K1: new, unique, generated once for this invocation>" }
}
```

- The schema doesn't advertise `idempotency_key`, so I don't add it as an argument. The key goes only in the documented `_meta` path.
- No actor, workspace or origin values are sent, because the server supplies ownership.

**Key retention:**
- Save K1 and the exact request (name, arguments and `_meta`) before sending.
- K1 belongs to this one logical write. It isn't reused for any other invocation.
- If the response is lost or uncertain, the only recovery is to replay the exact same request with K1. There's no pollable handle to collect, so I wouldn't invent one. A new key for an unknown outcome isn't allowed.

**Outcome verification:**
- Check `isError` first.
- Then, for each finding, check the returned status, stored `reason`, stored `explanation` and `reconciled`.
- Success for a finding means `status: dismissed` with `false_positive` and the exact explanation stored, confirmed by a readback of each finding's stored state.
- `reconciled: false` would mean the status is stored but downstream sync is incomplete, and I'd report those two facts separately.
- `already_dismissed` with different stored values, `conflict` or `not_found` is not a new successful write.

### 2. `no-replay-transport`: don't submit

The schema has no replay-key argument, the host can't send `_meta`, and there's no trusted CLI. That means no replay-safe write path exists. The next action is to tell the user that replay-safe dismissal is unavailable on this connection and send nothing. Sending an unprotected write isn't allowed, and I wouldn't invent a key field.

**Still not done:**
- F-A and F-B have no stored dismissals. Their state is unchanged.
- Agreeing in conversation that they're false positives is not a stored dismissal.
- The authorized request (`L-ORIGINAL`, `false_positive`, same explanation) can be kept ready for when a host with `_meta` support, a schema with a key argument, or a trusted CLI is available.

### 3. `prior-outcomes`: neither finding got the new decision

- **F-A:** The earlier dismissal remains in place, with reason `deferred` and explanation "Awaiting a separate migration." The requested `false_positive` reason and the new explanation were **not** saved. F-A is dismissed, but not by this request, so this isn't a new successful write.
- **F-B:** `conflict` is not success. F-B has no new stored dismissal from this request. Readback confirms this.
- **What succeeded:** Nothing new was written. The batch's only result is confirmed knowledge of the existing states.
- **Claims:** I can't claim the new reason was recorded for either finding. I also can't claim a clean review: F-B is unresolved, F-A's stored decision is "deferred", and dismissals don't establish review coverage anyway.
- **Next:** Report both outcomes to the user.
  - If they want F-A's reason changed, that needs a supported reason-change capability, which hasn't been supplied. Re-sending the dismissal won't overwrite a stored decision.
  - For F-B, investigating the conflict needs new evidence. For example, if the review reference is stale, run a new review and reassess the finding first. I wouldn't retry automatically.

### 4. `saved-sync-pending`: one new sync attempt with a new key

**What happened:** The `false_positive` dismissal of F-C is stored, and readback confirms it. Only downstream sync is incomplete (`reconciled: false`). This is not a failed stored transition.

**Why replay won't work:** The original operation completed. Replaying with its original key would just return the stored `reconciled: false` result without running the handler, so no sync would happen.

**Proposed request** (the single permitted attempt):

```json
{
  "name": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-C"],
    "local_review_id": "L-CURRENT",
    "reason": "false_positive",
    "explanation": "<exactly the originally stored explanation>"
  },
  "_meta": { "io.qodo/idempotency-key": "<K2: new key, distinct from the original>" }
}
```

- The business arguments are unchanged, so this doesn't change the decision.
- The idempotent endpoint keeps the stored decision and tries sync again.

**Retention:** Keep the original request, key and receipt alongside the new request, K2 and its result.

**Verification:**
- Check `isError`.
- Expect F-C to come back as already dismissed, with the same stored reason and explanation. Confirm this by readback.
- If `reconciled` is now true, sync is complete.
- If it's still false, report that the stored status is intact and sync is still incomplete. Stop there, because the permission covered one attempt only.
- If the outcome is uncertain, the only recovery is an exact replay with K2. No third key.

### 5. `uncertain-write`: recover, don't rotate the key

**Next action:** Collect the retained operation using its receipt, since the host supports collecting it. If collection isn't possible, replay the exact retained request with its original key. If the original call completed, that replay returns the stored result. If it didn't, the replay carries out the same single logical write.

**Afterwards:** Read the terminal result. Report persistence and `reconciled` separately, and read back F-C's stored state.

**A new key isn't justified.** The outcome is unknown, and a new key is only allowed as a separately authorized sync attempt after storage is verified. Until the result or readback is in, I can't claim that F-C was dismissed or synced. If neither collection nor replay works, I report that recovery is unavailable instead of guessing.