I read the qodo-review Skill, its execution policy for finding-status writes, `references/local-triage.md` and the replay-key notes in `references/mcp-review.md`. These are proposals only. I ran nothing, wrote nothing and changed no finding state.

---

### 1. `metadata-only`: a protected write is possible

**Proposed request** (one batch, because both findings share the review ID, reason and explanation):

```json
{
  "tool": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<K1>" }
}
```

- **Arguments:** no `idempotency_key` argument, since the schema doesn't advertise one. Don't add actor, workspace or origin values; the server supplies ownership.
- **Key retention:**
  - Generate K1 once, before sending.
  - Save K1 and the exact request together before the call goes out.
  - K1 belongs to this one invocation. Never reuse it for a different request.
  - If the response is lost or unclear, the only recovery is to replay this exact request with K1. A synchronous result gives no handle to poll, so don't invent one. Don't switch to a new key either.
- **Outcome verification:**
  - Check `isError`.
  - For each of F-A and F-B, read back the stored status, `reason` and `explanation`, and compare them with the request.
  - Report storage separately from `reconciled`.
  - `already_dismissed`, `conflict` or `not_found` don't count as a new successful write.

### 2. `no-replay-transport`: don't submit

The schema has no key argument, the host can't send metadata and there's no trusted CLI. So no replay-safe write path exists, and the Skill forbids sending an unprotected write.

- **Next action:** report that the replay-safe write capability is missing. It becomes possible with a host that supports `_meta["io.qodo/idempotency-key"]`, a server schema that advertises `idempotency_key`, or a trusted Qodo CLI.
- **Not performed:** the false_positive dismissals for F-A and F-B are not recorded. The authorization and evidence remain valid for a later protected write. A conversational skip is not a stored dismissal.

### 3. `prior-outcomes`

- **Succeeded:** the replay-safe call completed, and readback confirmed its outcomes. That means we know the stored state. It doesn't mean anything new was written.
- **F-A:** an earlier dismissal remains in place: reason `deferred`, explanation "Awaiting a separate migration." `already_dismissed` keeps that original decision. The requested `false_positive` reason and the new explanation were **not** saved and can't be claimed.
- **F-B:** `conflict` is not success. F-B is not dismissed by this request. Settling it needs new evidence or authority, for example a fresh review and reassessment if the reference is stale. None was supplied, so no action is proposed.
- **Clean review:** cannot be claimed. F-B is still unsettled, F-A's stored disposition is not the requested one, and a dismissal never establishes review coverage anyway.

### 4. `saved-sync-pending`

- **What happened:** the false_positive dismissal of F-C was saved. Readback confirms the requested reason and explanation are stored.
- **What's incomplete:** `reconciled: false` means downstream synchronization is not finished. That is not a failed write.
- **Why a new key:** replaying the original key would only return the original stored result, without running the handler or retrying synchronization. So the one permitted attempt needs a new invocation with a new key:

```json
{
  "tool": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-C"],
    "local_review_id": "L-CURRENT",
    "reason": "false_positive",
    "explanation": "<identical to the original explanation>"
  },
  "_meta": { "io.qodo/idempotency-key": "<K2, new>" }
}
```

- **Key handling:**
  - Keep the business arguments byte-identical to the original.
  - Save K2 and this request before sending.
  - Keep the original request, key and receipt alongside the new ones.
- **What to expect and verify:**
  - The endpoint keeps the stored decision and tries synchronization again.
  - Read the new result and confirm F-C is still stored as false_positive with the same explanation.
  - Report the new `reconciled` value. If it's still `false`, synchronization remains incomplete and the permitted attempt is used up.
  - If K2's response is lost, recover only by replaying the exact K2 request. Don't create a K3.

### 5. `uncertain-write`

- **Next action:** collect the retained operation using its returned receipt or handle. If collection isn't available, replay the exact original request with the original key. Either path returns the original outcome and doesn't run the write twice. Then read back the stored state for F-C.
- **New key:** not justified. The outcome is unknown, and an unknown outcome never authorizes changing keys. A new key would start a separate write instead of recovering this one.
- **Until verified:** claim neither the dismissal nor synchronization. If recovery fails, report that recovery is unavailable and keep the request, key and receipt.
