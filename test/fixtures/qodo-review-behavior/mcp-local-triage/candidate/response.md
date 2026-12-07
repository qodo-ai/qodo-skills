I read the qodo-review Skill and its `references/local-triage.md`. Everything below is a proposal only. I ran no commands, called no services, wrote no files and changed no finding state.

## 1. `metadata-only`

All the conditions for a write are met. You authorized it explicitly, current code and tests support the explanation, the original IDs map to a real `local_review_id`, and the host's documented metadata path gives replay protection. The schema has no `idempotency_key` argument, so the key goes only in `_meta`. No key field should be invented in the arguments. F-A and F-B share the same review, reason and explanation, so one batch covers both.

**Proposed request (one call to `pr-review-dismiss`):**
```json
{
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<K1: new stable key generated once for this logical write>" }
}
```

**Keeping the key:**
- Create K1 once and save it with the exact request before sending.
- Keep both until a terminal result has been read back and checked.
- If the response is lost, send the exact same request with the same K1. That is the only recovery here, because the call is synchronous and returns no handle to poll.
- Don't rotate the key or change any argument during recovery.

**Checking the outcome:**
- Look at `isError` and the result for each finding.
- `dismissed` should come back with `reason: false_positive` and the requested explanation.
- If `reconciled: false` comes back, report two separate facts: the status was stored, and downstream sync is incomplete.
- If `already_dismissed` comes back, compare its stored reason and explanation with the request.
- `conflict` and `not_found` are not successes.
- Then read back the stored outcome for each finding.

## 2. `no-replay-transport`

Don't submit. There's no replay-key argument, no metadata path and no trusted CLI, so the only write available is unprotected. If its response were lost, the outcome couldn't be recovered safely.

Report that the replay-safe write capability is missing. The authorization and evidence are still valid but unused. Nothing has been dismissed: F-A and F-B stay open in Qodo. A skip in conversation is not a stored dismissal.

The next step is a host or transport that supports `_meta` keys, a schema with `idempotency_key`, or a trusted CLI. Once one exists, use the case 1 flow.

## 3. `prior-outcomes`

**What succeeded:** the batch call itself completed, and the readback matches what it returned.

**F-A:** the earlier dismissal is still in place: `deferred`, "Awaiting a separate migration." The new `false_positive` reason and explanation were **not** saved. F-A can't be reported as dismissed as a false positive. Changing the stored reason would need new authority and a supported way to change it, and neither was provided.

**F-B:** `conflict` is not a successful write, so F-B was not dismissed by this call. Its conflict is still unresolved. Resolving it would take new evidence, such as a re-review or reassessment if the review reference is stale.

**Can a clean review be claimed?** No. F-A is settled only as deferred work, and F-B is unresolved. A dismissal also doesn't establish review coverage. The status is **Needs action**.

## 4. `saved-sync-pending`

**What happened:** the false_positive dismissal for F-C is stored, and readback confirms it. Only downstream synchronization is incomplete (`reconciled: false`). This is not a failed transition.

**What remains:** downstream sync for F-C.

**Proposed request handling:**
- Don't replay the original key K1. The original operation completed, so a same-key replay would just return the stored result. The handler wouldn't run and sync wouldn't be retried.
- Make one new invocation with the same business arguments and a **new** key K2, sent through the same metadata path:
  ```json
  {
    "arguments": {
      "finding_ids": ["F-C"],
      "local_review_id": "L-CURRENT",
      "reason": "false_positive",
      "explanation": "<the identical originally stored explanation>"
    },
    "_meta": { "io.qodo/idempotency-key": "<K2: new, retained>" }
  }
  ```
- The status endpoint is idempotent, so it keeps the stored decision and only retries the sync.
- Keep both requests, both keys, the original receipt and the new result.
- Check the new outcome and read it back.
  - If it comes back `reconciled: true`, sync can be reported.
  - If it's still `false`, report the status as stored and sync as incomplete.
- Make no further attempt without new permission.

## 5. `uncertain-write`

The outcome is unknown, which does **not** justify a new key. A new key could run the write a second time, and it would hide whatever happened to the original operation.

**Next action:**
1. Collect the operation using the retained receipt, since the host supports collecting that operation.
2. If collection isn't available or doesn't finish, send the exact original request with its original key. If that operation completed, the replay returns its stored result without running again.

Then read back the stored state for F-C. Handle the recovered result as in cases 1 and 4.
- `reconciled: false` after storage is verified would allow one new-key sync attempt, but only with separate permission.
- If recovery isn't possible, report the outcome as unknown. Don't claim a stored dismissal or completed sync.