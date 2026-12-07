I read the qodo-review Skill, `references/local-triage.md` and the replay-key notes in `references/mcp-review.md`. These are proposals only. I ran no commands and called no tools.

## 1. `metadata-only`

**Proposed request.** Send one batch, because both findings share the same review, reason and explanation:

```json
{
  "tool": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<K1: newly generated, stable for this invocation>" }
}
```

- The schema has no `idempotency_key` argument, so the key goes only in `_meta`. I won't add a field the schema doesn't list.
- Use only the original finding IDs and the actual local review ID. No run ID or PR URL stands in for it.

**Key retention.** Before sending, save K1 together with the exact request. If the response is lost, the only recovery is to replay that same request with K1. The call is synchronous and returns no operation handle, so I wouldn't try to poll. I also wouldn't switch to a new key while the outcome is unknown.

**Outcome verification.**
- Check `isError` on the result.
- For each finding, read the returned outcome and the stored `reason` and `explanation`.
- Count a finding as recorded only if it came back `dismissed` with `false_positive` and the exact explanation.
- If it came back `already_dismissed`, compare the stored values with the request. `conflict` or `not_found` counts as failure.
- If a finding is `dismissed` with `reconciled: false`, report two facts: the status is saved, and downstream synchronization is incomplete.
- Read back the stored state for both findings before reporting.

## 2. `no-replay-transport`

**Next action: don't submit.** The schema has no replay-key argument, the host can't send metadata, and there is no trusted CLI. That means no replay-safe write path exists. Your authorization doesn't make an unprotected write acceptable.

Report the gap: F-A and F-B have no stored dismissal, and their stored state is unchanged. The dismissal can go ahead once a replay-protected path is available, either a host that supports the `_meta` key, a schema with a key argument, or a trusted CLI. Until then, the assessment and your authorization remain on record, but nothing has been saved.

## 3. `prior-outcomes`

**What succeeded:** No new write.

**F-A** was `already_dismissed`. The earlier `deferred` / "Awaiting a separate migration." dismissal remains, and the requested `false_positive` reason and explanation were not saved. F-A is dismissed, but as deferred work, not as a false positive.

**F-B** returned `conflict`, so it is not dismissed by this request.

**Claims:** You can't claim the new reason for F-A, and you can't claim a clean review. F-B is unresolved, and a dismissal never establishes review coverage anyway. With no new evidence or authority, there is nothing further to do except report these outcomes. If the conflict comes from a stale review reference, the next step would be a new review and a fresh look at F-B, which needs a separate decision.

## 4. `saved-sync-pending`

**What happened:** The `false_positive` dismissal of F-C is stored, confirmed by readback. Only downstream synchronization is incomplete. That is not a failed transition.

**What to avoid:** Replaying the original key returns the stored result without running the handler again, so it would not retry synchronization.

**Proposed request:** A new invocation with a new retained key, K2:

```json
{
  "tool": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-C"],
    "local_review_id": "L-CURRENT",
    "reason": "false_positive",
    "explanation": "<identical to the original request>"
  },
  "_meta": { "io.qodo/idempotency-key": "<K2: new, retained>" }
}
```

- The business arguments stay the same, so the decision doesn't change.
- Keep the original request, key and receipt, plus the new request, K2 and its result.
- The endpoint keeps the stored decision and tries synchronization again. It will likely return `already_dismissed`.
- Confirm the stored reason and explanation still match, then report the new synchronization state from the result.
- If synchronization is still incomplete, report that. You allowed one attempt, so I would stop there.

## 5. `uncertain-write`

**Next action:** Collect the retained operation using its receipt, since the host supports that. If collection can't produce a final result, replay the exact original request with the original key. If the first call completed, the replay returns its stored result. If it didn't, the replay safely finishes it.

**A new key isn't justified.** The outcome is unknown, and that doesn't allow changing keys. A new key could start a second invocation alongside one that may have succeeded.

Once there's a final result, verify it as in case 1: check the stored reason, explanation and `reconciled`, then read back the stored state. If both collection and replay fail, report the recovery as unavailable. Don't claim the dismissal or synchronization succeeded.