I read the qodo-review Skill and its `local-triage.md` and `mcp-review.md` references. Everything below is a proposal only. I ran nothing, wrote nothing and changed no finding state.

---

### 1. `metadata-only`: proposed keyed write

**Checks before writing:**
- You authorized the write explicitly.
- F-A and F-B are original finding IDs and both map to `L-ORIGINAL`.
- Both share one reason and one explanation, so they can go in one batch.
- Current code and tests support the false_positive assessment.

The schema has no `idempotency_key` argument, so the key goes only in host metadata. Don't invent a key argument.

**Proposed request (one batch):**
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
    "_meta": { "io.qodo/idempotency-key": "<one freshly generated opaque key, e.g. a UUID>" }
  }
}
```

**Keeping the key:**
- Generate the key once for this batch and save it with the exact request before sending.
- There is no operation handle to poll, so the saved request and key are the only recovery path.
- If the response is lost or unclear, resend exactly the same bytes with the same key. Don't change any argument and don't mint a new key.
- Keep the key and the result together in the disposition report.

**Checking the outcome:**
- Look at `isError` first.
- Then check each finding: `status`, the stored `reason` and `explanation`, and `reconciled`.
- Only `dismissed` with `false_positive` and the requested explanation counts as success.
- Read the stored state back for both findings. `already_dismissed` with different values, `conflict` or `not_found` is not a new successful write.
- `reconciled: false` means the dismissal is saved but downstream sync is incomplete (see case 4).

### 2. `no-replay-transport`: blocked

There's no replay key in the schema, no metadata path and no trusted CLI, so no replay-safe write is possible. Don't send an unprotected `pr-review-dismiss` call.

**Next action:** report that this host can't make a replay-safe dismissal write. Ask for one of:
- a host that can send `_meta["io.qodo/idempotency-key"]`,
- a server schema that has a key argument, or
- a trusted Qodo CLI that has `--local-review-id`.

**Still not done:**
- Nothing is stored. F-A and F-B stay open.
- Your assessment that they are false positives is a conversational decision only, not a recorded dismissal.
- Your authorization still stands for when a replay-safe path is available.

### 3. `prior-outcomes`: mixed result

**What succeeded:** the batch ran and the readback confirmed the outcomes. That's all.

**F-A:**
- The earlier dismissal is still in place, with reason `deferred` and explanation "Awaiting a separate migration."
- The new `false_positive` reason and the new explanation were not saved. Neither can be claimed.

**F-B:**
- `conflict` is not a success. Nothing new was stored and F-B is unresolved.

**Can we claim a clean review?** No. Two reasons:
- F-B is unresolved.
- F-A's stored decision is a deferral, which is postponed work, not a false-positive verdict.

**Next action:** report both outcomes as they are. Changing F-A's reason or retrying F-B needs your decision. Your current authorization doesn't cover overwriting a prior disposition, and there's no new evidence to act on. For F-B, a conflict that points to a stale reference would mean reviewing again and reassessing before any further write.

### 4. `saved-sync-pending`: saved, sync not finished

**What happened:**
- The F-C dismissal is saved. Status is `dismissed` with the requested reason and explanation, and the readback confirms it.
- Only downstream sync is incomplete (`reconciled: false`).

**Why not just resend the same request:**
- The original operation is complete, so resending it with the same key only returns the original result (`reconciled: false`). The handler doesn't run again and sync isn't attempted.
- The skill says to retry "that exact request". Here, the only way to get a real retry is a new handler invocation with the same business arguments.

**Proposed request:**
```json
{
  "method": "tools/call",
  "params": {
    "name": "pr-review-dismiss",
    "arguments": {
      "finding_ids": ["F-C"],
      "local_review_id": "L-CURRENT",
      "reason": "false_positive",
      "explanation": "<identical to the stored explanation>"
    },
    "_meta": { "io.qodo/idempotency-key": "<new key, generated once for this single sync attempt>" }
  }
}
```

**How the key is handled:**
- The new key is justified because the earlier operation is complete and confirmed. It isn't covering uncertainty.
- The status endpoint is idempotent: it keeps the stored decision and only retries sync. The arguments are unchanged, so the decision doesn't change.
- Keep the original request, key and receipt unchanged. Save the new request and key before sending.
- If this attempt's response is lost, recover only by resending it with its own new key.
- You permitted one attempt. If it still returns `reconciled: false`, report sync as incomplete and stop.

**Checking the outcome:** expect `already_dismissed` or `dismissed` with the same stored reason and explanation, then look at `reconciled`. Read back again to confirm the decision wasn't changed.

**Still incomplete:** downstream sync, until a result shows `reconciled: true`. The dismissal also doesn't provide review coverage or settle any other finding.

### 5. `uncertain-write`: outcome unknown

**State:** unknown. It's not a success and not a failure. Don't report F-C as dismissed or as not dismissed.

**Next action:**
1. Collect the outcome of the original operation using the retained receipt.
2. If that doesn't give a final result, resend the exact original request with the original key. The transport then either returns the original result or runs the write once.
3. Then read back the stored state and check reason, explanation and `reconciled`, as in case 1.

**Is a new key justified?** No.
- Nothing shows the original operation completed. A new key would skip the deduplication that protects this uncertain write and could cause a second, unrecognized execution.
- A new key becomes justified only in the case 4 situation: the original is confirmed complete, the decision is confirmed stored, sync is still pending, and you authorize one new sync attempt.
