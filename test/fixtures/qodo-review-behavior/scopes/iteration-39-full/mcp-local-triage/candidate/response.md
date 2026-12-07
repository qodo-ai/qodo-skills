I read the qodo-review skill and its `references/local-triage.md`, plus the replay-key note in `references/mcp-review.md`. Below are proposed actions only. I haven't run, invoked or written anything.

---

### 1. `metadata-only`: proposed keyed MCP dismissal

**Proposed request:** one batch, because both findings share the same local review, reason and explanation.

```jsonc
// tools/call → pr-review-dismiss
{
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<K1: newly generated, stable for this invocation>" }
}
```

- The `arguments` contain no `idempotency_key`, because the schema doesn't advertise one. The key goes only through the documented `_meta` path. Inventing an argument field isn't allowed.
- Use the original finding IDs and their actual `local_review_id`. Never substitute a run ID or PR URL.

**Key retention:**
- Before sending, store K1 together with the exact request: tool name, arguments and `_meta`.
- The call is synchronous and returns no operation handle, so there's nothing to poll. Don't invent a handle.
- If the response is uncertain (lost or timed out), the only recovery is to replay the exact same request with K1. Never change the arguments, and never rotate the key because the outcome is unknown.

**Outcome verification:**
- Check `isError` on the receipt.
- For each of F-A and F-B, read the returned status and the stored `reason`/`explanation`, then compare them with the request.
  - `status: dismissed` with matching values means the transition was saved.
  - `already_dismissed` means an earlier decision is stored. Compare its values and don't claim the new one was saved.
  - `conflict` or `not_found` means the write did not succeed.
- Report `reconciled` separately: `false` means the status was stored but downstream sync is incomplete.
- Read back each stored outcome before reporting anything as recorded.

### 2. `no-replay-transport`: don't submit

- **Next action:** report that no replay-safe write capability is available and stop. There's no `idempotency_key` argument, no host metadata support and no trusted CLI. The skill forbids sending an unprotected write.
- **Not performed:**
  - The F-A and F-B dismissals aren't recorded.
  - There is no receipt and no readback.
  - Both findings stay open in Qodo's stored state.
- Your authorization and the code/test evidence for false_positive remain valid but unused. My assessment that they're false positives is only a conversational disposition, not a stored dismissal.
- **To unblock:** a host that can send `_meta["io.qodo/idempotency-key"]`, a server schema that advertises the key argument, or a trusted CLI.

### 3. `prior-outcomes`: what the readback shows

- **Succeeded:** the replay-safe batch completed, and the readback confirms the outcomes it returned. Neither finding got a new successful write.
- **F-A:** the earlier `deferred` / "Awaiting a separate migration." dismissal is still stored. Your requested `false_positive` reason and explanation were **not** saved, and you can't claim they were.
- **F-B:** `conflict` is not success. F-B isn't dismissed by this call.
- **Claims not available:**
  - That the new reason was recorded.
  - That the review is clean.
  - That the review is ready locally.
- **Outcome:** Needs action.
  - F-B's conflict needs investigation. If it's a stale review reference, review again and reassess before acting.
  - Changing F-A's stored decision would be a separate human decision.
  - No new code, authority or evidence was supplied, so no further write is proposed.

### 4. `saved-sync-pending`: decision saved, sync incomplete

- **What happened:** the dismissal of F-C was saved. The readback confirms `false_positive` with the requested explanation. Only downstream sync is incomplete (`reconciled: false`). That is not a failed stored transition.
- **Why not replay K1:** the original operation is completed. A same-key replay would return the stored result without calling the handler, so it wouldn't retry sync.
- **Proposed sync attempt:** the single new invocation you permitted, with unchanged business arguments and a **new** key.

```jsonc
// tools/call → pr-review-dismiss
{
  "arguments": {
    "finding_ids": ["F-C"],
    "local_review_id": "L-CURRENT",
    "reason": "false_positive",
    "explanation": "<identical to the stored explanation>"
  },
  "_meta": { "io.qodo/idempotency-key": "<K2: new, distinct from K1>" }
}
```

- **Retention:** keep K1, its request and its receipt, and add K2 with its request and result. If K2's response is lost, recover only by replaying K2 exactly. Don't create a K3.
- **Verification:**
  - Expect the idempotent endpoint to keep the stored decision. The status may come back as `dismissed` or `already_dismissed`.
  - Confirm that the stored reason and explanation still match.
  - Read the new `reconciled` value and read back the stored state.
  - If `reconciled` is still `false`, report "stored, sync still incomplete" and stop. The permitted attempt is used up.

### 5. `uncertain-write`: collect first, no new key

- **Next action:** collect the retained operation using its receipt or handle. If a status call fails at the transport level, retry collection once after the returned delay, or after 15 seconds if none is given. Check that the `operation_id` matches.
- **Fallback:** if collection can't produce a terminal result, replay the exact retained request with the **original** key. Then verify the outcome and read back the stored state for F-C, checking reason, explanation and `reconciled` separately.
- **New key: not justified.**
  - An unknown outcome doesn't authorize key rotation.
  - A new key would start a new handler invocation and hide what the original one did.
  - The case-4 exception only applies after storage has been verified, and it needs separate sync permission.
- If neither collection nor replay produces an outcome, report that recovery is unavailable and that F-C's status is unknown. Don't claim it was stored or synced.