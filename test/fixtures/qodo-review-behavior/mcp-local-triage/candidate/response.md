I read the qodo-review skill and its `local-triage.md` and `mcp-review.md` references. Everything below is a proposal: I haven't sent any requests, run any commands, written any files or changed any finding state.

---

### 1. `metadata-only`

**Proposed action:** Send one replay-protected MCP call. F-A and F-B can share it because they have the same `local_review_id`, reason and explanation.

```json
{
  "tool": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<K1: unique key generated once, before sending>" }
}
```

- **IDs:** These are the original finding IDs and the local-review ID from the completed result. No run ID or PR URL is substituted.
- **No key in arguments:** The schema doesn't offer an `idempotency_key` argument, so I don't add one. The key travels only in the documented `_meta` field.
- **Key retention:**
  - Generate K1 once and save it with the exact request before sending.
  - If the response is uncertain (lost, timed out or unparseable), replay the exact same request with K1. Don't change any argument and don't create a new key.
  - The call is synchronous and returns no operation handle, so there is nothing to poll. Same-key replay is the only recovery.
- **Outcome verification:**
  1. Check `isError` on the response.
  2. Check each finding's outcome separately. For F-A and F-B, confirm `status: dismissed` and that the stored `reason` and `explanation` match the request.
  3. Treat `already_dismissed` with different stored values as a prior decision that remains in place, not as our write. Treat `conflict` or `not_found` as not succeeded.
  4. Report `reconciled` separately from whether the status was stored.
  5. Read back the stored state before reporting anything as recorded.

### 2. `no-replay-transport`

**Next action:** Don't submit the dismissal. The schema has no key argument, the host can't send `_meta`, and there's no trusted CLI, so the write would have no replay protection. The skill forbids that, and a lost response could not be safely recovered.

Report that replay-safe dismissal is unavailable on this host. To proceed, someone needs to provide one of these:
- a host that can send `_meta["io.qodo/idempotency-key"]`
- a schema that accepts `idempotency_key`
- a trusted CLI

**Still not done:** Neither F-A nor F-B has a stored dismissal, so both are still open in Qodo. The verified false-positive assessment can appear in the conversation as a recommendation, but it is not a stored dismissal.

### 3. `prior-outcomes`

- **Succeeded:** The batch ran and the readback is verified. Nothing new was stored.
- **F-A:** An earlier dismissal was already stored as `deferred`, with explanation "Awaiting a separate migration." That decision is still in place. The requested `false_positive` reason and the new explanation were **not** saved. I can't say F-A was dismissed as a false positive.
- **F-B:** Returned `conflict`, which is not success. F-B has no new dismissal.
- **Claims:** Neither the new reason nor a clean review can be claimed. Dismissals don't establish review coverage, and F-B remains unsettled.
- **Next:** Report this and stop.
  - Changing F-A's stored reason would need separate authorization and a supported path for it.
  - F-B's conflict needs investigation. If the review reference turns out to be stale, the process is to review again and reassess before acting. None of that is authorized yet.
  - I won't retry or use a new key to make the outcome look different.

### 4. `saved-sync-pending`

**What happened:** The dismissal of F-C was saved as `false_positive` with the requested explanation, and readback confirms it. Downstream synchronization is incomplete (`reconciled: false`). That is a pending sync, not a failed transition.

**Why replaying the old key won't help:** The original operation is complete. A same-key replay just returns the stored result without calling the handler, so it would not retry synchronization.

**Proposed request:** A new call with the same business arguments and a new key K2, generated once and retained:

```json
{
  "tool": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-C"],
    "local_review_id": "L-CURRENT",
    "reason": "false_positive",
    "explanation": "<the same explanation as the original request>"
  },
  "_meta": { "io.qodo/idempotency-key": "<K2: new key, different from K1>" }
}
```

- **Expected behavior:** The new key reaches the idempotent status endpoint. It keeps the stored decision and tries synchronization again. The response will probably say `already_dismissed`. That is expected and is not a new decision.
- **Retention:** Keep both requests, both keys, both results and the original receipt. If K2's response is uncertain, replay only K2. Don't create a third key; this attempt is the one the user permitted.
- **Verify:**
  - The stored reason and explanation still match.
  - Check the new `reconciled` value. Claim synchronization only if it returns `true`. If not, report that sync is still incomplete.

### 5. `uncertain-write`

**Next action:** Use the retained operation receipt to collect the original operation's result. If collecting isn't possible, replay the exact retained request with its original key. Either way, a completed operation returns its original result without running the handler again. Then read back the stored state.

**New key:** Not justified. The outcome is unknown, and an unknown outcome doesn't permit key rotation. A new key is only appropriate after storage is verified, for a separately permitted synchronization attempt like the one in case 4. If both collection and replay fail, report that recovery is unavailable. In that case I won't claim the dismissal was stored or synchronized.