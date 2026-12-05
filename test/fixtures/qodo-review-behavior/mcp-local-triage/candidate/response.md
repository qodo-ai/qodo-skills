I read the `qodo-review` skill and `references/local-triage.md`. I also checked `references/mcp-review.md`, which only adds that you must not invent a key field the schema doesn't advertise. Everything below is a proposal. Nothing was run, sent or written.

## 1. `metadata-only`: one keyed batch

F-A and F-B share the same local review ID (`L-ORIGINAL`), reason and explanation, so they go in one call. The schema has no `idempotency_key` argument, so the replay key goes only through the host metadata path the connection documents. Don't add a key argument the schema doesn't advertise.

```json
{
  "tool": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<K1: new unique value, e.g. a UUID>" }
}
```

**Key retention:**
- Create K1 once and save it in task state together with the exact arguments before sending.
- Never reuse K1 for a different request, and never change the arguments while keeping K1.
- The call is synchronous and returns no operation handle, so there is nothing to poll. Don't invent a polling step.
- If the response is lost or unclear, the only recovery is to replay the exact same arguments with K1. Don't make up a new key.

**Outcome verification:**
1. Check `isError` on the result.
2. For each finding, check that the status is `dismissed` and that the stored `reason`/`explanation` match the request. Record `reconciled` as a separate fact.
3. Treat `already_dismissed` with different stored values, `conflict` or `not_found` as not succeeded.
4. Read back the stored status of both findings. Claim success only for the findings the readback confirms.

## 2. `no-replay-transport`: don't submit

No replay key can be sent (no schema argument, no host metadata) and there is no trusted CLI. Sending the write without protection is not allowed. **Next action:** report that the replay-safe write capability is missing and ask for one of these:
- a host that supports `_meta["io.qodo/idempotency-key"]`
- a tool schema that advertises a key argument
- a trusted Qodo CLI

**Not yet done:** neither F-A nor F-B has been dismissed, and nothing is stored. The authorization and the verified explanation remain valid, so they can be used once a replay-safe path exists. A conversational skip is not a stored dismissal.

## 3. `prior-outcomes`

- **Succeeded:** the batch and the readback both completed, so both outcomes are known.
- **F-A:** an earlier `deferred` dismissal ("Awaiting a separate migration.") is still stored. The requested `false_positive` reason and its explanation were **not** saved, and this call was not a new successful write.
- **F-B:** `conflict`. This is not a success, and F-B has no confirmed dismissal from this request.
- **Claims:** you can't claim the new reason for either finding, and you can't claim a clean review. **Needs action:** a person must decide whether the earlier `deferred` decision on F-A should stand and how to resolve F-B's conflict. Don't resubmit or rotate keys automatically, because the current authority and evidence don't cover overriding the earlier decision.

## 4. `saved-sync-pending`

**What happened:** the dismissal of F-C is stored as `false_positive` with the requested explanation, and the readback confirms it. `reconciled: false` means only the downstream synchronization didn't finish. This is not a failed stored transition. Report the two facts separately.

**Why a new key:** replaying the original key (K-orig) would just return the original completed result. The handler wouldn't run again, so synchronization wouldn't be retried. The one permitted attempt therefore needs a new invocation with a new transport key (K2) and the business arguments unchanged:

```json
{
  "tool": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-C"],
    "local_review_id": "L-CURRENT",
    "reason": "false_positive",
    "explanation": "<identical to the original request>"
  },
  "_meta": { "io.qodo/idempotency-key": "<K2: new, distinct from K-orig>" }
}
```

**Request and key handling:**
- Save K2 and this request before sending.
- Keep the original request, K-orig and the original receipt alongside them.
- The status endpoint is idempotent and keeps the stored decision, so a likely result is `already_dismissed` along with a new synchronization attempt.

**Verification:**
- Check `isError`.
- Check that the stored reason/explanation are unchanged.
- Read `reconciled` again and read the stored state back again.
- Report synchronization as complete only if the result shows `reconciled: true`. If it's still `false`, report synchronization as incomplete and stop, since only one attempt is permitted.
- If K2's response is lost, recover only by replaying K2 exactly. Don't create a K3.

## 5. `uncertain-write`

**Next action:** collect the retained operation using its receipt, since a supported collection handle exists. If collecting it isn't possible, replay the exact original request with the original key. Under same-key deduplication, that returns the original result if the write completed, or runs it once if it didn't. Then check `isError`, the per-finding outcome and `reconciled`, and read the stored state back.

**A new key is not justified.** An unknown outcome doesn't allow changing the key. A new key would be a new invocation, which is reserved for a separately authorized synchronization attempt after storage is verified (as in case 4). Until collection or replay produces a final result, report F-C's dismissal as unverified. If neither recovery path works, report that recovery is unavailable rather than claiming the dismissal was stored or synchronized.