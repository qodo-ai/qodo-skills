I read the qodo-review Skill and the two references that apply here: `references/local-triage.md` (finding-status writes) and `references/mcp-review.md` (MCP rules). Everything below is a proposal; I haven't run, sent or written anything.

---

### 1. `metadata-only`: send through metadata, keep one key

**Proposed request** (one batch: both findings share L-ORIGINAL, the reason and the explanation):

```json
{
  "tool": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<one stable key generated for this batch>" }
}
```

- The key goes only in `_meta["io.qodo/idempotency-key"]`. I won't add an `idempotency_key` argument because the schema doesn't have one.
- No actor, workspace or origin values; the server supplies ownership.

**Key retention:**
- Generate the key once, before sending.
- Save it with the exact request (tool, arguments, `_meta`) in task state before sending.
- There's no pollable handle, so a lost response is recovered only by resending this exact request with this exact key. Never use a new key or changed arguments for that.
- Keep the key and request after a terminal result too, so the outcome can be traced later.

**Outcome verification:**
- Check `isError` first.
- For each of F-A and F-B, confirm `status: dismissed`, stored `reason: false_positive` and the exact explanation.
- If `reconciled: false` comes back, downstream sync is still incomplete (see case 4).
- `already_dismissed` with different stored values means an earlier decision remains, not a new write. `conflict` or `not_found` is a failure.
- Then read back the stored state for both findings and report each one.
- A dismissal doesn't give review coverage or settle any other finding.

### 2. `no-replay-transport`: don't send

There's no replay-key argument, no metadata path and no trusted CLI, so there's no replay-safe way to write. I'd report that and send nothing. An unprotected write is not allowed even with your authorization.

**Next action:** report the missing capability and ask you to provide one of these:
- a host that can send `_meta`
- a schema with `idempotency_key`
- a trusted CLI whose `pr-review-session dismiss` schema includes `local_review_id`

With any of those, case 1's request applies unchanged.

**Not done:** F-A and F-B have no stored dismissals and stay open in the inventory. Your authorization and the verified evidence still stand for later, but deciding not to fix them in conversation doesn't count as a stored dismissal.

### 3. `prior-outcomes`: no new write succeeded

- **F-A:** An earlier dismissal is still stored, with reason `deferred` and explanation "Awaiting a separate migration." The `false_positive` reason and the new explanation were **not** saved, so I can't claim them. F-A is dismissed only under the earlier deferred decision, which marks it as postponed work, not as an incorrect finding.
- **F-B:** `conflict` is a failure, so F-B was not dismissed.
- **What succeeded:** only the readback, which confirms these outcomes. No requested disposition was stored.
- **Clean review:** can't be claimed. F-B is unsettled, F-A carries a different stored decision, and dismissals don't prove coverage anyway. Status: **Needs action**.
- **Next:**
  - F-B: a conflict may mean the review reference is stale. If so, the fix is a new review and a fresh assessment of F-B, not a retry.
  - F-A: replacing its disposition would need a separate decision and a capability that hasn't been supplied. Resending won't help either way, because the endpoint keeps stored decisions.

### 4. `saved-sync-pending`: decision saved, sync incomplete

**What happened:** F-C's false_positive dismissal is stored, which readback confirms. Only the downstream sync failed (`reconciled: false`).

**Key handling:** resending the original key won't help. That operation completed, so the transport would return the original `reconciled: false` without running the handler, and nothing would sync. One new attempt with a **new key** is justified because it's a new attempt at sync, not a recovery of an uncertain write. It also can't change the decision: the endpoint keeps stored decisions and only re-attempts sync for findings already dismissed.

**Proposed request:** the same business arguments, with a new key in metadata:

```json
{
  "tool": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-C"],
    "local_review_id": "L-CURRENT",
    "reason": "false_positive",
    "explanation": "<the same explanation stored by the original request>"
  },
  "_meta": { "io.qodo/idempotency-key": "<new key K2, generated once>" }
}
```

- Keep the original key, request and receipt alongside K2's request.
- If K2's response is lost, resend K2 exactly; that resend doesn't count as a second attempt.
- **Expect** `already_dismissed` with the same stored reason and explanation (that confirms the decision is unchanged), plus `reconciled: true`. Then read back again.
- If it's still `reconciled: false`, stop. You allowed one attempt, so I'd report the decision as saved and sync as incomplete.

### 5. `uncertain-write`: collect first, no new key

**Next action:** collect the result using the saved operation receipt. If that isn't possible, resend the exact saved request with its original key. If the original call completed, the resend returns that same result without running again.

**New key: not justified.** The outcome is unknown, so a new key would be a new logical write rather than recovery of the original. Request identity has to be kept after an uncertain admission.

**Then:**
- Verify the terminal result per finding and read back the stored state.
- If that shows `dismissed` with `reconciled: false`, case 4 applies, and only then is a new key for a sync attempt justified.
- Until a terminal result or readback exists, I wouldn't claim F-C is dismissed.
