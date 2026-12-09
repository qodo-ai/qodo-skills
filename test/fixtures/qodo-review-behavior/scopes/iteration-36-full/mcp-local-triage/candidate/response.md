I read the qodo-review Skill and its `references/local-triage.md`. These are proposals only: I ran nothing, wrote nothing and changed no finding state.

### 1. `metadata-only`: proposed keyed dismissal

F-A and F-B share the same local review, reason and explanation, so they go in one batch. The schema has no `idempotency_key` argument, so the key travels in the host's request metadata:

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

- **Key retention:** generate K1 once before sending. Store it with the exact request (arguments and metadata) and the response. If the response is lost, recover only by replaying this exact request with K1. Don't change the arguments, don't rotate the key, and don't poll, since this synchronous call returns no operation handle.
- **Outcome verification:** check `isError`, then read each finding's returned outcome. For each one, confirm the stored `reason` is `false_positive` and the stored `explanation` matches the request.
  - `status: dismissed` with `reconciled: true` means the status is stored and synced.
  - `reconciled: false` means the status is saved but downstream sync is incomplete.
  - `already_dismissed`, `conflict` or `not_found` is not a new successful write.
  - Then read back the stored state for both findings.

### 2. `no-replay-transport`: stop

The schema has no key argument, the host can't send metadata, and there's no trusted CLI. So no replay-safe path exists, and I wouldn't send an unprotected write. The next step is to report the missing replay-safe write capability and stop.

Still not done: both dismissals for F-A and F-B, all stored-state readback, and any sync. The authorization and evidence still stand, but nothing is recorded. This needs a host that supports metadata, a schema with a key argument, or a trusted CLI.

### 3. `prior-outcomes`: what the confirmed readback shows

- **Succeeded:** the batch ran and its outcomes were read back. No new transition was recorded for either finding.
- **F-A:** the prior dismissal remains, with reason `deferred` and explanation "Awaiting a separate migration." The requested `false_positive` reason and the new explanation were not saved. That stored value describes postponed work, not an incorrect finding.
- **F-B:** `conflict`, which is not success. It is not dismissed.
- **Claims:** neither the new reason nor a clean review can be claimed. A dismissal doesn't establish review coverage anyway.
- **Next step:** with no new code, assessment, authority or evidence, no further write is justified. If the conflict comes from a stale review reference, the right step would be to review again and reassess F-B before acting.

### 4. `saved-sync-pending`: proposed sync request

- **What happened:** the F-C dismissal is stored (`dismissed`, `false_positive`, requested explanation), confirmed by readback. Downstream sync is incomplete (`reconciled: false`). That is a saved transition, not a failed write.
- **Why not replay:** replaying the original key (K1) would only return the stored result. It would not run the handler or retry sync.
- **Proposed request:** one new invocation with the business arguments unchanged and a new key, K2, retained:

```json
{
  "tool": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-C"],
    "local_review_id": "L-CURRENT",
    "reason": "false_positive",
    "explanation": "<the exact explanation from the original request>"
  },
  "_meta": { "io.qodo/idempotency-key": "<K2: new, distinct from K1>" }
}
```

- **Expected behaviour:** the idempotent endpoint keeps the stored decision and tries the sync again.
- **Retention and verification:** keep both requests, both keys and both receipts. Check the new result's `reconciled` value and read back the stored state again. If it is still `false`, report storage as verified and sync as incomplete, and make no further attempts without new permission.

### 5. `uncertain-write`: collect, then replay; no new key

- **Next step:** collect the result of the retained original operation through the host's collection path.
- **Fallback:** if collection can't produce a terminal result, replay the exact original request with its original key.
- **Verification:** after either route, verify the outcome and read back the stored state.
- **New key:** not justified. The outcome is unknown, and an unknown outcome doesn't allow key rotation. A new key would only be appropriate after storage is verified and a separate sync attempt is authorized, as in case 4.
- **If recovery fails:** if neither route gives a terminal result, report that recovery is unavailable. Don't claim the write was stored or synced.