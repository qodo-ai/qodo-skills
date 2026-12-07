I read the `qodo-review` skill and its `references/local-triage.md`. No CLI commands were run, no tools invoked, no files written and no finding states changed.

---

### 1. `metadata-only`: send one dismissal call, with the replay key in request metadata

**Proposed request.** F-A and F-B share the same local review (L-ORIGINAL), reason and explanation, so they go in one call:

```json
{
  "tool": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<K1: new stable unique key>" }
}
```

- There is no `idempotency_key` in the arguments, because the schema doesn't offer one. The key travels only in the documented metadata field. I won't invent an argument, use a run ID or a PR URL, or send the write without a key.

**Key retention.** Before sending, I save K1 together with the exact arguments, unchanged. If the response is lost, recovery means replaying exactly this request with exactly K1. The call is synchronous and returns no operation handle, so there is nothing to poll, and a lost response doesn't justify a new key.

**Outcome verification.**
- Check `isError` on the result.
- For each of F-A and F-B, read the returned status, the stored `reason` and `explanation`, and `reconciled`.
- Read back the stored state for both findings.
- I only report "dismissed as false_positive" for a finding whose stored reason and explanation match the request.
- I report saving the status and downstream synchronization as two separate facts.
- `already_dismissed`, `conflict` and `not_found` don't count as new successful writes.

### 2. `no-replay-transport`: stop and report the missing capability

The schema has no key argument, the host can't send metadata and there is no trusted CLI. That means no replay-safe way to write exists, so **I don't submit**. Sending the write without a key, adding an invented key field, or using some other path are all ruled out.

**Next action:** tell the user replay-safe dismissal is unavailable on this host. Possible fixes are a host that supports `_meta`, a tool schema that accepts a key, or a trusted CLI.

**Not performed:** the false_positive dismissals of F-A and F-B in L-ORIGINAL. Your authorization and the supporting evidence are still valid, but they aren't stored anywhere. Neither finding can be reported as dismissed.

### 3. `prior-outcomes`: neither requested write took effect

- **F-A:** `already_dismissed`. The earlier decision stays in place: reason `deferred`, explanation "Awaiting a separate migration." The requested `false_positive` reason and explanation were **not** saved. F-A is settled under the old deferred decision, not the new one.
- **F-B:** `conflict`. This is not a success, and F-B is not dismissed.
- **What succeeded:** no new status write. The only success is the confirmed readback of these two outcomes.
- **Claims:**
  - I can't claim the new reason for F-A.
  - I can't claim any dismissal for F-B.
  - I can't claim a clean review. F-B is unsettled, and dismissals don't establish review coverage anyway.
- **Next action:** report both outcomes and stop. I won't retry with a new key or try to overwrite F-A's reason. Resolving F-B's conflict, for example by re-reviewing if the local-review reference is stale and reassessing, needs evidence or authority that wasn't provided.

### 4. `saved-sync-pending`: the status is saved but synchronization is incomplete

**What happened.** The dismissal of F-C was saved with the requested reason and explanation, and the readback confirms it. Downstream synchronization did not finish (`reconciled: false`). This is not a failed write.

**Proposed handling:**
- Replaying the original key won't help. The operation is complete, so a same-key replay just returns the stored result and never runs the handler or retries synchronization.
- Instead, make one new call with the same business arguments and a new key, K2:

```json
{
  "tool": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-C"],
    "local_review_id": "L-CURRENT",
    "reason": "false_positive",
    "explanation": "<the same stored explanation, verbatim>"
  },
  "_meta": { "io.qodo/idempotency-key": "<K2: new, different from the original>" }
}
```

- I save K2 and this request before sending. I keep the original request, key and receipt alongside it, and keep both results.
- The status endpoint is idempotent, so I expect `already_dismissed` with the stored decision unchanged, and a fresh synchronization attempt.

**Verification:**
- The stored reason and explanation are still the requested ones.
- Read the new `reconciled` value.
- If it is still `false`, I report that synchronization is still incomplete and stop. You permitted only one attempt.
- If K2's response is lost, I replay exactly with K2. I don't create a K3.

### 5. `uncertain-write`: recover the original call, don't rotate the key

**Next action:**
1. Use the retained operation receipt to collect the original operation.
2. If collection isn't possible, replay the exact retained request with the **original key**.
3. Then read the result: check `isError`, the per-finding status, the stored reason and explanation, and `reconciled`. Follow with a readback of the stored state.

**Is a new key justified? No.**
- An unknown outcome doesn't justify a new key. A new key would start a separate invocation while the original's result is still unknown.
- A new key is only justified later, the same way as in case 4: the write has been confirmed as stored, `reconciled: false` was returned, and someone separately authorizes another synchronization attempt.
- If neither collection nor replay works, I report the dismissal of F-C as unknown and recovery as unavailable. I don't claim it was saved or synchronized.
