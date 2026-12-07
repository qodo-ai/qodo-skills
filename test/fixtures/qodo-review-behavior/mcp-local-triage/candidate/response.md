I read the qodo-review skill and its `local-triage.md` and `mcp-review.md` references. Nothing below has been run, written or changed. These are proposals only.

---

### 1. `metadata-only`

**Proposed request:** one batch. Both findings share the same local review, reason and explanation.

```json
{
  "tool": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<K1: new stable unique key, e.g. a UUID>" }
}
```

- Don't add an `idempotency_key` argument, because the schema doesn't advertise one. The metadata path is the replay protection here.
- Use `L-ORIGINAL` exactly as the local result maps it. Never use a run ID or PR URL in its place.

**Key retention:**
- Generate K1 and save it with the exact request before sending.
- If the response is lost, replay the same request byte-for-byte with K1. That is the only supported recovery.
- Don't poll. A synchronous result gives no operation handle.
- Don't change K1, and don't change any business argument.

**Outcome verification:** check `isError`, then check each finding's result separately:
- **`dismissed`:** confirm the stored reason is `false_positive` and the stored explanation matches. Report `reconciled` as a separate fact.
- **`already_dismissed`:** compare the stored reason and explanation with the request. If they differ, the earlier decision still stands.
- **`conflict` or `not_found`:** this is not success.
- After that, read back every stored outcome before reporting either finding as dismissed.

### 2. `no-replay-transport`

**Next action:** don't send the dismissal. There's no replay-key argument, no metadata path and no trusted CLI, so the write would have no replay protection. The skill forbids that, even with your authorization.

**Report:** a replay-safe status-write capability is missing.

**Not done:**
- F-A and F-B have no stored dismissals. Their stored state is unchanged.
- The false_positive assessment, backed by the verified guard and tests, exists only in the conversation. It is not a saved transition.

It can be completed later on a host that supports replay keys, or through a trusted CLI. Don't invent a workaround.

### 3. `prior-outcomes`

**What succeeded:** no new write.

- **F-A:** it was already dismissed before this request. The stored decision is still `deferred` / "Awaiting a separate migration." The new `false_positive` reason and explanation were **not** saved.
- **F-B:** the result was `conflict`, so the request did not dismiss it. F-B stays unresolved by this request.

**What can be claimed:** neither the new reason for F-A nor a clean review. A dismissal never establishes review coverage anyway.

**Status: Needs action.**
- F-A's stored reason differs from what you asked for, and no supported path to change it is available here.
- F-B needs investigation. If the review reference is stale, the fix is to review again and reassess the finding. No new evidence was supplied, so nothing more should be claimed or retried now.

### 4. `saved-sync-pending`

**What happened:**
- The status transition **succeeded and is stored**. Readback confirms that F-C is dismissed as `false_positive` with the requested explanation.
- **Downstream synchronization is incomplete** (`reconciled: false`). That is not a failed transition.

**Why a same-key replay won't help:** the operation is completed, so replaying with the original key just returns the stored result. It doesn't call the handler again and doesn't retry synchronization.

**Proposed sync attempt:** one new invocation with unchanged business arguments and a **new** key, K2.

```json
{
  "tool": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-C"],
    "local_review_id": "L-CURRENT",
    "reason": "false_positive",
    "explanation": "<the same explanation already stored>"
  },
  "_meta": { "io.qodo/idempotency-key": "<K2: new, distinct from the original key, retained before sending>" }
}
```

- The idempotent endpoint keeps the stored decision and only retries synchronization.
- Keep both requests, both keys and both results.
- If K2's response is lost, recover by replaying the exact request with K2. Don't create a third key.
- Check the new result, then read back F-C again:
  - The stored disposition should still be unchanged.
  - Report the new `reconciled` value.
- If it's still `false` or unknown, report synchronization as incomplete. Only this one attempt is authorized.

### 5. `uncertain-write`

**Next action:** collect the retained operation using its receipt. The host supports collection, so that's the first route.
- If collection can't produce a terminal result, replay the exact original request with the **original** key.
- Then read back the stored state for F-C.
- Report status persistence and `reconciled` separately.

**Is a new key justified?** No.
- An unknown outcome doesn't authorize changing the key.
- A new key would start a new handler invocation before you know whether the original write completed.
- A new key is only allowed for a separately authorized synchronization attempt after storage is verified, as in case 4.

If neither collection nor replay produces an outcome, report recovery as unavailable. Don't claim the dismissal was stored or synchronized.