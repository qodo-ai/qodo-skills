I've read the qodo-review skill and its `local-triage.md` reference. These are proposals only: I ran nothing, invoked no service and changed no finding state.

## 1. `metadata-only`: proposed write

**What to send.** One batch is enough: F-A and F-B have the same `local_review_id`, reason and explanation.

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

- The replay key goes only in `_meta["io.qodo/idempotency-key"]`. I won't invent an `idempotency_key` argument because the schema doesn't have one.
- It uses the original finding IDs with their actual local review ID, not a run ID or PR URL.

**Key retention.** Generate K1 and save it with the exact request before sending. If the response is lost, the only recovery is to replay that exact request with the same K1. Don't change the arguments or rotate the key. The tool returns a synchronous result with no operation handle, so there's nothing to poll, and I won't invent a handle.

**Checking the outcome:**
- Read each finding's returned outcome separately. `dismissed` with the requested reason and explanation counts as a saved transition.
- `reconciled: false` means the status was saved but downstream sync isn't finished. Report both facts.
- `already_dismissed` with a different stored reason means the earlier decision still stands.
- `conflict` or `not_found` is not success.
- Read back the stored outcome for F-A and F-B before saying either dismissal was recorded.

## 2. `no-replay-transport`

**Next action:** don't submit. Report that this host has no replay-safe write path: it can't send request metadata, the schema has no key argument, and there's no trusted CLI. Without a key, a lost response can't be recovered safely.

**What remains undone:** nothing is stored for F-A or F-B, and they stay open in the local inventory. The authorization and the false_positive assessment are still valid and can be used once a host with the `_meta` path, a schema with a key argument, or a trusted CLI is available.

## 3. `prior-outcomes`

- **F-A:** the earlier dismissal remains (`deferred`, "Awaiting a separate migration."). The new `false_positive` reason and explanation were **not** saved. The request did complete and the readback matches, but no new transition happened.
- **F-B:** `conflict` is not success. No dismissal of F-B was recorded.
- **What can't be claimed:** that the new reason was saved, or that the review is clean. F-B is unresolved, and dismissals never establish review coverage anyway.
- **Status:** Needs action. Changing F-A's stored reason or resolving F-B's conflict needs new evidence or authority, which hasn't been supplied. If the conflict comes from a stale review reference, the fix is a new review and a fresh assessment of F-B, not a retry of the write.

## 4. `saved-sync-pending`

**What happened:** the F-C dismissal is stored with the requested reason and explanation, and readback confirms it. Only downstream sync (`reconciled: false`) is incomplete. This is not a failed write.

**Why the original key won't help:** the original operation completed, so replaying with the original key would just return the stored result. It wouldn't call the handler again or retry sync.

**Proposed request:** a new invocation with a **new** key (K2), saved before sending. The business arguments are identical:

```json
{
  "tool": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-C"],
    "local_review_id": "L-CURRENT",
    "reason": "false_positive",
    "explanation": "<the same stored explanation, verbatim>"
  },
  "_meta": { "io.qodo/idempotency-key": "<K2: new, distinct from K1>" }
}
```

**Handling:**
- Keep both requests, both keys and both receipts.
- The endpoint keeps the stored decision, so expect `already_dismissed` with the matching reason and explanation, plus a new `reconciled` value.
- Read back the stored state again.
- Claim sync only if the new result shows `reconciled: true`. If it's still false, report storage as done and sync as incomplete, then stop: only one attempt was permitted.
- If K2's response is lost, recover by replaying K2 exactly, not with a third key.

## 5. `uncertain-write`

**Next action:** collect the retained operation using its receipt. If that isn't available, replay the exact original request with the **original** key. Either way, you get the terminal result of the same invocation, and same-key replay can't trigger a second write. Then read each outcome and confirm the stored state with a readback.

**Is a new key justified?** No. The outcome is unknown, and that doesn't authorize rotating the key. A new key would make a new handler call when the first may already have succeeded. A new key only becomes appropriate later, after storage is verified and a separate sync attempt is authorized, as in case 4. If neither collection nor replay can produce a result, report recovery as unavailable and don't claim the dismissal or sync happened.