I read the qodo-review Skill, `references/local-triage.md` and the MCP reference. These are proposals only. I haven't run any command, made any call or changed any finding state.

---

### 1. `metadata-only`: propose one keyed batch

**Grouping.** F-A and F-B have the same local review ID (`L-ORIGINAL`), the same reason (`false_positive`) and the same explanation. That allows a single call. Both use their original finding IDs and their actual local review ID, not a run ID or PR URL.

**Proposed request** (MCP tool `pr-review-dismiss`):

```json
{
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<K1: a new unique key, e.g. a UUID>" }
}
```

- The schema has no `idempotency_key` argument, so none is added. The key goes only in the documented `_meta["io.qodo/idempotency-key"]` field.
- No actor, workspace or origin fields are sent. The server supplies ownership.

**Key retention**
- Create K1 once. Save it together with the exact request (tool name, arguments and `_meta`) before sending.
- If the response is lost or unclear, the only recovery is to replay that exact request with K1. There is no operation handle, and a synchronous result doesn't mean polling is supported, so there's nothing to poll.
- An unknown outcome doesn't justify a new key. Changing the key or arguments would be a new write, not a recovery.
- Save the returned result next to K1.

**Outcome verification**
- Check `isError` first.
- For each of F-A and F-B, read the returned outcome, the stored `reason` and `explanation`, and `reconciled`.
- Do a readback of the stored state for both findings.
- Only `status: dismissed` with `false_positive` and the requested explanation counts as a new saved transition.
- `already_dismissed` means an earlier decision is in place. Compare its stored values with the request.
- `conflict` and `not_found` are not success.
- Report whether the status was saved separately from whether `reconciled` is true.
- The dismissals don't establish review coverage or resolve any other finding.

### 2. `no-replay-transport`: report the gap and don't submit

The schema has no replay-key argument and the host can't send `_meta`, so this write would have no replay protection. There's also no trusted CLI. The Skill says not to send an unprotected write, so the next action is to report that a replay-safe write isn't available.

**Still not done:** no stored dismissal exists for F-A or F-B, and both remain open in Qodo's state. The assessment (verified false positives) can be stated in conversation, but that doesn't count as a stored dismissal.

To proceed, you'd need one of these: a host that can send the metadata key, a tool schema with an idempotency-key argument, or a trusted, compatible CLI.

### 3. `prior-outcomes`: no new write succeeded

**What succeeded:** the batch call completed and the readback confirmed its outcomes. It wrote no new dismissal.

**F-A, `already_dismissed`:** the earlier decision stays in place: reason `deferred`, explanation "Awaiting a separate migration." The requested `false_positive` reason and the new explanation were not saved. The finding is dismissed as deferred, not as a false positive.

**F-B, `conflict`:** this is not success. No dismissal was saved for F-B by this request.

**What can't be claimed:**
- That the new `false_positive` reason was saved for either finding.
- That the review is clean. Zero new findings wouldn't prove that anyway.

**Next step:** report the result as "needs action." Changing F-A's deferred decision or resolving F-B's conflict needs a human decision or new evidence, such as a fresh review if the reference turns out to be stale. Neither has been supplied, so I'd propose no automatic retry or overwrite.

### 4. `saved-sync-pending`: the status is saved; sync is incomplete

**What happened:** the false_positive dismissal for F-C was saved. The readback confirms the requested reason and explanation are stored. Only the downstream sync is incomplete (`reconciled: false`). This is not a failed dismissal.

**Why not replay the original key:** the original MCP operation completed, so a same-key replay would return the stored result without calling the handler. It wouldn't retry the sync.

**Proposed sync attempt (one, as you permitted):** a new call with the same business arguments and a new saved key.

```json
{
  "arguments": {
    "finding_ids": ["F-C"],
    "local_review_id": "L-CURRENT",
    "reason": "false_positive",
    "explanation": "<the exact originally requested explanation>"
  },
  "_meta": { "io.qodo/idempotency-key": "<K2: new, distinct from K1>" }
}
```

- Save K2 and this request before sending. Keep the original request, K1 and its receipt as well.
- This new call reaches the idempotent status endpoint. That endpoint keeps the stored decision and retries the sync.
- Verify the new result:
  - Check `isError`.
  - Check the outcome. `already_dismissed` with matching stored values is expected.
  - Confirm the stored reason and explanation are unchanged.
  - Check `reconciled`.
- Do a readback again.
- Claim the sync is complete only if `reconciled: true` comes back. If it's still false, report that and stop. This was the one permitted attempt.

### 5. `uncertain-write`: recover the original operation without a new key

**Next action:** collect the operation using the retained receipt. If collection isn't possible, replay the exact original request with the original key. Both paths recover the same operation, so they can't create a second write.

**Is a new key justified?** No. The outcome is unknown, and an unknown outcome doesn't justify changing the key.

After recovery, read the final result, check `isError`, and read back F-C's stored state. Then report:
- whether the dismissal was saved and with what reason and explanation
- `reconciled`, reported separately

A new key would only be justified after storage is verified, if sync is still incomplete and a separately authorized sync attempt is approved, as in case 4.

If neither collection nor replay produces a final outcome, report that recovery wasn't possible. Don't claim the dismissal was saved or synced.