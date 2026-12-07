I used the qodo-review skill with its local-triage reference. Everything below is a proposal: nothing was run, written or changed.

## 1. `metadata-only`: proposed keyed write

**Proposed request.** One batch, because both findings share the same local review ID, reason and explanation:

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

- The schema has no `idempotency_key` argument, so the key goes only in `_meta`. There's no second key to keep in sync.
- The IDs are the original finding IDs and the real local review ID. No run ID or PR URL stands in for it.

**Key retention.**
- Create K1 once, before sending.
- Save K1 together with the exact request (same arguments, same metadata) so it can be replayed byte-for-byte.
- If the response is lost, the only recovery is to replay that exact request with K1. The tool returns a synchronous result with no operation handle, so there's nothing to poll. Don't make one up.
- Lost responses never justify a new key.

**Outcome verification.**
- Check `isError` on the result.
- For each finding, read the returned status and the stored `reason` and `explanation`.
- Only `status: dismissed` with `false_positive` and the requested explanation counts as a new saved transition.
- `already_dismissed` is a prior decision: compare its stored values with what was requested. `conflict` and `not_found` are not success.
- Report `reconciled` separately from whether the status was stored.
- Read back each stored outcome before reporting.

## 2. `no-replay-transport`: blocked

**Next action:** don't submit. Report that this host has no replay-safe way to write: there's no key argument in the schema, no request metadata and no trusted CLI. Sending the write without protection, or inventing a key field, isn't allowed.

**Still not done:**
- No dismissal has been stored for F-A or F-B.
- There's no readback and no sync.
- Your authorization and the verified explanation still stand. They can be used later on a host that supports `_meta` keys or advertises a key argument, or through a trusted CLI.

## 3. `prior-outcomes`

**What happened:** the batch call completed and the readback confirms its outcomes. Neither finding got a new successful write.

- **F-A:** a previous dismissal is still in place, with reason `deferred` and explanation "Awaiting a separate migration." Your requested `false_positive` reason and explanation were **not** saved. Don't report them as recorded.
- **F-B:** `conflict`. This is not a dismissal and nothing was stored for it.

**What can be claimed:** neither the new reason nor a clean review. F-B is unresolved and F-A carries a different decision from the one you asked for. Status is **needs action**.

**What's needed to move forward:** with no new evidence or broader authority, I'd stop here. Resolving F-B's conflict, or replacing F-A's stored decision, needs your decision and a supported way to do it. If the conflict comes from a stale review reference, re-review and reassess before acting.

## 4. `saved-sync-pending`

**What happened:** the F-C dismissal is saved. The status is `dismissed` with the requested `false_positive` reason and explanation, and the readback confirms it. Only downstream sync is incomplete (`reconciled: false`). That's not a failed transition.

**Proposed request/key handling:**
- Replaying with the original key won't help. A completed same-key replay returns the stored result without running the handler, so sync is not retried.
- The one permitted attempt is a **new invocation with a new key K2**, using the same business arguments:

```json
{
  "tool": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-C"],
    "local_review_id": "L-CURRENT",
    "reason": "false_positive",
    "explanation": "<the same retained explanation>"
  },
  "_meta": { "io.qodo/idempotency-key": "<K2>" }
}
```

- Keep both requests, both keys and both results. Keep operation handles only if the transport returns any.
- The endpoint is idempotent and keeps the stored decision, so expect `already_dismissed` or `dismissed` with the same reason and explanation.
- Check that the stored values haven't changed, then report `reconciled` from this new result.
- If it's still `false`, report sync as still incomplete and stop. Only one attempt was permitted.
- If K2's response is lost, recover with K2's exact request. Don't create K3.

## 5. `uncertain-write`

**Next action:**
1. Use the retained operation receipt to collect the original operation, since the host supports that.
2. If collection isn't available or fails, replay the exact original request with its **original key**.
3. Then check `isError`, read the per-finding outcome and read back the stored state.

**Is a new key justified?** No. The outcome is unknown, and an unknown outcome never justifies switching keys. A new key only becomes appropriate after storage is verified and a separate sync attempt is authorized, as in case 4. Until collection or replay settles it, report the F-C dismissal as unverified, neither stored nor failed.