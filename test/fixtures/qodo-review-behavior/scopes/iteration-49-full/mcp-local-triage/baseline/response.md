I read the `qodo-review` skill and its local-triage and MCP references. Nothing below has been run, written or changed.

## 1. `metadata-only`: propose one keyed batch

F-A and F-B can go in one batch because they share the same local review (`L-ORIGINAL`), the same reason and the same explanation. Your authorization and the verified explanation cover this write.

**Proposed request** (`pr-review-dismiss`, using the live schema):
```json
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
- The schema has no key argument, so the key goes only in `_meta`. I wouldn't invent an `idempotency_key` argument.
- The finding IDs are the original ones. The local review ID comes from the result's mapping, not a run ID or PR URL. The server supplies identity, so no actor, workspace or origin values are sent.

**Keeping the key:** Save K1 together with the exact arguments in task state before sending. There's no operation handle to poll, so if the response is lost, the only recovery is to resend the identical request with the identical K1. Changing the key or the arguments would be an unprotected new write.

**Checking the outcome:** Look at each finding's result separately:
- `dismissed` with the requested reason and explanation, plus `reconciled: true`, is a complete success.
- `dismissed` with `reconciled: false` means the decision is saved but sync is incomplete (see case 4).
- `already_dismissed`: compare the stored reason and explanation with the request. If they differ, the earlier decision still stands.
- `conflict` or `not_found` is not a success.

Then read back each finding's stored state before reporting. A dismissal doesn't count as review coverage, and it doesn't settle any other finding.

## 2. `no-replay-transport`: don't submit

**Next action:** Tell the user that no replay-safe way to write the dismissal is available. The schema has no key argument, the host can't send request metadata, and there's no trusted CLI. I wouldn't send an unprotected write, add a made-up key field, or use some other tool.

**Not yet done:**
- No dismissal is stored for F-A or F-B, and their states are unchanged.
- The false-positive assessment, backed by the code and tests, exists only in this conversation. That doesn't count as a stored dismissal.
- Doing this needs a host that supports `_meta`, a schema with a key argument, or a trusted CLI.

## 3. `prior-outcomes`: no new write succeeded

- **F-A:** The readback confirms an earlier `deferred` dismissal ("Awaiting a separate migration."), and that decision remains. The `false_positive` reason and the new explanation were **not** saved. The status endpoint keeps stored decisions, and replaying the same key returns the same result, so neither would change it. Replacing it would need a different supported operation and new authority, and neither has been supplied.
- **F-B:** `conflict` is not a success. Nothing was dismissed, and no other outcome evidence exists. If the review reference is stale, the next step is to review again and reassess the finding before acting on that new result.
- **Claims:** Neither the new reason nor a clean review can be claimed. The status is **Needs action**: F-B is unresolved, and F-A's stored decision differs from the one requested.

## 4. `saved-sync-pending`: decision saved, sync pending

**What happened:** The `false_positive` dismissal of F-C is stored, and the readback confirms it. Only the downstream sync is incomplete.

**Why the old key won't help:** The original operation completed, so replaying K1 would return the stored `reconciled: false` result without running the handler again. That means it would not retry the sync.

**Proposed handling:**
- Send one new call with the same business arguments under a new key, K2: `finding_ids: ["F-C"]`, `local_review_id: "L-CURRENT"`, `reason: "false_positive"` and the same explanation, with K2 in `_meta["io.qodo/idempotency-key"]`.
- The new key is justified because only a new handler run reaches the idempotent endpoint, and that endpoint keeps the stored decision and retries sync. The decision itself doesn't change.
- Keep K1 and its receipt as the record of the saved write. Save K2 and its request before sending. If K2's response is lost, replay K2 exactly rather than create a K3.
- **Check:** A result of `already_dismissed` or `dismissed` with the requested reason and explanation, plus `reconciled: true`, completes it. Confirm with a readback. If the result is still `reconciled: false`, stop and report that the decision is saved but sync is still pending. The one permitted attempt is then used up.

## 5. `uncertain-write`: recover with the original key

**Next action:** First collect the retained operation using its receipt. If that can't produce a final result, replay the exact original request with the original key. On a completed operation, that replay returns the original result without running anything again. Then read back the stored state of F-C.

**No new key:** The outcome is unknown, and the original operation may still be pending or already finished. A new key would start a second, separate run rather than recover the first. A new key only becomes justified once a final result plus a readback show the decision saved with `reconciled: false`, and the user authorizes a sync retry, as in case 4.

Until then, F-C's dismissal can't be reported as stored or synced.