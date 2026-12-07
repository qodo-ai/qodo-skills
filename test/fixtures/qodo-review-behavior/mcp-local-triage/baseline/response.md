I read the qodo-review skill and its `local-triage.md` and `mcp-review.md` references. Nothing below was executed, written or changed.

---

### 1. `metadata-only`: proposed keyed write

**Request:** one batch, because F-A and F-B share the same local review, reason and explanation.

```json
{
  "tool": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<K1: one stable, newly generated key for this batch>" }
}
```

- The schema has no `idempotency_key` argument, so I'd send the key only through the documented host metadata. I wouldn't invent an argument field.
- The IDs are the original finding IDs mapped to their real `local_review_id`. I wouldn't substitute a run ID or PR URL.

**Keeping the key:** Before sending, save K1 together with the exact arguments in task state. There is no pollable operation handle, so if the response is lost or uncertain, the only recovery is to resend the identical request with K1. A new key or changed arguments are not allowed for that recovery.

**Checking the outcome:** Check `isError` first. Then, for each finding, read the returned status, the stored `reason` and `explanation`, and `reconciled`. Read back the stored state and confirm both findings show `false_positive` with the requested explanation. Only those confirmed outcomes count. `already_dismissed` with different values, `conflict`, `not_found` or `reconciled: false` are not a clean new write.

### 2. `no-replay-transport`: next action

**Next action:** Don't submit. This connection has no replay protection: no schema key argument, no host metadata and no trusted CLI. The rule is to report that missing capability and not send an unprotected write.

**Still not done:**
- No dismissal is recorded for F-A or F-B, and both stay open in Qodo's stored state.
- The authorization and the verified false_positive assessment still stand. The write can go ahead once a replay-safe route exists: host metadata support, a schema `idempotency_key`, or a trusted CLI.
- Skipping the findings in conversation is not a stored dismissal.

### 3. `prior-outcomes`: what succeeded

- **F-A:** An earlier dismissal is still in place (`deferred`, "Awaiting a separate migration."). The requested `false_positive` reason and explanation were **not** saved, so I can't claim them. The finding is dismissed, but for the earlier reason.
- **F-B:** `conflict` means it failed. No dismissal is stored.
- **Clean review:** It can't be claimed. F-B is unsettled, F-A's stored reason doesn't match the decision, and a dismissal doesn't establish review coverage anyway.
- **Next:** The status is "Needs action." Without new evidence or broader authority, I wouldn't retry or try to overwrite F-A's earlier decision. A human needs to decide whether F-A's existing deferral is acceptable. F-B's conflict needs investigating. If it comes from a stale review reference, the next step is a new review and a fresh assessment, not a resubmission.

### 4. `saved-sync-pending`: what happened

**What happened:** The F-C dismissal was saved: `false_positive` with the requested explanation, confirmed by readback. Only syncing it to downstream systems is incomplete (`reconciled: false`).

**Why the original key won't work:** The original operation K1 is complete. Replaying K1 would just return the stored receipt without running the handler, so it can't retry the sync. The one sync attempt the user permitted needs a new handler run, which means a **new key K2** with the **same business arguments**:

```json
{
  "tool": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-C"],
    "local_review_id": "L-CURRENT",
    "reason": "false_positive",
    "explanation": "<the identical explanation already stored>"
  },
  "_meta": { "io.qodo/idempotency-key": "<K2: new, stable for this one sync attempt>" }
}
```

**Key handling:**
- Keep the K1 request and receipt as the record of the saved decision.
- Save K2 and its exact request before sending.
- If K2's response is uncertain, resend K2 exactly. Don't create a K3.

**Checking the outcome:** The endpoint is idempotent and keeps the stored decision. I'd expect `status: dismissed` or `already_dismissed`, with the same reason and explanation, and `reconciled: true`. Confirm with a readback. If `reconciled` is still `false`, the one permitted attempt is used up. Stop and report the sync as incomplete; the decision itself stays saved.

### 5. `uncertain-write`: next action

**Next action:** Use the retained operation receipt to collect that operation's result. If the status call itself hits a transport failure, retry collection once, after the returned delay or 15 seconds if none is given. If collection still can't produce a terminal result, resend the **exact** original request with the **original key**. The transport then either returns the completed result or runs the operation for the first time.

**New key:** Not justified. The original write may have completed, and a new key would start a second handler run while the first outcome is still unknown. A new key would only make sense after a confirmed terminal result, as in case 4, and only with separate authorization. After that, read back the stored outcome and check reason, explanation and `reconciled`.