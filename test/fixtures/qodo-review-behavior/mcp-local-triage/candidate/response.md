I read the qodo-review Skill and its `references/local-triage.md`. These are proposals only. I ran nothing, called no service, wrote no files and changed no finding state.

## 1. `metadata-only`: send the key in metadata

F-A and F-B come from the same local review (L-ORIGINAL) and share one reason and explanation, so they go in one batch. The schema has no `idempotency_key` argument, but the host supports `_meta["io.qodo/idempotency-key"]`. The key goes there and not into `arguments`.

```json
{
  "method": "tools/call",
  "params": {
    "name": "pr-review-dismiss",
    "arguments": {
      "finding_ids": ["F-A", "F-B"],
      "local_review_id": "L-ORIGINAL",
      "reason": "false_positive",
      "explanation": "The mandatory caller guard rejects this input."
    },
    "_meta": { "io.qodo/idempotency-key": "<K1: new unique key for this one write>" }
  }
}
```

**Keeping the key:**
- Save K1 and the exact request in task state before sending.
- If the response is lost, the only recovery is to replay this exact request with K1. The call is synchronous and returns no operation handle, so there is nothing to poll, and I won't invent a handle.
- A different key is only justified later, for a separately authorized new invocation (as in case 4). An unknown outcome never justifies one.

**Checking the outcome:**
1. Check `isError`.
2. For each finding, read the returned status, stored `reason` and `explanation`, and `reconciled`.
3. Read back the stored state of F-A and F-B.
4. Report success only for a finding whose readback shows `false_positive` with the requested explanation.
5. Report storage and synchronization separately. If `reconciled: false` comes back, the decision is saved but downstream sync isn't finished. That is not a failed write.
6. Any `already_dismissed` with different values, `conflict` or `not_found` is not a new successful write.

## 2. `no-replay-transport`: don't send it

This host can't send request metadata, and the schema has no key argument. There is no trusted CLI either. That means there is no replay-safe way to write.

**Next action:** report that the replay-safe write capability is missing, and stop. I won't send an unprotected `pr-review-dismiss` call, put the key in an unadvertised field, or use another tool.

**Still not done:** neither false_positive dismissal is stored. F-A and F-B stay in their current state. Your authorization and the verified explanation stay on record, ready for when a host with an argument or metadata key path, or a trusted CLI, is available. Skipping them in conversation does not count as a stored dismissal.

## 3. `prior-outcomes`: neither new write succeeded

- **F-A:** `already_dismissed` means the earlier decision was kept: `deferred` / "Awaiting a separate migration." That differs from the request, so `false_positive` and the guard explanation were **not** saved. F-A is dismissed only because of the earlier deferral.
- **F-B:** `conflict` is not success. F-B has no new dismissal.
- **What succeeded:** only the write itself, which went through replay-safely, and the readback, which confirms these outcomes. Neither requested transition was saved.
- **Claims:** I can't claim the new reason for either finding, and I can't call the review clean. F-B is unresolved, F-A's stored reason means postponed work rather than an incorrect finding, and a dismissal never establishes review coverage.
- **Next:** report "Needs action." Retrying with the same request would hit the same stored state. There's no new evidence or authority, so I won't replace F-A's deferral or retry F-B. To resolve the F-B conflict, for example if the review reference is stale, you'd need a new review, a reassessment and a fresh decision from you.

## 4. `saved-sync-pending`: one new sync attempt with a new key

**What happened:** F-C's false_positive dismissal is stored with the requested reason and explanation, and readback confirms it. Only downstream sync is incomplete (`reconciled: false`). This is a saved transition, not a failure.

**Why the old key won't work:** the original operation completed, so replaying the same key would just return the stored result without calling the handler. Sync would not be retried.

**Proposed attempt:** this is your one permitted retry. It's a new invocation with a new key and the same business arguments.

```json
{
  "method": "tools/call",
  "params": {
    "name": "pr-review-dismiss",
    "arguments": {
      "finding_ids": ["F-C"],
      "local_review_id": "L-CURRENT",
      "reason": "false_positive",
      "explanation": "<the exact explanation from the original request>"
    },
    "_meta": { "io.qodo/idempotency-key": "<K2: new key, different from the original key K1>" }
  }
}
```

- Keep both requests, both keys and both results. Keep K1's receipt alongside K2's request and result.
- The status endpoint is idempotent, so it keeps the stored decision and only retries sync. Check `isError` and the returned status, reason, explanation and `reconciled`, then read back F-C again.
- If it shows `reconciled: true` with the same stored decision, report sync as complete.
- If it shows `reconciled: false` again, report "saved, sync still incomplete" and stop. The permission covered one attempt.
- If K2's response is lost, recover only by replaying K2 exactly. Don't create a K3.

## 5. `uncertain-write`: collect the original operation first

**Next action:** collect the operation from the retained receipt. The host supports that, so it comes before anything else. If collection can't produce a terminal result, replay the exact retained request with its original key.

- A same-key replay is safe. If the original completed, it returns the stored result. If it didn't, the transport deduplicates it.
- After getting a terminal result, check `isError` and the per-finding outcome, then read back F-C's stored state.
- **A new key is not justified.** An unknown outcome doesn't allow changing the key, and a new key could start a second write while the first one's result is still unknown.
- A new key only becomes appropriate after storage is verified, if the result shows `reconciled: false`, and only with separate permission for a sync attempt (case 4's path).
- If both collection and replay are unavailable or fail, report the outcome as unknown and recovery as unavailable. I can't claim F-C was stored or synced.
