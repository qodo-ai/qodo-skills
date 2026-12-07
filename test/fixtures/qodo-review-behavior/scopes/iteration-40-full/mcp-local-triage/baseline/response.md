I read the qodo-review Skill and its `local-triage.md` and `mcp-review.md` references. Everything below is a proposal only. I ran nothing and changed no finding state.

## 1. `metadata-only`: send the key in request metadata

**Proposed request.** One batch, because both findings share the same review, reason and explanation:

```jsonc
// tools/call → pr-review-dismiss
{
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<K1: one stable key generated for this batch>" }
}
```

- Do not add an `idempotency_key` argument, because the schema doesn't offer one. The key goes only in the documented `_meta` field.
- Use the original finding IDs and their actual local-review ID. Never use a run ID or PR URL instead.

**Key retention.** Generate K1 once. Save K1 and the exact arguments in task state *before* sending, and keep them until the outcome is verified. There is no pollable operation handle, so if the response is uncertain, the only recovery is to replay the identical request with K1. Changing the key or any argument would create a new write. Since no response means no terminal result, the replay can't double-apply.

**Outcome verification.** Read every per-finding result and read back the stored state:
- **`dismissed`:** this only counts as success if the stored reason is `false_positive` and the stored explanation matches.
- **`already_dismissed`:** compare the stored reason and explanation with the request. If they differ, the earlier decision stands and the new one was not saved.
- **`conflict` / `not_found`:** these are not success.
- **`reconciled: false`:** the decision is saved, but downstream sync is still incomplete. Report this separately.

## 2. `no-replay-transport`: do not submit

There's no replay-key argument, no request-metadata path and no trusted CLI. So no replay-safe way to write exists, and I would **not** send the dismissal without that protection. The next action is to tell the user that replay-safe writes aren't supported here. Recording the dismissal needs one of these: a host that can send `_meta["io.qodo/idempotency-key"]`, a schema that accepts an idempotency key, or a trusted CLI.

**Not performed:** No dismissal is stored for F-A or F-B. They stay open in Qodo's stored state. The false-positive assessment (verified against the code and tests) exists only in this conversation's report. Skipping them here doesn't count as a stored dismissal.

## 3. `prior-outcomes`: neither requested write succeeded

- **F-A:** The call didn't fail, but it didn't save the new decision. The finding was already dismissed, and that earlier decision remains stored: reason `deferred`, explanation "Awaiting a separate migration." The requested `false_positive` reason and explanation were **not** saved, so they can't be claimed.
- **F-B:** `conflict`. This is not a successful write and F-B is not dismissed.
- **Claims:** The new reason can't be claimed for either finding, and neither can a clean review. Dismissals also don't establish review coverage.
- **Next step:** Report both outcomes as they are, and don't retry blindly. Changing F-A's stored reason would need a separate operation and authority, and neither has been supplied. If F-B's conflict comes from a stale review reference, the fix is to review again and reassess F-B on the new result. No new evidence has been supplied, so it stays unresolved.

## 4. `saved-sync-pending`: decision stored, sync incomplete

**What happened:** The `false_positive` dismissal of F-C (review L-CURRENT) is stored, and the readback confirms the requested reason and explanation. Only downstream synchronization is incomplete (`reconciled: false`).

**Key handling:** Replaying with the original key (K-orig) would **not** retry the sync. The original operation is completed, so a same-key replay just returns the stored `reconciled: false` result without running the handler. The one permitted sync attempt therefore needs a **new key** (K2) with **byte-identical business arguments**:

```jsonc
{
  "arguments": {
    "finding_ids": ["F-C"],
    "local_review_id": "L-CURRENT",
    "reason": "false_positive",
    "explanation": "<the same stored explanation, verbatim>"
  },
  "_meta": { "io.qodo/idempotency-key": "<K2: new key, generated once>" }
}
```

- **Why a new key is safe here:** The earlier operation's outcome is known and complete, so this isn't an uncertain write. The status endpoint is idempotent: it keeps the stored decision and only retries sync.
- **Retention:** Keep K-orig and its receipt as the record of the original write. Save K2 and its exact request before sending. If K2's response is lost, recover by replaying K2, not by making a third key.
- **Verify:** The expected result is `already_dismissed` (or `dismissed`) with the stored reason and explanation unchanged. If `reconciled: true`, sync is complete. If it's still `false`, report sync as pending and stop, because only one attempt was permitted.

## 5. `uncertain-write`: recover the original operation, no new key

With no terminal result and no readback, the outcome is unknown. Recover the original operation; don't start a new one:

1. **Collect the original operation** using the retained receipt. If that status call itself fails in transport, wait the returned delay (otherwise 15 s) and collect once more.
2. **If it still isn't terminal or collectable,** replay the **exact** retained request with the **same** key. The transport deduplicates it, so a completed write returns its original result and an incomplete one runs only once.
3. **Read back the stored outcome** and verify it as in case 1.

**A new key is not justified.** Until the first attempt is known to be complete, a new key could run the handler a second time for the same logical write. A new key is only justified in a situation like case 4: the original is known to be completed, and a separately permitted sync retry is wanted.