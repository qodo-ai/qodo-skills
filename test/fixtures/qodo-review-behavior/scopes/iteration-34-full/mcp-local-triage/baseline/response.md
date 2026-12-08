I read the qodo-review Skill plus `references/local-triage.md` and `references/mcp-review.md`. Everything below is a proposal: I haven't run, called or written anything.

## 1. `metadata-only`: send the key in request metadata

The schema has no `idempotency_key` argument, so the replay key goes only in the host's documented `_meta` field. I would not add an argument the schema doesn't list.

**Proposed request** (one batch, because both findings share the same local review, reason and explanation):

```json
{
  "tool": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<K1: one stable key, e.g. a UUID, generated once for this batch>" }
}
```

- `L-ORIGINAL` is the actual local-review ID from the completed result. It isn't a run ID or a PR URL.

**Keeping the key:**
- Store K1 together with the exact arguments before sending.
- There's no pollable handle, so if the response is lost, the only recovery is to replay those same arguments with the same `_meta` key.
- Never change any argument under K1, and never send this batch under a new key while the outcome is uncertain.
- Keep K1 until a final result and a readback both confirm the outcome.

**Checking the outcome:** for each finding, check the returned status, the stored `reason` and `explanation`, and `reconciled`, then read back the stored state.
- **Success:** `status: dismissed` with `false_positive` and the requested explanation stored.
- **Saved, sync pending:** the same, but with `reconciled: false`.
- **Not new successes:** `already_dismissed` with different stored values, `conflict` and `not_found`.

## 2. `no-replay-transport`: don't send the write

There's no `idempotency_key` argument, no host metadata and no trusted CLI. That means there is no replay-safe way to make this write, and the Skill forbids sending an unprotected one, even with your explicit authorization.

**Next action:** report that a replay-safe write isn't available here. It becomes possible once one of these exists:
- a host that can send `_meta["io.qodo/idempotency-key"]`,
- a server schema that has an `idempotency_key` argument, or
- a trusted Qodo CLI.

**Still not done:** no dismissal is stored for F-A or F-B, and both stay open in Qodo's stored state. Your assessment and the evidence (caller guard plus tests) still stand, and the authorized request is ready to send once one of the above exists. Saying "we'd skip these" in conversation doesn't count as a stored dismissal.

## 3. `prior-outcomes`: no new write succeeded

**What succeeded:** only the readback, which confirms the outcomes below. No requested change was saved.

**What did not succeed:**
- **F-A:** a dismissal made earlier is still in place, with reason `deferred` and explanation "Awaiting a separate migration." The new `false_positive` reason and explanation were not saved, so I can't report them as stored. F-A is also stored as postponed work, not as an incorrect finding.
- **F-B:** `conflict` is not a success. F-B has no stored dismissal from this request.

**What can't be claimed:** neither the requested reason nor a clean review. A dismissal never establishes review coverage, and nothing here provides the further evidence that would be needed.

**Next steps:**
- Report both results as they are and mark the status as needs action.
- Replaying the batch would just return the same results.
- Replacing F-A's stored decision would need a capability and authority we don't have.
- F-B's conflict needs investigating. If it comes from a stale review reference, the Skill says to review again and reassess F-B before acting on the new result.

## 4. `saved-sync-pending`: the decision is saved, sync isn't

**What happened:** F-C's `false_positive` dismissal is saved. The readback confirms the requested reason and explanation are stored. Only downstream synchronization is incomplete (`reconciled: false`).

**Key handling:**
- Replaying the original key won't help. Its operation is complete, so the transport would return the stored `reconciled: false` result without running the handler again.
- A new sync attempt therefore needs one new key, K2. This is justified because the original operation is confirmed complete and you permitted exactly one more handler invocation.
- The business arguments stay exactly the same:

```json
{
  "tool": "pr-review-dismiss",
  "arguments": {
    "finding_ids": ["F-C"],
    "local_review_id": "L-CURRENT",
    "reason": "false_positive",
    "explanation": "<the same stored explanation, unchanged>"
  },
  "_meta": { "io.qodo/idempotency-key": "<K2: new, generated once>" }
}
```

- Store K2 and its request before sending, and keep the original request, key and receipt separately.
- If K2's response is lost, replay K2 exactly. Don't create a K3.

**What to expect and check:**
- The endpoint keeps stored decisions, so it will probably return `already_dismissed` with the same stored values. That confirms the decision was kept; it isn't a new write.
- The thing to check is `reconciled`, followed by a readback showing the decision unchanged.
- If it's still `false`, stop. Report "saved, sync pending" and make no further attempts.

## 5. `uncertain-write`: collect the original operation

**Next action:** use the retained receipt to collect the original operation.
- If collection itself fails in transport, the Skill allows one retry after the returned delay (otherwise 15 seconds).
- If collection isn't possible, replay the exact original request with the original key. Deduplication then returns the original result instead of running the write again.
- Once there's a final result, read back the stored state and judge it as in case 1.

**A new key isn't justified.** The original may still be running or may already have finished. A new key would start a separate handler invocation and lose the link to the original request. A new key is only acceptable as in case 4: after the original is confirmed complete and a further invocation is deliberately authorized.