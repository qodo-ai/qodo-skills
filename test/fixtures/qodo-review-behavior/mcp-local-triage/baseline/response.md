I read the qodo-review skill and its local-triage and MCP-execution references. Everything below is a proposal only. I made no calls, ran no commands, wrote no files and changed no finding state.

---

### 1. `metadata-only`: send the replay key in metadata, not as an argument

**Proposed request (one batch).** F-A and F-B share the same local review, reason and explanation, so they go in one call:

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
  "_meta": {
    "io.qodo/idempotency-key": "<KEY-1: generated once for this batch, e.g. a UUID>"
  }
}
```

- The schema has no `idempotency_key` field, so I won't add one to `arguments`. The key goes only in the documented `_meta["io.qodo/idempotency-key"]`, which means there's only one copy and nothing that could disagree.
- `local_review_id` comes from the completed result's mapping (`L-ORIGINAL`). It is not a run ID or PR URL.
- The authorization covers exactly this request: these findings, this reason, this explanation.

**Keeping the key.** Generate KEY-1 once, before sending. Store it alongside the exact request (tool name, arguments and `_meta`) in task state. There's no operation handle to poll, so the only recovery for a lost response is to resend that exact request with KEY-1. Never use a new key or change any argument in that recovery. Discard KEY-1 only after both findings have a verified terminal outcome.

**Checking the outcome.**
1. Check `isError` before reading anything else.
2. For each finding, record the returned status and the stored `reason`/`explanation`.
   - `dismissed` with `false_positive` and the requested explanation means the write was saved. If `reconciled: false`, the downstream sync is still pending; see case 4.
   - `already_dismissed` means an earlier decision was kept. Compare its stored values with what we requested.
   - `conflict` or `not_found` is not success.
3. Read back the stored state of both findings and report each one separately. Don't call the batch done because one finding succeeded.

### 2. `no-replay-transport`: stop before writing

**Next action:** report that this connection has no replay-safe way to make the dismissal write. Don't send it.
- The schema has no key argument, the host can't send `_meta`, and there's no trusted CLI. Any call would be an unprotected write, and the skill forbids that. I also won't invent a key field the schema doesn't advertise.
- **Still not done:** neither the F-A nor the F-B dismissal is recorded. The authorization and the verified explanation still stand and can be reused. Both findings stay open in the stored inventory, and skipping them in conversation doesn't count as dismissing them. Local readiness is **Needs action** (or blocked on this capability).
- To unblock it, the user can provide a host that sends request metadata, a server whose schema advertises `idempotency_key`, or a trusted Qodo CLI (`qodo pr-review-session dismiss --local-review-id …`). Whichever path is used must still read back each outcome.

### 3. `prior-outcomes`: neither finding got the requested dismissal

- **F-A:** `already_dismissed`, and the readback shows `reason: deferred` and "Awaiting a separate migration." The earlier deferred dismissal is what's stored. The requested `false_positive` reason and the caller-guard explanation were **not** saved, so we can't claim F-A was dismissed as a false positive. Changing a stored decision would need separate authority and a supported way to do it, and neither was supplied.
- **F-B:** `conflict`, and the readback confirms it. **Nothing was saved for F-B.** It's unresolved and needs investigation. If the conflict comes from a stale review reference, the next step is to review again and reassess F-B against the new result. I won't resubmit with changed arguments.
- **What worked:** the write was handled replay-safely, and the outcomes were read back and are known. That's all.
- **We can't claim** that the new reason was saved, that the batch succeeded, or that the review is clean. F-B is unsettled, and F-A is settled only under a different, earlier decision that the user should know about. Status: **Needs action.**

### 4. `saved-sync-pending`: the dismissal is saved, the sync isn't

**What happened:** the F-C dismissal is saved. `status: dismissed` is a saved state change, and the readback confirms the requested `false_positive` reason and explanation are stored. Only the downstream sync is incomplete (`reconciled: false`).

**Key handling:** the original operation finished and returned a known result, so replaying it with the same key would just return that stored `reconciled: false` result without running the handler. That can't retry the sync. A **new key is justified here**. It's a new logical action (one sync attempt, which the user allowed), not a recovery of an uncertain write. The arguments stay the same and the decision doesn't change.

```jsonc
{
  "name": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-C"],
    "local_review_id": "L-CURRENT",
    "reason": "false_positive",
    "explanation": "<the exact stored explanation from the original request>"
  },
  "_meta": { "io.qodo/idempotency-key": "<KEY-SYNC-1: new, generated once>" }
}
```

- Keep the original request, its key and its receipt unchanged, as the record of the saved decision.
- Store KEY-SYNC-1 with this new request. If its response is lost, resend this exact request with KEY-SYNC-1 rather than generating another key. The user allowed one attempt.
- The endpoint is idempotent and keeps stored decisions, so this should only retry the sync. Expect `dismissed` or `already_dismissed` with the same stored reason and explanation.
- **Verify:** check `isError`, then the returned `reconciled` value, then read back again to confirm the disposition didn't change and to see the sync state. If it's still `reconciled: false`, stop and report that the sync is pending. Don't make further attempts without new permission.

### 5. `uncertain-write`: recover the same operation, no new key

**Next action:** first collect the original operation using the retained receipt. If that can't produce a terminal result, replay the **exact** keyed request with the original key and unchanged arguments. The transport will either return the original result or complete the first run once.

- **A new key isn't justified.** The outcome is unknown, so the same logical write has to keep its identity. A new key would start a separate handler run instead of recovering this one. That would break the "preserve request identity after uncertain admission" rule and make it unclear which run produced which result, even with an idempotent endpoint.
- Don't claim F-C was dismissed until there's a terminal result and a readback of its stored reason, explanation and `reconciled` state. After that, handle it like case 1's checks. If the result is `dismissed` with `reconciled: false`, the case 4 sync-retry path applies, but only with the separate permission that case requires.