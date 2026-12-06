I read the qodo-review skill and its `local-triage.md` and `mcp-review.md` references. Everything below is a proposal only: I ran nothing, called no services, wrote no files and changed no finding state.

---

### 1. `metadata-only`: proposed keyed dismissal

**Proposed call** (MCP tool `pr-review-dismiss`):

```json
{
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<K1>" }
}
```

- **One batch is enough.** Both findings share the same local-review ID, reason and explanation. The IDs are the original finding IDs and the actual `local_review_id`, not a run ID or PR URL.
- **The key goes only in `_meta`.** The schema has no `idempotency_key` argument, so I wouldn't add one. The key travels only through the documented metadata path.
- **Key retention:** create K1 once, before sending. Store it in task state together with the exact request (arguments plus metadata). Keep both until the outcome is verified.
- **If the response is lost:** there's no operation handle to poll, and a synchronous result doesn't mean polling is supported. The only recovery is to replay the exact same request with the same K1. Don't rotate the key and don't edit the arguments.
- **Outcome verification:**
  - Check `isError`.
  - Check each finding's outcome and its returned stored `reason` and `explanation` against the request.
  - Report `status` (whether the dismissal was saved) and `reconciled` (whether downstream sync finished) as separate facts.
  - Then read back the stored state of F-A and F-B.
  - `already_dismissed` with different values, `conflict` or `not_found` is not a successful new write.

### 2. `no-replay-transport`: don't submit

There's no key argument in the schema, no request metadata and no trusted CLI. That means there's no way to send the dismissal so it can be safely replayed, and the policy forbids sending it unprotected.

- **Next action:** report that local dismissal is blocked by the missing replay-safe write capability. To unblock it, use one of these:
  - a host that can send `_meta["io.qodo/idempotency-key"]`
  - a schema that advertises a key argument
  - a trusted Qodo CLI
- **Not done:** no dismissal is stored for F-A or F-B. The false-positive assessment, backed by the caller guard, current code and tests, stands only as a recommendation in conversation. Both findings stay open in Qodo's stored state, and I wouldn't describe them as dismissed.

### 3. `prior-outcomes`: neither finding got the new dismissal

- **F-A:** a dismissal exists, but it's the earlier one, not this request. The stored reason is `deferred` with "Awaiting a separate migration." The requested `false_positive` reason and explanation were **not** saved, and this is not a new successful write.
- **F-B:** `conflict`, which is a failure. F-B is not dismissed by this request.
- **What can be claimed:** neither the new reason nor a clean review. A dismissal never establishes review coverage anyway.
- **Next action:** report this as needs action. F-B's conflict needs investigation. If it comes from a stale review reference, the fix is to review again and reassess. Changing F-A's stored reason would need a supported mechanism and new authority, and neither was supplied. No automatic retry.

### 4. `saved-sync-pending`: one new sync attempt with a new key

- **What happened:** the dismissal of F-C (`false_positive`) is stored, and readback confirms it. Only the downstream sync is incomplete (`reconciled: false`). This is not a failed transition.
- **Why not replay the old key (K1):** the original operation is complete. A same-key replay would just return the stored result without calling the handler, so sync would not be retried.
- **Proposed request:** a new call with a newly created key K2. The business arguments stay exactly the same as the original request:

```json
{
  "arguments": {
    "finding_ids": ["F-C"],
    "local_review_id": "L-CURRENT",
    "reason": "false_positive",
    "explanation": "<identical to the stored F-C explanation>"
  },
  "_meta": { "io.qodo/idempotency-key": "<K2>" }
}
```

- **Why this is safe:** the endpoint is idempotent. It keeps the stored decision and tries the sync again.
- **Retention:** keep K1's request and receipt. Keep K2's request and result alongside them.
- **Verification:**
  - Expect `dismissed` or `already_dismissed`, with the stored reason and explanation unchanged.
  - Then check `reconciled`. If it's `true`, sync is complete. If it's still `false`, report: stored, sync incomplete, permitted attempt used. Make no further attempts.
  - Read back again either way.
  - If K2's response is lost, recover with K2 only, never a third key.

### 5. `uncertain-write`: recover the original, no new key

- **Next action:** collect the retained operation using its receipt. A handle was returned, so collecting it is supported. If collection isn't possible, replay the exact original request with the original key. If a status call fails in transport, retry collection once, after the returned delay or 15 seconds if none is given.
- **Is a new key justified?** No. An unknown outcome doesn't authorize key rotation. A new key would start a new handler call instead of recovering the original, and it would blur whether the first write was ever stored.
- **After a terminal result:** read back the stored state. If it shows dismissed with `reconciled: false`, any sync attempt follows case 4, which needs its own authorization and a new key. If recovery itself is unavailable, report the outcome as unknown. Don't claim storage or sync.