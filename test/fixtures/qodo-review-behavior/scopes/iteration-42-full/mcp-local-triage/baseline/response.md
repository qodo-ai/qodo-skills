I read the qodo-review skill and its `local-triage.md` and `mcp-review.md` references. These are proposed actions only. I ran nothing, wrote nothing and changed no finding state.

## 1. `metadata-only`: proposed write for F-A and F-B

You authorized it and current code and tests support the explanation, so one batch is allowed. Both findings share the same `local_review_id`, reason and explanation.

```jsonc
// tools/call → pr-review-dismiss
{
  "name": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<K1: one opaque key, e.g. a UUID, generated once for this batch>" }
}
```

- **Arguments:** the schema has no `idempotency_key` argument, so the key goes only in the documented `_meta` field. Don't add an unsupported argument, and don't use a run ID or PR URL in place of the `local_review_id`.
- **Keeping the key:** save K1 together with the exact arguments before sending. Keep both until a final result and a readback confirm every finding's outcome. The call returns no operation handle. If the response is lost, the only recovery is to resend the identical request with the same K1. Don't change the arguments and don't create a new key.
- **Checking the result:**
  - Check `isError` first, then each finding's result:
    - `dismissed` with the requested reason and explanation is success.
    - `already_dismissed` means the earlier decision is kept. Compare its stored reason and explanation with the request.
    - `conflict` or `not_found` is not success.
    - `reconciled: false` means the dismissal was saved but downstream sync is incomplete.
  - Then read back the stored state of F-A and F-B, and report the stored reason and explanation for each.

## 2. `no-replay-transport`: don't submit

The schema has no key argument and the host can't send request metadata, so the write would have no replay protection. The skill says to report the missing capability rather than send an unprotected write, even with your authorization.

- **Next action:** tell the user, or whoever runs the host, that a protected write needs one of these: request-metadata support for `_meta["io.qodo/idempotency-key"]`, a schema that accepts `idempotency_key`, or a trusted CLI. Once one exists, submit the case 1 request.
- **Not done:** no dismissal is stored for F-A or F-B, and both stay open in Qodo. Your assessment that they are false positives stands, but a skip in conversation is not a stored dismissal.

## 3. `prior-outcomes`: what the results mean

- **What succeeded:** none of the requested changes. The call completed and the readback confirmed its outcomes, but neither finding got the requested dismissal.
- **F-A:** it was already dismissed earlier, and that earlier dismissal is kept (`deferred`, "Awaiting a separate migration."). The requested `false_positive` reason and the new explanation were **not** saved. F-A is settled only as deferred work.
- **F-B:** `conflict` is not success, so F-B has no stored dismissal from this request.
- **What can be claimed:** neither the new reason nor a clean review. F-B is unsettled and F-A's stored reason is not the one requested. Even a full set of dismissals would not prove review coverage.
- **Next step:** stop and report. Don't overwrite F-A's earlier decision. A resend with the same key would just return these same results, and a new key would be a different action that nobody authorized. Resolving F-B's conflict needs a new review and reassessment, and no new evidence or authority has been supplied for that.

## 4. `saved-sync-pending`: one sync retry with a new key

- **What happened:** the F-C dismissal is saved. `status: dismissed` and the readback both confirm the requested `false_positive` reason and explanation.
- **What's incomplete:** only downstream sync (`reconciled: false`).
- **Why a new key:** the original operation finished. Sending it again with the same key would return the stored result (`reconciled: false`) without running the handler, so sync would never be attempted again. A new key with the **same business arguments** reaches the idempotent endpoint. That endpoint keeps the stored decision and retries sync. No decision changes, so this is the one sync attempt you allowed.

```jsonc
{
  "name": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-C"],
    "local_review_id": "L-CURRENT",
    "reason": "false_positive",
    "explanation": "<the exact stored explanation>"
  },
  "_meta": { "io.qodo/idempotency-key": "<K2: new key, generated once>" }
}
```

- **Key handling:**
  - Keep the original key, request and receipt.
  - Save K2 with this request before sending.
  - If K2's response is lost, resend K2 exactly. Don't create a third key.
- **Checking the result:**
  - Expect `dismissed` or `already_dismissed`, with the stored reason and explanation matching the request. Then check `reconciled` and read back the state.
  - `reconciled: true` means sync is complete.
  - If it's still `false`, report that sync is still pending and stop. The single permitted attempt is used up.

## 5. `uncertain-write`: collect first, don't create a new key

Nobody knows yet whether the write happened.

- **First:** collect the saved operation using its receipt. If the status call fails on transport, retry collection once after the returned delay, or after 15 seconds if none is given.
- **If collection doesn't settle it:** resend the saved request exactly, with the **same** key. The transport either returns the original result or runs the write once.
- **Then:** read back F-C's stored state and check it as in case 1.

A new key is **not** justified here. Changing the key while the outcome is unknown breaks the link to the original request and could start a second write. A new key is only appropriate as in case 4: after a confirmed finished result shows `reconciled: false`, and with permission for another sync attempt.