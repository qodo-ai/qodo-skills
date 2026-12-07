I read the `qodo-review` Skill, plus its `references/local-triage.md` and `references/mcp-review.md`. Everything below is a proposal: nothing was run, sent or changed.

---

### 1. `metadata-only`

**Assessment:** You authorized this, current code and tests support the explanation, both findings use the same local review ID L-ORIGINAL, and they share a reason and explanation. That means one batch is allowed. The schema has no replay-key argument, so the key goes in the host's request metadata. You must not send a write without that key.

**Proposed request** (one `pr-review-dismiss` call):

```json
{
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<K1: one stable key for this batch>" }
}
```

**Key retention:**
- Create K1 once for this batch. Save K1 together with the exact arguments before sending.
- No pollable operation handle exists, so exact replay is the only way to recover from a lost response. Replay means the same arguments and the same K1 in the same `_meta` field.
- Never create a new key, and never change any argument, while the outcome is unknown.

**Outcome verification:**
- Check `isError` first. Then read the result for each finding: its status and the stored `reason`/`explanation`. Confirm both with a readback.
- Success means `status: dismissed` with `false_positive` and the exact explanation, for both F-A and F-B.
- `already_dismissed` only counts if the stored values match the request. Otherwise the earlier decision still stands.
- `conflict` and `not_found` are not success.
- `reconciled: false` means the decision is saved but downstream sync is still pending.
- None of these outcomes means the review is clean or that other findings are resolved.

### 2. `no-replay-transport`

**Next action:** Don't submit. No replay-safe way to send this write exists: the schema has no key argument, the host can't send metadata, and there's no trusted CLI. Report that capability as missing. A write without a key is not allowed, and I won't make up a key field or move it into the arguments.

**Not yet done:** Neither dismissal for F-A or F-B is recorded, so both stay in their current stored state. Your authorization and the supporting evidence still stand, and the dismissal remains a recommendation only. To proceed, someone needs to provide one of these, then re-check the schema or capability:
- a host that can send `_meta` request metadata
- a schema that advertises a replay-key argument
- a trusted, compatible CLI (installing one needs its own approval)

### 3. `prior-outcomes`

**What succeeded:**
- The batch was sent safely, and the readback confirms what is stored.
- F-A is dismissed, but under the **earlier** decision: reason `deferred`, explanation "Awaiting a separate migration."

**What did not succeed:**
- The new `false_positive` reason and explanation for F-A were **not** saved. The earlier dismissal remains.
- F-B returned `conflict`. That is not success, and F-B was not dismissed by this request.

**What can't be claimed:**
- You can't say the requested reason was recorded for either finding.
- You can't call the review clean. F-B is unsettled, and a dismissal doesn't establish review coverage anyway.

**Next step:** Report this and stop. With no new code, assessment, authority or evidence, nothing justifies a retry. For F-B, a stale review reference would need a fresh review and reassessment before any new action. Replacing F-A's stored `deferred` decision would need your separate decision and a supported way to do it. The idempotent endpoint keeps stored decisions as they are.

### 4. `saved-sync-pending`

**What happened:** The `false_positive` dismissal for F-C is saved, and the readback confirms the requested reason and explanation. Only downstream sync is incomplete (`reconciled: false`).

**Key handling:** The original call finished, so replaying the same key would just return the original result. The handler wouldn't run again, and sync would not be attempted. To get the one sync retry you allowed, send a **new key (K2)** with exactly the same business arguments. A new key is justified here for three reasons:
- the first operation's outcome is known
- this is a separate action, approved on its own
- the endpoint keeps the stored decision and only retries sync, so the decision isn't changed

**Proposed request:**

```json
{
  "arguments": {
    "finding_ids": ["F-C"],
    "local_review_id": "L-CURRENT",
    "reason": "false_positive",
    "explanation": "<the identical retained explanation>"
  },
  "_meta": { "io.qodo/idempotency-key": "<K2: new, retained before sending>" }
}
```

- Keep K1 and its receipt alongside K2.
- If K2's response is lost, replay K2 exactly. Don't create a third key.

**Verification:**
- Expect `dismissed` or a matching `already_dismissed`, with the same stored reason and explanation, and `reconciled: true`. Confirm with a readback.
- If it's still `reconciled: false`, stop. You allowed only one attempt. Report that the decision is saved and sync is still pending.

### 5. `uncertain-write`

**Next action:** Use the retained operation receipt to collect the original operation. If collection isn't possible, replay the exact original request with the original key. Either way, follow up with a stored-state readback.

**New key:** Not justified. Without a final result or a readback, nobody knows if the original write ran, so the original request's identity has to be kept. A new key would start a separate action while the first one's outcome is still unknown.

A new key is justified only in the case-4 situation: the outcome is confirmed, it shows `reconciled: false`, and a sync retry has been authorized.