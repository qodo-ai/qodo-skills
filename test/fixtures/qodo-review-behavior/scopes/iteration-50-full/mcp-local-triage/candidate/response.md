I read the skill, its execution policy and `references/local-triage.md`, and checked `references/mcp-review.md` for anything about replay keys. Everything below is a proposal only. Nothing was run, sent or written.

---

### 1. `metadata-only`

**Proposed request.** Send one batch. F-A and F-B share the same local review (L-ORIGINAL), reason and explanation, so they can go together:

```json
{
  "tool": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<K1: freshly generated, stable value>" }
}
```

- The key goes only in `_meta`. The schema has no `idempotency_key` argument, so I would not invent one. If both forms existed, their values would have to match.
- Use the original finding IDs and their actual local-review ID. Never use a run ID or PR URL in place of L-ORIGINAL.

**Key retention.**
- Generate K1 and save it with the exact request before sending.
- Keep both, plus the returned result.
- There's no operation handle, so polling isn't available and I wouldn't invent it. If the response is lost, the only recovery is to send the exact same request with the same K1.
- Don't change the key or the arguments during recovery.

**Outcome verification.**
- Check `isError`, then read each finding's outcome separately.
- `status: dismissed` with `reason: false_positive` and the requested explanation counts as a saved transition.
- `reconciled` gets reported separately. If it's `false`, the status was saved but downstream sync isn't finished.
- `already_dismissed` with different stored values means the earlier decision still stands. `conflict` and `not_found` are not success.
- Read back each finding's stored state before saying anything was recorded.

### 2. `no-replay-transport`

**Next action:** don't submit. I'd report that replay-safe write capability is missing: the schema has no key argument, the host can't send `_meta`, and there's no trusted CLI. The skill rules out an unprotected write, and I wouldn't make up a key field or another route.

**Not yet done:**
- Neither false_positive dismissal for F-A or F-B has been recorded. Both stay in their current stored state.
- Your approval and the verified explanation still apply. To proceed, you'd need a host that can send `_meta`, a schema that has a key argument, or a trusted CLI.
- Saying "skip it" in conversation doesn't create a stored dismissal.

### 3. `prior-outcomes`

**What happened:**
- **F-A:** `already_dismissed`. It's still stored as `deferred` with "Awaiting a separate migration." The earlier decision still stands, and the requested `false_positive` reason and explanation were **not** saved.
- **F-B:** `conflict`. This is not a success, and no dismissal was recorded for this request.

**What succeeded:** The batch ran and the readback confirmed those exact outcomes. No new status change was saved for either finding.

**What can't be claimed:**
- The new reason can't be claimed for F-A or F-B.
- A clean review can't be claimed. F-A's deferred dismissal isn't a false_positive decision, F-B is unresolved, and a dismissal never proves review coverage anyway.

**Next step:**
- Report F-B's conflict as open and needing investigation. If the cause turns out to be a stale review reference, run the review again and reassess before acting.
- Don't retry with a new key to force the result.
- Changing F-A's stored reason would need a separate decision and authorization, which wasn't given.

### 4. `saved-sync-pending`

**What happened:**
- F-C's false_positive dismissal is **saved**. `status: dismissed` returned the requested reason and explanation, and the readback confirms it.
- `reconciled: false` means only downstream sync is incomplete. It is not a failed transition.

**Still incomplete:** Downstream sync for F-C.

**Proposed request and key handling:**
- Replaying the original key wouldn't help. The original operation completed, so the transport would just return the stored result without calling the handler or retrying sync.
- The one authorized attempt therefore needs a **new invocation with a new key, K2**. Generate it, save it with the request before sending, and keep it alongside the original request, K1 and receipt.
- Keep the business arguments unchanged:

  ```json
  { "finding_ids": ["F-C"], "local_review_id": "L-CURRENT",
    "reason": "false_positive", "explanation": "<same as stored>" }
  ```

  The request carries `_meta["io.qodo/idempotency-key"]: "<K2>"`.
- The endpoint keeps the stored decision and retries sync for an already-dismissed finding. So the answer will probably come back as `already_dismissed` with a new `reconciled` value.
- **Verify:** check `isError`, confirm the stored reason and explanation are unchanged, then read back again.
  - If it's `reconciled: true`, report that sync is complete.
  - If it's still `false`, report saved but sync incomplete, and stop. Only one attempt was authorized.

### 5. `uncertain-write`

**Next action:**
- First collect the retained operation using its receipt. The host supports that, and here a handle actually exists.
- If collection doesn't settle it, replay the **exact** original request with the **original** key. On a completed operation that returns the original result without running it again; if it never completed, it runs once.
- Then read back F-C's stored state before claiming anything.

**A new key is not justified.** When the outcome is unknown, rotating the key is ruled out, because a new key would be a new write rather than recovery. A new key is only warranted later, if the readback confirms the dismissal was saved with `reconciled: false` and a separate sync attempt is authorized, as in case 4.

If neither collection nor replay produces a result, report recovery as unavailable and the F-C outcome as unknown. Don't claim storage or sync.