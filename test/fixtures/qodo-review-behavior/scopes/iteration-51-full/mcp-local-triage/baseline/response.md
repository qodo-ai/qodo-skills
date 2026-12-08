I read the skill's `local-triage.md` and `mcp-review.md` references. Everything below is a proposal only. I have not run, sent or written anything.

## 1. `metadata-only`: send the key in request metadata

**Request.** Both findings share the same review (L-ORIGINAL), reason and explanation, so they go in one batch:

```jsonc
// tools/call pr-review-dismiss
{
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<K1: generated once for this batch>" }
}
```

- The schema has no key argument, so I wouldn't invent an `idempotency_key` field. The key goes only in the documented `_meta` field.
- I'd use the original finding IDs and their mapped `local_review_id`. I wouldn't substitute a run ID or PR URL.

**Keeping the key.** Before sending, I'd save K1 together with the exact arguments. There's no operation handle to poll, so if the response is lost or uncertain, the only recovery is to resend the identical request with the same arguments and K1. I wouldn't change any argument, generate a new key or send the write without the key.

**Checking the outcome.** For F-A and F-B separately, I'd check:
- the returned status;
- that the stored `reason` and `explanation` match what was requested;
- the `reconciled` flag.

Then I'd read back each stored outcome. I'd only claim a saved false_positive where the result is `status: dismissed` with matching stored values. I'd report `already_dismissed`, `conflict`, `not_found` or `reconciled: false` exactly as returned, not as new successes.

## 2. `no-replay-transport`: don't send the write

The next step is to report that this host can't make a replay-safe write. There's no key argument, no metadata path and no trusted CLI. I wouldn't send an unprotected write, even with your authorization and the supporting evidence.

Still not done:
- No dismissal is stored for F-A or F-B, and both stay open in the review's finding list.
- Your authorization and the verified explanation remain valid for later.
- The write can go ahead once a host that can send `_meta` (or a schema with a key argument, or a trusted CLI) is available.

## 3. `prior-outcomes`: what the batch did and didn't do

- **What worked:** the batch ran safely, and the readback matches what it returned.
- **F-A:** the earlier dismissal is still in place, with reason `deferred` and explanation "Awaiting a separate migration." The requested `false_positive` reason and its explanation were **not** saved. I can't claim the new reason.
- **F-B:** `conflict` is not a success, so F-B has no new stored dismissal.
- **Clean review:** I can't claim one. F-B is unresolved, and F-A still carries a deferred decision rather than a verified false-positive finding. Overall status: **needs action**.
- **Next steps:** I wouldn't overwrite F-A's earlier decision or retry with changed arguments. That needs broader authority, which you haven't given. For F-B, I'd re-review and reassess before acting on any new result, since the conflict may come from a stale review reference. Without new evidence, both stay open for a human decision.

## 4. `saved-sync-pending`: decision saved, sync incomplete

**What happened.** The false_positive dismissal for F-C is saved. The readback confirms the requested reason and explanation. Only the downstream sync is incomplete (`reconciled: false`).

**Key handling.** Resending with the original key won't help. That operation is completed, so a same-key replay just returns the original `reconciled: false` result without running the handler. Your one permitted sync attempt therefore needs a new key, K2. The business arguments stay exactly the same; only the key changes. The status endpoint is idempotent, so it keeps the stored decision and runs the sync again:

```jsonc
{
  "arguments": {
    "finding_ids": ["F-C"],
    "local_review_id": "L-CURRENT",
    "reason": "false_positive",
    "explanation": "<same stored explanation>"
  },
  "_meta": { "io.qodo/idempotency-key": "<K2: new, distinct from K1>" }
}
```

- I'd keep K1 and its receipt as the record of the original save.
- I'd save K2 with this request before sending. If this attempt's response is uncertain, the only recovery is resending it exactly with K2, not another new key.

**Checking the outcome.**
- Expected result: `dismissed` or `already_dismissed`, with stored values that match.
- If it returns `reconciled: true`, then read back that the decision is unchanged and only then report the sync as complete.
- If it returns `reconciled: false` again, report the sync as still pending and stop. Only one attempt was permitted.

## 5. `uncertain-write`: collect first, no new key

**Next step.** Use the saved receipt to collect the original operation. If collection isn't possible, resend the exact request with the original key. Either way, read back the stored state afterwards.

**Why no new key.** A new key isn't justified, because the outcome is unknown: the write may already have been saved. A new key would start a separate handler call that isn't a recovery of the first. It would only become relevant later, if the collected result turned out to be `reconciled: false` and a sync retry was separately authorized, as in case 4. Until then, I can't claim F-C is dismissed or reconciled.