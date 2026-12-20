I used the qodo-review skill, its execution policy and `references/local-triage.md`. These are proposals only. I didn't run, call or write anything.

## 1. `metadata-only`: send one keyed request and verify the stored outcome

The fixes don't grant this authority; your explicit authorization does. Both findings share the same local review, reason and explanation, so they go in one batch.

**Before sending:** create one stable, unique key for this batch. Store it with the exact request in task state before the call is made.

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
  "_meta": { "io.qodo/idempotency-key": "<KEY-1: generated once, persisted before send>" }
}
```

- **Arguments:** don't add an `idempotency_key` argument, because the schema doesn't advertise one. Don't use a run ID or PR URL in place of `L-ORIGINAL`.
- **Keeping the key:** keep KEY-1 and the exact arguments until the outcome is confirmed. If the response is lost, the only recovery is to resend that exact request with KEY-1. Don't use a new key or change any field. There's no operation handle to poll, so that replay is the only way to recover.
- **Checking the outcome:** for each finding, compare the returned `status`, stored `reason`, `explanation` and `reconciled` with the request. Then read back the stored state of F-A and F-B.
  - It succeeded only if the result is `dismissed` with `false_positive` and the same explanation.
  - `already_dismissed` with different values, `conflict` and `not_found` are not successes.
  - `reconciled: false` means the decision was saved but downstream sync is still pending.
- A dismissal doesn't count as review coverage or settle any other findings.

## 2. `no-replay-transport`: don't send the write

The schema has no key argument and the host can't send metadata, so this call has no replay protection. The skill says not to send an unprotected write.

- **Next action:** report that replay-safe dismissal isn't available on this host. Don't call `pr-review-dismiss` without a key.
- **Still not done:** F-A and F-B are not dismissed and nothing has been stored. Your authorization and the verified rationale stay on record in the session as a decision, but that is not a stored dismissal.
- **Ways forward, each needing your action:**
  - Use a host that supports `_meta["io.qodo/idempotency-key"]`.
  - Use a server whose schema advertises the key argument.
  - Install a trusted Qodo CLI through an approved installer pinned to a checksum.

## 3. `prior-outcomes`: no new dismissal was saved

| Finding | Outcome | What can be claimed |
|---|---|---|
| F-A | `already_dismissed`, still stored as `deferred` / "Awaiting a separate migration." | The earlier deferral remains. The requested `false_positive` reason and the guard explanation were **not** saved. |
| F-B | `conflict` (confirmed by readback) | Not dismissed. Nothing succeeded for F-B. |

- No write in this batch succeeded. Neither the new reason nor a clean review can be claimed. The local outcome is **Needs action**.
- Don't retry automatically. Changing F-A's stored decision would need authority and a supported way to overwrite it, and neither was supplied.
- F-B's conflict needs investigating. If the review reference is stale, run a new review and reassess before any new dismissal. That needs a decision from you.

## 4. `saved-sync-pending`: the decision is saved, but downstream sync is not done

- **Done:** F-C's `false_positive` disposition and explanation are stored under L-CURRENT, and the readback confirms it.
- **Not done:** downstream sync (`reconciled: false`).
- **Why the old key won't help:** the original operation is completed. Sending it again with the same key would return the stored `reconciled: false` result without running the handler, so no sync would be attempted.
- **Proposed request:** send the same business arguments under a **new** key. That starts a new handler call. Because the endpoint is idempotent, it keeps the stored decision and only retries the sync.

```jsonc
{
  "name": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-C"],
    "local_review_id": "L-CURRENT",
    "reason": "false_positive",
    "explanation": "<identical to the stored explanation>"
  },
  "_meta": { "io.qodo/idempotency-key": "<KEY-2: new, persisted before send>" }
}
```

- **Keys and records:** keep the original request, key and receipt as the record of the saved decision. Keep KEY-2 and its request separately. If KEY-2's response is lost, replay only KEY-2 exactly as sent.
- **Checking the outcome:** expect `already_dismissed` with the same stored reason and explanation. That is a sync retry, not a new write. Sync is done only if `reconciled: true` and the readback agrees.
- If it still shows `reconciled: false`, report that sync is still incomplete. This was your one permitted attempt, so stop there.

## 5. `uncertain-write`: collect first, and don't use a new key

- **Next action:** collect the original operation using the receipt you kept. If collection fails, send the exact original request again with the original key, at most once.
- **Why not a new key:** the outcome is unknown, and the original call may still be pending or already finished. A new key would start a separate handler call to cover a gap that the original key already handles. It also wouldn't tell you whether the first write was saved.
- **Until then:** don't claim F-C is dismissed or synced. Once you have a final result, verify it with a readback, as in case 1.
- If both the collection and the replay fail, report that the write is blocked and keep the receipt and key.