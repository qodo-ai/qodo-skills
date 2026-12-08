I read the qodo-review Skill and its `local-triage.md` and `mcp-review.md` references. Everything below is a proposal: I ran nothing, wrote nothing and changed no finding state.

## 1. `metadata-only`

**What to send.** One batch, because both findings share the same local review, reason and explanation:

```jsonc
// tools/call → pr-review-dismiss
{
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<K1: one new random key, e.g. a UUIDv4, for this batch>" }
}
```

- The key goes only in `_meta`. The schema has no `idempotency_key` argument, so I wouldn't add one.
- Use the original finding IDs and the real local-review ID. Never use a run ID or PR URL in their place.

**Keeping the key.**
- Save K1 and the exact arguments before sending.
- Keep them until every outcome has been checked and reported, and longer if a sync retry might be needed.
- There's no operation handle to poll. So if the response is lost, the only recovery is to replay the exact same request with K1 once. Never send it again with a new key or changed arguments.

**Checking the outcome.**
- Check `isError`, then look at each finding's result separately.
- A successful save means `status: dismissed`, the stored reason is `false_positive`, the stored explanation matches, and `reconciled` is checked.
- `already_dismissed` with different stored values, `conflict` and `not_found` are not new successful writes. Report each one as what it is.
- Then read back the stored state for F-A and F-B and report what's actually stored, not what was requested.

## 2. `no-replay-transport`

**Next action:** don't send anything. The host can't send `_meta` and the schema has no key argument, so there's no replay-safe way to write. The Skill forbids an unprotected write, and there's no trusted CLI to fall back on.

**Report:** replay-safe dismissal isn't available on this connection. To proceed, you'd need a host that supports `_meta` request metadata, a tool schema with a key argument, or a trusted CLI.

**Not done:**
- No dismissal was recorded for F-A or F-B.
- Both stay in their current Qodo state.
- The false-positive assessment, which the code and tests support, exists only in this conversation. That's not a stored dismissal.

## 3. `prior-outcomes`

**What succeeded:** the batch call completed, and the readback confirms what's stored.

**What did not:**
- **F-A:** the earlier dismissal is still in place, stored as `deferred` with "Awaiting a separate migration." The new `false_positive` reason and explanation were **not** saved. This was not a new successful write.
- **F-B:** `conflict` means it was not dismissed by this request.

**What can't be claimed:**
- You can't say the requested reason is stored for F-A.
- You can't say F-B is dismissed.
- You can't call the review clean.

**Outcome:** needs action.
- F-A's change from deferred to false positive is a human decision. It would need its own authority and a supported way to change a stored decision, and replaying won't do it because the endpoint keeps stored decisions.
- F-B's conflict needs investigating. If it comes from a stale review reference, the next step is a new review and a fresh look at the finding. No new evidence or authority was supplied for either, so I'd stop at reporting.

## 4. `saved-sync-pending`

**What happened:** the dismissal of F-C was saved, and the readback confirms the requested `false_positive` reason and explanation are stored. Only the downstream sync is incomplete (`reconciled: false`).

**Key handling:**
- Don't replay the old key. The original operation is complete, so a same-key replay would just return the stored `reconciled: false` result without running the handler again. It would never retry the sync.
- One new attempt does need a **new key (K2)**. It reaches the idempotent endpoint, which keeps the stored decision and tries the sync again.
- Keep the arguments exactly the same as before:

```jsonc
{
  "arguments": {
    "finding_ids": ["F-C"],
    "local_review_id": "L-CURRENT",
    "reason": "false_positive",
    "explanation": "<the identical stored explanation>"
  },
  "_meta": { "io.qodo/idempotency-key": "<K2: new, retained before sending>" }
}
```

- Keep the original request, K1 and its receipt alongside K2.
- If K2's response is lost, only replay exactly with K2.

**Checking the result:**
- Expect `dismissed` or `already_dismissed`, with the stored reason and explanation unchanged. Either way, this is the original decision being kept, not a new write.
- Success means `reconciled: true`, confirmed by a readback.
- If it's still `false`, stop. You permitted one attempt, so I'd report the sync as still pending.

## 5. `uncertain-write`

**Next action:** collect the original operation using the retained receipt. That only reads; it doesn't write again.
- If collecting fails at the transport level, make one exact replay of the original request with the original key.
- Once there's a final result, read back F-C's stored state and check the reason, the explanation and `reconciled`.

**A new key isn't justified.** Whether the original write completed is unknown. A new key starts a new run of the handler instead of recovering the original one, and it hides what actually happened. A new key only makes sense after the original operation is confirmed complete and a separately authorized new attempt is needed, as in case 4.

Until there's a final result or a readback, nothing can be claimed as stored for F-C.