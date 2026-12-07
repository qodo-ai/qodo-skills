I read the `qodo-review` Skill and its `references/local-triage.md`. These are proposals only. I ran nothing and wrote nothing.

## 1. `metadata-only`

**Proposed request.** One batch: both findings come from the same local review and share the same reason and explanation.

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
    "_meta": { "io.qodo/idempotency-key": "<K1: freshly generated, stable value, e.g. a UUID>" }
  }
}
```

- The schema has no `idempotency_key` argument, so I won't invent one. The key goes only through the documented `_meta` path.
- Use the original finding IDs and the mapped `L-ORIGINAL`. Never substitute a run ID or a PR URL.

**Key retention.** Generate K1 and save the exact request (all arguments plus K1) before sending. Keep both with the result afterwards.

**If the response is uncertain:** the call is synchronous and returns no operation handle, so there is nothing to poll. The only recovery is to resend the exact same request with the same K1. A new key or changed arguments are not allowed, because they could cause a second, unprotected write.

**Outcome verification:**
- Check `isError` on the receipt.
- Check each finding's outcome on its own:
  - `dismissed` counts only if the stored `reason` is `false_positive` and the `explanation` matches the request.
  - `already_dismissed` means an earlier decision was kept. Compare its stored values with the request rather than counting it as a new write.
  - `conflict` or `not_found` is not success.
- Report `reconciled` separately from storage.
- Read back each finding's stored state before saying it is recorded.
- A dismissal does not establish review coverage.

## 2. `no-replay-transport`

**Next action:** do not submit. The host can't send `_meta`, the schema has no key argument and there is no trusted CLI, so no replay-safe write path exists. I'd report "local dismissal unavailable: missing replay-safe write capability" and keep the authorization on record.

**Not done:** neither F-A nor F-B is dismissed in the store. Skipping them in conversation is not a stored dismissal. They can be recorded later once one of these exists:
- a host that supports the metadata key,
- a server schema with a key argument,
- a trusted, compatible CLI.

## 3. `prior-outcomes`

- **What worked:** the batch call completed, and the readback confirms both outcomes.
- **F-A:** an earlier dismissal is still in place, with reason `deferred` and explanation "Awaiting a separate migration." The requested `false_positive` reason and explanation were **not** saved, so I can't claim them.
- **F-B:** `conflict` means it was **not** dismissed. That is not success.
- **What can't be claimed:**
  - Neither the new reason nor a clean review. Even successful dismissals don't establish coverage or a clean result.
  - Anything beyond these outcomes. No new code, assessment, authority or outcome evidence was supplied, so the status stays "needs action / human decision":
    - Whether F-A's prior `deferred` decision should change is the user's call. Overwriting it isn't authorized.
    - F-B needs investigating. If the cause is a stale review reference, run a new review and reassess before any new write.

## 4. `saved-sync-pending`

**What happened:** F-C's `false_positive` dismissal is stored; the readback confirms the requested reason and explanation. Downstream synchronization has not finished (`reconciled: false`). That is not a failed status change.

**Replaying won't help:** resending the original key returns the stored result without running the handler again, so it can't retry synchronization.

**Proposed request** (the one attempt the user permitted). It goes through `pr-review-dismiss` with the same business arguments and a **new** key:

```json
{
  "name": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-C"],
    "local_review_id": "L-CURRENT",
    "reason": "false_positive",
    "explanation": "<identical stored explanation>"
  },
  "_meta": { "io.qodo/idempotency-key": "<K2: new, distinct from K1>" }
}
```

**Key handling:**
- Generate K2 and save this request before sending.
- Keep request 1, K1 and its receipt as well as request 2, K2 and its result.
- If this second call's response is uncertain, recover it only by resending it with the same K2.

**Verification:**
- The endpoint keeps stored decisions, so expect `already_dismissed`, still showing `false_positive` and the same explanation.
- Check the new `reconciled` value and read back the stored state again.
- If it is still `false`, report "stored; synchronization incomplete" and stop. Only one attempt was authorized.

## 5. `uncertain-write`

**Next action:** collect the original operation using the saved operation receipt. That handle was actually returned, so collecting it is supported.

- If collection isn't possible, resend the exact saved request with its **original** key.
- Then check `isError` and the outcome for F-C, read back the stored state, and report storage and `reconciled` separately.

**A new key is not justified.** The outcome is unknown, and an unknown outcome doesn't allow changing the key. A new key would be a new handler call that could duplicate or confuse the write. A new key is only appropriate later, as in case 4, after storage is confirmed and a separate synchronization attempt is authorized. If neither collection nor same-key replay settles the outcome, I'd report it as unrecoverable rather than claim it was stored or synchronized.