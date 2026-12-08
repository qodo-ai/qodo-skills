I read the qodo-review Skill and its `local-triage.md` and `mcp-review.md` references. These are proposals only: I haven't run, sent or written anything.

## 1. `metadata-only`: proposed keyed dismissal

Both findings come from L-ORIGINAL and share the same reason and explanation, so one batch covers them. The schema has no `idempotency_key` argument, so the replay key goes only in the request metadata the connection documents. The guide says that path is the right one for a metadata-only server.

```json
{
  "tool": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<K1: new unique key, generated once>" }
}
```

**Keeping the key:**
- Generate K1 once and save it with the exact request before sending.
- If the response is lost or unclear, recover by resending this exact request with K1. Same-key replay is the only recovery the connection supports.
- Don't change the arguments or create a new key for recovery.
- Don't poll: the call returns its result directly and gives no operation handle.

**Checking the outcome:**
- Check `isError`.
- Check each finding's outcome. A new `dismissed` counts as success. `already_dismissed` means an earlier decision exists: compare its stored reason and explanation with this request. `conflict` and `not_found` are failures.
- Report the stored `reason` and `explanation` returned for each finding.
- Report `reconciled` separately from whether the status was saved.
- Read back both findings' stored state before saying anything was saved.

## 2. `no-replay-transport`: blocked

The next step is to report a blocker, not to send anything. There's no replay-key argument, no metadata path and no trusted CLI, so the write can't be protected against duplicates. The guide forbids sending an unprotected write.

**Still not done:** neither F-A nor F-B has been dismissed. Your approval and the code and test evidence still stand; they just haven't been used.

**What would unblock it:** a host that can send `_meta["io.qodo/idempotency-key"]`, a schema that adds a replay-key argument, or a trusted Qodo CLI. Installing a CLI would need its own approval and a checksum-pinned installer from Qodo or your organization.

## 3. `prior-outcomes`

**What succeeded:** the protected batch ran, and the readback confirms both outcomes. That's all. No new status was saved.

- **F-A:** an earlier dismissal is still in place, with reason `deferred` and explanation "Awaiting a separate migration." The requested `false_positive` reason and the new explanation were **not** saved. Don't report F-A as dismissed as a false positive.
- **F-B:** `conflict` is a failure. F-B has no stored dismissal from this request.

**Claims you can't make:** neither the new reason nor a clean review. Dismissals also don't establish review coverage.

Without new code, a new assessment, more authority or more evidence, there's no basis for another attempt. Overwriting F-A's earlier decision would need separate authority and a supported path. Fixing F-B's conflict would need investigation, and if the review reference is stale, a fresh review and reassessment.

## 4. `saved-sync-pending`

**What happened:** the dismissal was saved. The `false_positive` decision for F-C is stored with the requested reason and explanation, and the readback confirms it.

**What's incomplete:** only the downstream sync (`reconciled: false`). This isn't a failed status change.

Resending with the original key wouldn't help. The connection would just return the original completed result, with `reconciled: false`, and would never call the handler. So the one sync attempt you allowed needs a new call with a new key:

```json
{
  "tool": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-C"],
    "local_review_id": "L-CURRENT",
    "reason": "false_positive",
    "explanation": "<the identical originally requested and stored explanation>"
  },
  "_meta": { "io.qodo/idempotency-key": "<K2: new key, different from K1>" }
}
```

- Keep the original request, K1 and its receipt. Save K2 and this request before sending, then keep the new result.
- The status endpoint is idempotent, so it should keep the stored decision and only retry the sync. Expect `already_dismissed` with the same stored values.
- Check that the stored reason and explanation still match.
- Report `reconciled` from this new result only.
- If it's still `false`, stop. Your permission covered one attempt, so report the sync as incomplete.
- If this call's response is lost, recover it with K2 only. Don't make a third key.

## 5. `uncertain-write`

**Next step:** you kept the operation receipt and the host can collect it, so collect the original operation first. If collection isn't possible, resend the exact original request with the original key. Either way, you get the original invocation's result rather than a new write.

**New key? No.** The outcome is unknown, and that doesn't justify a new key. A new key could start a second write, and since the first outcome isn't known, it couldn't be a properly authorized sync retry either. A new key would only be justified later, as in case 4, after storage is confirmed and a separate sync attempt is approved.

Once you have a final result, check it the same way as case 1: `isError`, the outcome, the stored reason and explanation, `reconciled`, then a readback. If collection and replay both fail, report the outcome as unknown and recovery as unavailable. Don't claim anything was saved or synced.