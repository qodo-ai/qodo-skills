I read the qodo-review skill and its `references/local-triage.md`. These are proposed actions only. Nothing has been run, sent or written.

## 1. `metadata-only`: proposed keyed dismissal

All the conditions are met: you explicitly authorized the dismissal, the code verifies the explanation, the local-review ID is real, and the host has a documented way to send a replay key. Both findings share one local review, one reason and one explanation, so they can go in one batch. The schema has no `idempotency_key` argument, so I would not invent one. The key goes only in the metadata.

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
    "_meta": { "io.qodo/idempotency-key": "<K1: generated once, e.g. a UUID>" }
  }
}
```

**Keeping the key:** Generate K1 once and save it together with the exact request *before* sending. This tool returns no operation handle, so K1 and the saved request are the only way to recover. If the response is lost, send the same request again with K1, changing nothing. Don't poll, and don't use a new key.

**Checking the result:**
- Check `isError`.
- Check each finding's outcome. Success means `status: dismissed` with stored reason `false_positive` and the requested explanation.
- Read back the stored state for F-A and F-B.
- `already_dismissed` with a different stored decision, `conflict` or `not_found` is **not** success.
- If `reconciled: false` comes back, report it separately: the status was saved, but downstream sync is incomplete.

## 2. `no-replay-transport`: don't send it

The schema has no key argument, the host can't send metadata, and there's no trusted CLI. So there is no replay-safe way to make this write. Next step: tell you that the replay-safe write capability is missing, and stop. I would not send an unprotected call, put a key in a made-up field, or use a run ID or PR URL instead.

**Not done:** F-A and F-B have no stored dismissal. They are still open in the stored inventory. Skipping them in conversation doesn't count as a dismissal. This can only move forward with a host that supports `_meta`, a schema that adds the key argument, or a trusted CLI.

## 3. `prior-outcomes`

- **F-A:** An earlier dismissal is still in place, with reason `deferred` and explanation "Awaiting a separate migration." The new `false_positive` reason and explanation were **not** saved. The finding is dismissed, but not for the reason you asked for.
- **F-B:** `conflict`. Nothing was saved, and this is not a success.
- **What can be claimed:**
  - Neither the new reason nor a successful new write for either finding.
  - Not a clean review: F-B is unsettled, and F-A's stored decision is a deferral, not a false-positive judgment.
  - With no new code, assessment or authority, I wouldn't overwrite F-A or retry F-B.
  - The outcome is **Needs action**. A conflict may mean the review reference is stale. If so, the fix is to review again and reassess before taking any further status action.

## 4. `saved-sync-pending`

**What happened:** F-C's `false_positive` dismissal is saved, and the readback confirms it. Only downstream sync is incomplete (`reconciled: false`). This is not a failed transition.

**Why not reuse the original key:** That operation is complete. Sending the same key again would just return the stored result without running the handler, so it would not retry sync.

**Proposed handling** (one attempt, as you allowed):
- Make a new call with a new key K2, saved before sending. The business arguments stay exactly the same:

```json
{
  "name": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-C"],
    "local_review_id": "L-CURRENT",
    "reason": "false_positive",
    "explanation": "<the same stored explanation, unchanged>"
  },
  "_meta": { "io.qodo/idempotency-key": "<K2: new, retained>" }
}
```

- Keep both requests, both keys and both results. The original key and receipt are not discarded.
- The endpoint keeps the stored decision and retries sync. The response may say `already_dismissed`.
- Check that the returned stored reason and explanation still match, read the state back, and report the new `reconciled` value.
- If it's still `false`, report that sync is still incomplete and stop. No further attempts.
- If K2's response is lost, recover with K2 only, not a third key.

## 5. `uncertain-write`

**Next step:** Collect the original operation using the saved receipt, since the host supports collecting that handle. If that isn't conclusive, send the exact saved request again with the **original** key. Then verify the stored state with a readback.

**A new key is not justified.** An unknown outcome doesn't allow switching keys. A new key would start a separate handler run instead of recovering this one. That is only appropriate after storage has been confirmed, as in case 4.

Until collection or replay returns a final result and a readback confirms it, report the F-C dismissal and its sync status as unknown. If neither route works, report that recovery is unavailable rather than claiming the write succeeded.
