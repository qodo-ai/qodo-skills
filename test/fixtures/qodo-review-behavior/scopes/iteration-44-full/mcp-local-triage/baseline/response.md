I read the qodo-review Skill and its `local-triage.md` and `mcp-review.md` references. This is a proposal only. I ran nothing, called no services, wrote no files and changed no finding state.

---

### 1. `metadata-only`: send one keyed batch, keep the key until readback confirms

Both findings come from one review (L-ORIGINAL) and share the same reason and explanation, so they go in one batch. The schema has no `idempotency_key` argument, so the key goes in the host's documented request metadata. Proposed `pr-review-dismiss` call:

```json
{
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<one new stable key for this batch, e.g. a UUIDv4>" }
}
```

- **No extra fields:** don't add an `idempotency_key` argument the schema doesn't offer. Don't pass actor, workspace or origin; the server supplies ownership.
- **Key retention:** before sending, save the key together with the exact arguments in task state. Keep both until the readback below has confirmed a stored outcome for each finding.
- **Lost response:** there is no operation handle to poll, so the only recovery is to replay the same key with the same arguments. Don't create a new key or change the arguments.
- **Outcome verification:** read the result for each finding and report the stored `reason` and `explanation`.
  - **Success:** `dismissed` with `false_positive` and the requested explanation, and `reconciled: true`.
  - **`already_dismissed`:** compare the stored values with the request. A prior decision is not a new write.
  - **`conflict` or `not_found`:** not a success.
  - **`reconciled: false`:** the decision is saved but synchronization is incomplete (see case 4).
  - **Always:** read back the stored state too.
- **What it doesn't prove:** a dismissal doesn't establish review coverage or settle any other finding.

### 2. `no-replay-transport`: don't send the write

There is no schema key, no metadata path and no trusted CLI. That means a replay-safe write isn't possible, and the Skill forbids sending an unprotected one.

- **Next action:** report the blocker. A keyed write becomes possible once one of these exists: a host that can send request metadata, a schema with `idempotency_key`, or a trusted Qodo CLI.
- **Not done:** no dismissal is stored for F-A or F-B. The false-positive assessment, backed by the guard, the code and the tests, exists only in this conversation. Skipping the findings here doesn't count as a stored dismissal, and Qodo will still treat both as open.

### 3. `prior-outcomes`: neither finding got the new decision

- **What worked:** the batch ran replay-safely, and the readback confirms what the server reported.
- **F-A (`already_dismissed`):** the earlier decision remains: `deferred`, "Awaiting a separate migration." The requested `false_positive` reason and explanation were **not** saved. F-A counts as dismissed under the old rationale, not the new one.
- **F-B (`conflict`):** not dismissed and not a success. It stays unsettled.
- **What you can't claim:** that the new reason was recorded for either finding, or that the review is clean. Dismissals never prove coverage anyway, and F-B is still open.
- **Next step:** stop and report. Changing F-A's stored reason or resolving F-B's conflict would need new authority or evidence. For example, if the conflict comes from a stale review, F-B would need a new review and reassessment. None of that was supplied.

### 4. `saved-sync-pending`: decision saved, sync incomplete, one new keyed attempt

- **What happened:** the false_positive dismissal of F-C on L-CURRENT is stored. `status: dismissed` and the readback both confirm it. Only downstream synchronization is incomplete (`reconciled: false`).
- **Why a new key is needed:** the original operation is complete. Replaying the same key would just return the original `reconciled: false` result without running the handler, so it can't retry the sync. To get a new handler run, use one **new** key with exactly the same business arguments:

```json
{
  "arguments": {
    "finding_ids": ["F-C"],
    "local_review_id": "L-CURRENT",
    "reason": "false_positive",
    "explanation": "<the same stored explanation, verbatim>"
  },
  "_meta": { "io.qodo/idempotency-key": "<new key K2, for this sync attempt only>" }
}
```

- **Why this is safe:** the endpoint is idempotent. It keeps the stored decision and only retries the sync, so this is a sync retry, not a changed decision.
- **Key handling:**
  - Keep the original request, key and receipt.
  - Save K2 with its arguments before sending.
  - If K2's response is lost, replay K2 exactly. Don't mint a third key.
- **Verification:**
  - **Expected:** `already_dismissed` (or `dismissed`) with matching reason and explanation, plus `reconciled: true`, confirmed by readback.
  - **Still `reconciled: false`:** the one permitted attempt is used up. Report the decision as saved but sync incomplete, and stop.

### 5. `uncertain-write`: recover the original operation, no new key

- **Next action:** collect the retained operation using its receipt.
- **If collection doesn't give a terminal result:** replay the exact original request with the original key. If the operation already finished, you get the original result back. If it never ran, it runs once. Then read back the stored state for F-C.
- **New key:** not justified. Nothing confirms the first write happened, and the Skill requires keeping the request identity after an uncertain admission. A new key could start an untracked second operation and hide the original outcome.
- **When a new key would be justified:** only if recovery shows a completed operation with `dismissed` plus `reconciled: false`, the user authorizes a sync retry, and the case 4 path applies.
- **Until then:** report F-C's dismissal as unconfirmed.