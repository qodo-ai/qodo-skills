These are proposals only. I ran nothing, wrote nothing and changed no finding state. They follow the qodo-review Skill's finding-status-write gates and its `references/local-triage.md` and `references/mcp-review.md`.

---

### 1. `metadata-only`: submit with the replay key in request metadata

You authorized a `false_positive` dismissal for both findings. The code and tests support the explanation. Both findings map to the same review, `L-ORIGINAL`, and share one reason and explanation, so they can go in one batch.

**Proposed request** (`pr-review-dismiss`, after checking its live schema):

```json
{
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<K1: generated once for this batch>" }
}
```

- The schema has no key argument, so the key goes only in `_meta`. I wouldn't add an `idempotency_key` argument.
- Use the original finding IDs and the real `local_review_id`, never a run ID or PR URL.

**Key retention**
- Generate K1 once. Save it with the exact arguments before sending.
- There's no CLI and no operation handle, so the only recovery is replaying the same request with the same K1. If the response is lost, resend exactly that. Don't use a new key or changed arguments.

**Outcome verification**
- Check each finding's result separately. Success for a finding means `status: dismissed`, the stored reason is `false_positive`, and the stored explanation matches.
- `already_dismissed`: compare the stored reason and explanation with the request. If they differ, the earlier decision still stands.
- `conflict` or `not_found` is not success.
- `reconciled: false` means the decision is saved but downstream sync is pending (see case 4).
- Then read back the stored state of every finding before reporting anything as recorded.

---

### 2. `no-replay-transport`: don't submit

There's no key argument, no metadata path and no trusted CLI, so there's no replay-safe way to write. The next step is to report that missing capability and stop. Sending an unprotected write isn't allowed.

**Not done:**
- F-A and F-B have no stored dismissals.
- The `false_positive` assessment is backed by evidence but exists only in the conversation. A skip in conversation is not a stored dismissal.

**To unblock,** one of these is needed:
- a host that can send `_meta["io.qodo/idempotency-key"]`,
- a tool schema with a key argument, or
- a trusted CLI.

Until then, both findings stay open in the inventory.

---

### 3. `prior-outcomes`: nothing new was stored

- **F-A (`already_dismissed`):** The earlier decision is still stored: reason `deferred`, explanation "Awaiting a separate migration." The requested `false_positive` reason and explanation were **not** saved.
- **F-B (`conflict`):** Not dismissed. A conflict is not success.
- **Succeeded:** The batch was delivered, and the readback confirms the outcomes. No requested disposition was written for either finding.
- **Claims:**
  - I can't say F-A is now `false_positive`.
  - I can't say F-B is dismissed.
  - I can't call the review clean. F-B is still unresolved, and a dismissal never establishes coverage anyway.
- **Status:** Needs action. Nothing new was supplied (no code, assessment, authority or evidence), so no follow-up write is proposed. Changing F-A's stored decision or resolving F-B's conflict needs a human decision. If the conflict comes from a stale review reference, the next step is to review again and reassess F-B before any new write.

---

### 4. `saved-sync-pending`: decision saved, sync incomplete

**What happened:** The F-C dismissal is saved. The readback confirms the requested `false_positive` reason and explanation are stored. Only downstream sync is incomplete (`reconciled: false`), so I wouldn't report F-C as fully handed off.

**Why a new key is needed:** The original operation finished with a known result. Replaying its key would just return that cached result without running the handler, so sync would never be retried. One new handler run is needed:

```json
{
  "arguments": {
    "finding_ids": ["F-C"],
    "local_review_id": "L-CURRENT",
    "reason": "false_positive",
    "explanation": "<identical to the original request>"
  },
  "_meta": { "io.qodo/idempotency-key": "<K2: new, generated once, saved before sending>" }
}
```

- The arguments are identical to the original, so the decision doesn't change.
- Only the key is new. That's justified only because the first operation is confirmed complete.
- The status endpoint is idempotent. It keeps the stored decision and only retries sync.

**Key retention:** Keep the original request, K1 and its receipt as the record of the saved decision. Save K2 with this attempt. If K2's response is lost, recover by replaying the same request with K2, not a third key.

**Verify:**
- Expect `already_dismissed` or `dismissed`, with the stored reason and explanation unchanged.
- `reconciled: true` means sync is done.
- Read back again afterwards.
- If it's still `reconciled: false`, report sync as pending and stop. You allowed exactly one attempt.

---

### 5. `uncertain-write`: collect or replay; no new key

Nothing is known yet: there's no result and no readback. The write may or may not have run.

**Next action:**
1. Collect the existing operation using the saved receipt.
2. If that doesn't produce a final result, replay the exact saved request with the original key.

Either way, I can't claim anything about F-C until there's a final result and a readback.

**A new key is not justified.** It could run the handler a second time while the first result is still unknown, and it would bypass the deduplication that makes recovery safe. A new key becomes relevant only if the recovered result shows the operation completed with `reconciled: false`. That would put you in case 4, which needs its own separate permission for a sync attempt.