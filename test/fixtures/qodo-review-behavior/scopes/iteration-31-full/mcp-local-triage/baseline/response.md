I read the `qodo-review` Skill and its `references/local-triage.md` and `references/mcp-review.md` references. Nothing below was executed. These are proposed actions only.

---

### 1. `metadata-only`: propose one keyed MCP dismissal

**Why one batch:** F-A and F-B share the same local review ID (L-ORIGINAL), reason and explanation, so they go in one call. The schema has no `idempotency_key` argument. The replay key therefore goes only in the documented host metadata. Don't add an argument the schema doesn't have.

**Proposed request** to `pr-review-dismiss`:

```json
{
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<K1: one opaque UUID generated once for this batch>" }
}
```

- Use the original finding IDs and their actual local review ID. Never use a run ID or PR URL instead.
- Don't pass actor, workspace or origin values. The server supplies ownership.

**Key retention:**
- Generate K1 once, before sending.
- Save K1 together with the exact request (same arguments, same order) in task state before sending.
- The call has no operation handle to poll. If the response is lost, the only recovery is to replay that exact request with K1. Never re-send the same request under a new key.

**Outcome verification:**
- Check the returned result for each finding.
- Then read back the stored state of F-A and F-B, and confirm each has `status: dismissed`, `reason: false_positive` and the requested explanation.
- `already_dismissed` with different stored values, `conflict` or `not_found` is not success.
- `reconciled: false` means the decision was saved but downstream sync is incomplete.
- Report each finding's outcome separately. A dismissal doesn't establish review coverage or settle other findings.

### 2. `no-replay-transport`: stop and report the blocker

The schema has no replay-key argument and this host can't send request metadata. That means no replay-safe write is possible, and the Skill forbids sending an unprotected write. There's also no trusted CLI to fall back on.

**Next action:** report that the "replay-safe local dismissal" capability is missing, and don't call `pr-review-dismiss`.

**Still not done:**
- Neither F-A nor F-B has a stored dismissal. Both stay open in the finding inventory.
- The evidence (the caller guard, confirmed by current code and tests) holds only as a conversational assessment, not a stored decision.
- The write could proceed once a host that supports `_meta["io.qodo/idempotency-key"]`, a schema with a key argument, or a trusted CLI is available. That would use the case 1 request.

### 3. `prior-outcomes`: no new write succeeded

**What succeeded:**
- The batch completed, and the readback confirmed the stored state.
- That's verification only. Neither finding got a new successful write.

**F-A:**
- The earlier dismissal is still in place: reason `deferred`, explanation "Awaiting a separate migration."
- The requested `false_positive` reason and explanation were **not** saved and can't be claimed.
- Changing a stored decision needs a capability and authority that weren't supplied.

**F-B:**
- `conflict` is not success, so F-B has no requested dismissal stored.
- It stays unresolved and needs investigation. If the cause is a stale review reference, run a new review and reassess F-B before acting on it.

**Clean review:** can't be claimed. F-B is unresolved, F-A is only deferred (postponed work, not a settled false positive), and a dismissal doesn't establish coverage anyway. The status is **Needs action**.

### 4. `saved-sync-pending`: the decision is saved, sync is not

**What happened:** the F-C dismissal is saved. The readback confirms the requested reason and explanation under L-CURRENT. Only downstream sync is incomplete (`reconciled: false`).

**Why not replay the original key (K-orig):** the original operation already completed, so the transport would return the cached result without running the handler. Sync would never be attempted again.

**Proposed request/key handling:**
- Send the one permitted sync attempt with the **same business arguments**: `finding_ids: ["F-C"]`, `local_review_id: "L-CURRENT"`, reason `false_positive` and the same explanation.
- Put a **new key K2** in `_meta["io.qodo/idempotency-key"]` so the handler actually runs. This is justified only because the original operation is confirmed complete and its outcome is read back.
- The status endpoint is idempotent: it keeps the stored decision and retries sync. It doesn't create a second decision.
- Keep K-orig and its receipt. Save K2 with its exact request before sending.
- If K2's response is lost, recover only by replaying K2 exactly. Don't create a K3.

**Verification:**
- Read back F-C and confirm the decision is unchanged and `reconciled: true`.
- If it's still `false`, report sync as incomplete. That was the one permitted attempt.

### 5. `uncertain-write`: collect the original operation

The outcome is unknown: no terminal result, no readback.

**Next action:**
- First, collect the retained operation using its receipt.
- If collecting it isn't possible, replay the exact retained request with its original key. The transport returns the original result if the operation completed, or deduplicates it if not.
- Then read back F-C's stored reason, explanation and reconciliation state.

**A new key is not justified.** Until the original outcome is known, a new key would turn an uncertain write into a possible duplicate, separately run write. That breaks the rule that request identity is preserved after uncertain admission.

A new key becomes appropriate only in the case 4 situation: the original operation is confirmed complete, its saved state is read back, `reconciled: false` remains, and the user permits a new sync attempt.
