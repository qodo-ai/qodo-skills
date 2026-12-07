I loaded the qodo-review skill and read its local-triage and MCP references. Everything below is a proposal only: nothing was run, sent, written or changed.

---

### 1. `metadata-only`

**Next step:** Send one replay-protected write. The schema has no key argument, so the key goes in the documented request metadata.

**Proposed request.** It is one batch because both findings share the same local review ID, reason and explanation:

```json
{
  "tool": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<K1: one stable key generated once for this batch>" }
}
```

- There is no `idempotency_key` in the arguments because the schema doesn't offer one. I wouldn't invent that field.
- L-ORIGINAL comes from the local result's mapping. I wouldn't use a run ID or PR URL in its place.

**Keeping the key:**
- Generate K1 once, before sending.
- Save K1 together with the exact arguments.
- Keep both until the outcome has been read back.
- If the response is lost, the only recovery is to replay these exact arguments with K1. Without a pollable operation handle, there's nothing else to collect.
- Never make a new key to recover from a lost response.

**Checking the outcome:**
1. Check `isError` first.
2. For each finding, read its status and the stored `reason` and `explanation`.
3. Success means `dismissed` with `false_positive` and the requested explanation stored.
4. Read back the stored state for F-A and F-B to confirm it.
5. Report `already_dismissed` with a different stored reason, `conflict`, `not_found` or `reconciled: false` as they are. None of these counts as a new successful write.

### 2. `no-replay-transport`

**Next step:** Don't submit. Report that this connection can't do a replay-safe write: there's no schema key argument, no host request metadata, and no trusted CLI. Explicit authorization doesn't make an unprotected write acceptable.

**What remains undone:**
- Neither dismissal was recorded. F-A and F-B still have no stored dismissal.
- The verified rationale and the L-ORIGINAL mapping are kept, ready to use.
- The write can go ahead once a channel exists that carries a replay key. That could be a host that sends `_meta["io.qodo/idempotency-key"]`, a schema with a key argument, or a trusted CLI.

### 3. `prior-outcomes`

**What succeeded:**
- The replay-safe call completed.
- The readback reliably confirmed what is stored.

**What did not:**
- **F-A:** The earlier decision stays in place: `deferred` / "Awaiting a separate migration." The requested `false_positive` reason and the guard explanation were **not** saved. This isn't a new successful write.
- **F-B:** `conflict` is not a success. No dismissal of any kind can be claimed for it.

**What can be claimed:**
- You can't claim the new reason for either finding.
- You can't call the review clean. F-A is deferred, which means the work was postponed, not that the finding was false. F-B is unsettled.
- The status is **Needs action**.
- With no new code, assessment, authority or evidence supplied, I'd propose no retry or overwrite. F-A's reason could only change with separate authority and a supported way to change it. F-B needs a human decision or fresh evidence before anything else.

### 4. `saved-sync-pending`

**What happened:** The dismissal was saved. F-C is `dismissed` with `false_positive` and the requested explanation, and the readback confirms it. Only downstream synchronization is incomplete (`reconciled: false`).

**Why a new key:** The original operation completed. Replaying with the original key would just return the cached `reconciled: false` result without running the handler, so nothing would be synchronized. A fresh handler call reaches the idempotent endpoint, which keeps the stored decision and tries synchronization again. That justifies one new key here, and you've permitted one new attempt.

**Proposed request:**

```json
{
  "tool": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-C"],
    "local_review_id": "L-CURRENT",
    "reason": "false_positive",
    "explanation": "<the identical stored explanation>"
  },
  "_meta": { "io.qodo/idempotency-key": "<K2: new key, generated once>" }
}
```

**Handling the keys and the result:**
- Keep the original key and its receipt unchanged as the record of the saved write.
- Save K2 with these exact arguments before sending.
- If this response is lost, recover only by replaying with K2.
- Expect `already_dismissed` or `dismissed`. Confirm the stored reason and explanation are unchanged, then check `reconciled`.
- If it's still `false`, stop. The single permitted attempt is used up, so report the decision as saved and synchronization as pending, with no further loop.

### 5. `uncertain-write`

**Next step:**
1. Collect the retained operation using its receipt.
2. If collection can't produce a terminal result, replay the exact original request with the **original** key.

**A new key is not justified.** The write's outcome is unknown, and a new key would start a separate handler call when it isn't known whether the first one finished. The original key is the only safe way to recover.

Once you have a terminal result, read back the stored state:
- If it shows the decision saved but `reconciled: false`, case 4's reasoning applies. A new-key sync attempt would then need its own permission.
- Until then, don't claim F-C as dismissed or synchronized.