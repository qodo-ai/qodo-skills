I read the qodo-review skill, `references/local-triage.md` and the relevant part of `references/mcp-review.md`. Everything below is a proposal only. I ran nothing, sent nothing and changed no finding state.

---

### 1. `metadata-only`

**Assessment:** All the requirements for a write are met. You explicitly authorized it, current code and tests verify the explanation, both findings come from the same local review (`L-ORIGINAL`), and they share one reason and one explanation, so they can go in a single batch. The schema has no `idempotency_key` argument, but the host can send the documented metadata key. Per local-triage, the key goes there. I won't invent an argument the schema doesn't have.

**Proposed request (one call):**
```json
{
  "tool": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<K1: newly generated, unique to this invocation>" }
}
```

**Key retention:** Store K1 and the exact request (same arguments, same order, same values) in task state before sending. This call returns no pollable handle, so the only way to recover from a lost response is to replay this exact request with K1. Don't make up a polling handle, and don't switch to a new key just because the outcome is unclear.

**Outcome verification:** Check `isError`. Then for each finding, read the returned outcome and the stored `reason` and `explanation`, and confirm them with a readback.
- `dismissed` with `false_positive` and the requested explanation means the transition was saved. Report `reconciled` as a separate fact.
- `already_dismissed` means an earlier decision is still in place. Compare its values with this request.
- `conflict` or `not_found` is not a success.

Either way, a dismissal doesn't make the review clean or settle any other finding.

### 2. `no-replay-transport`

**Next action:** Don't submit the write. Report that this host has no replay-safe way to dismiss findings: the schema has no key argument, the host can't send metadata, and there's no trusted CLI. Local-triage rules out an unprotected write, so I won't send one.

**Still not done:** The `false_positive` dismissals for F-A and F-B under `L-ORIGINAL` have not been recorded. Your authorization and the supporting evidence still stand, and the decision can stay in the session report as an agreed but unrecorded disposition. It is not a stored dismissal. To record it, you'd need a host that supports the metadata key, a schema that advertises a key argument, or a trusted CLI.

### 3. `prior-outcomes`

**What happened:** No new transition was saved.
- **F-A (`already_dismissed`):** The earlier dismissal is still in place, with reason `deferred` and explanation "Awaiting a separate migration." The requested `false_positive` reason and its explanation were **not** saved. You can't claim them.
- **F-B (`conflict`):** This is not a success. F-B has no stored dismissal from this batch.

**Claims:** You can't claim the new reason for either finding, and you can't claim a clean review. F-A is deferred, which means it was postponed, not judged incorrect. F-B is unresolved.

**Next step:** Report these outcomes as they are and stop. There's no new code, no new assessment and no broader authority, so changing F-A's stored decision or retrying F-B isn't justified. If F-B's conflict points to a stale review reference, the fix is to review again and reassess the finding first. Replaying the batch won't help.

### 4. `saved-sync-pending`

**What happened:** The status was saved. Readback confirms F-C is stored as `false_positive` with the requested explanation. `reconciled: false` means only downstream synchronization is incomplete. That is not a failed transition.

**Still incomplete:** Downstream synchronization for F-C.

**Proposed handling:** Replaying the original request with the original key won't help. The MCP operation is complete, so a same-key replay just returns the stored result and never reaches the status endpoint again. Your one permitted retry therefore needs a **new invocation with a new key (K2)** and **exactly the same business arguments**:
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
Keep K1 with its request and receipt, and K2 with its request and result. The idempotent endpoint keeps the stored decision and tries the sync again.

**Verification:** Confirm that the stored reason and explanation haven't changed, and report the new `reconciled` value. If it's `true`, synchronization is done. If it's still `false`, report that the saved status stands and sync is still incomplete. Stop there, because your permission covered one attempt.

### 5. `uncertain-write`

**Next action:** Recover the original invocation. You kept an operation receipt and the host can collect it, so collect that operation first. If collection isn't possible, replay the **exact original request with its original key**. If the first attempt completed, the replay returns its stored result. If it didn't, the replay safely carries out the same write once.

**New key?** No. The outcome is unknown, and that doesn't justify a new key. A new key could start a second, separate invocation before you know whether the first one happened. A new key is only justified after storage is verified and a separate sync attempt has been authorized, as in case 4.

After recovery, check the terminal result and read back the stored state, then report storage and `reconciled` separately. If both collection and replay fail, report that recovery isn't available. Don't claim the dismissal was stored or synchronized.