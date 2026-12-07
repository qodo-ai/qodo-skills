I read the qodo-review skill and its `local-triage.md` and `mcp-review.md` references. Everything below is proposed only. I ran nothing, called no service, wrote no files and changed no finding state.

---

### 1. `metadata-only`: proposed keyed dismissal

**Why this is allowed:** You explicitly authorized it. F-A and F-B use their original IDs and come from the same local review (L-ORIGINAL). They share one reason and one explanation, and current code and tests support that explanation. So one batch is correct. The schema has no `idempotency_key` argument, so the key goes in the host's documented metadata field instead. I won't invent a schema field.

**Request:**
```json
{
  "tool": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<K1: one fresh UUID minted for this batch>" }
}
```

**Key retention:**
- Create K1 once, before sending.
- Save K1 in task state together with the exact arguments above.
- There is no operation handle to poll. If the response is lost or unclear, the only recovery is to replay this exact request with K1. Change no arguments and create no new key.

**Outcome verification:**
- For each finding, confirm the result is `status: dismissed`, the stored reason is `false_positive` and the stored explanation matches exactly.
- Check `reconciled` separately.
- Read back both stored outcomes.
- If the result is `already_dismissed` with different values, `conflict`, `not_found` or `reconciled: false`, the new write did not fully succeed. Report it that way.
- A dismissal does not establish review coverage.

### 2. `no-replay-transport`: blocked

**Next action:** Don't submit. The host can't send the metadata key and the schema has no key argument, so there's no replay-safe way to write. The skill forbids sending the write without replay protection, and there's no trusted CLI to use instead.

**Report:** Local dismissal is blocked because replay-safe write capability is missing.

**What remains undone:**
- F-A and F-B are still not dismissed.
- Their evidence-backed false_positive assessment stays only in the session's report.

**Ways to unblock:**
- a host that supports `_meta["io.qodo/idempotency-key"]`
- a server schema that adds a key argument
- a trusted Qodo CLI

### 3. `prior-outcomes`: no new write succeeded

**What succeeded:** Only the replay-safe call itself, plus a readback that confirms what is stored.

**F-A:** `already_dismissed` means the earlier decision is still in place: `deferred`, "Awaiting a separate migration." Your requested `false_positive` reason and explanation were **not** saved, and I can't say they were.

**F-B:** `conflict` is not a success. F-B has no new stored dismissal.

**Claims I can't make:**
- That the new reason was recorded for either finding.
- That the review is clean. One finding is deferred work and the other is unresolved.

**Next steps:**
- Changing F-A's stored reason would need new authority and a supported override path. You haven't supplied either.
- F-B's conflict needs investigation. If the review reference is stale, the next step is to review again and reassess. That would be a new assessment, which you'd need to authorize.

**Status:** Needs action.

### 4. `saved-sync-pending`: saved, sync incomplete

**What happened:** The dismissal was saved. F-C's `false_positive` disposition is stored, and the readback confirms it. Only the downstream sync (`reconciled: false`) is incomplete. The decision doesn't need to be submitted again.

**Key handling:**
- The original operation is complete. Replaying it with the same key would just return the cached `reconciled: false` result without running the handler, so it would not retry the sync.
- To retry the sync, the handler has to run again, which needs a **new key (K2)**. This is justified because it's a new action: one sync attempt after a completed operation. It is not recovery from an unclear response.
- The status endpoint is idempotent and keeps the stored decision, so this attempt can't change the decision.
- Keep the original request, key and receipt as the record of what was saved.

**Request:** Same business arguments as the original.
- `finding_ids: ["F-C"]`
- `local_review_id: "L-CURRENT"`
- `reason: "false_positive"`
- `explanation`: copy the retained explanation exactly
- `_meta["io.qodo/idempotency-key"]: K2`

Save K2 with these arguments before sending. If K2's response is unclear, replay only K2 exactly.

**Verification:**
- Confirm the stored reason and explanation are unchanged.
- Check whether `reconciled` is now `true`.
- If it's still `false`, report that sync is still pending and stop. You allowed only one attempt.

### 5. `uncertain-write`: outcome unknown

**Next action:**
1. Collect the operation using the retained receipt.
2. If collection gives a final result, read back the stored state and verify it as in case 1.
3. If collection can't produce a result, replay the exact retained request with the **original key**.

**Is a new key justified?** No. The outcome is unknown, not a known failure, and a new key could run the handler a second time. Keep the original request and key.

**Status:** Don't claim F-C is dismissed or reconciled until there's a final result and a readback.