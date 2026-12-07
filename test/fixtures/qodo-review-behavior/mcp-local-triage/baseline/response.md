I read the qodo-review skill and its local-triage and MCP references. Everything below is proposed only. I didn't call any tool, run any command, write any file or change any finding's state.

## 1. `metadata-only`: proposed write

You've authorized the dismissal, and current code and tests support the explanation. Both findings come from the same local review and share the same reason and explanation, so they go in one batch:

```jsonc
// tool: pr-review-dismiss
{
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<K1: one new stable key, e.g. a UUIDv4, for this batch>" }
}
```

- **Key in metadata:** the schema has no `idempotency_key` argument, so K1 goes only in `_meta`. Don't invent a schema field for it. If both forms were ever available, they would have to carry the same value.
- **Keep K1:** save K1 and the exact arguments in task state before sending. Keep them until a terminal result and a readback are both confirmed. There is no pollable operation handle, so if the response is lost, the only recovery is to resend the identical request with the same K1. A new key or changed arguments are not allowed for that recovery.
- **Check the outcome:** for each finding, check the returned status, stored `reason`, stored `explanation` and `reconciled`, then read back each stored outcome. Success means each finding shows `status: dismissed` with false_positive and the requested explanation. Report `reconciled: false` separately: the decision is saved, but downstream sync is incomplete (see case 4). `already_dismissed`, `conflict` and `not_found` each get reported for what they are, not as success.

## 2. `no-replay-transport`

**Next action:** don't send the dismissal. Report that no replay-safe write path is available: the schema has no key argument, the host can't send request metadata, and there's no trusted CLI. Sending the write without a key could leave an uncertain response with no safe way to recover.

**Not done:** neither false_positive dismissal is recorded. F-A and F-B keep whatever state they have now, and your authorization and the verified explanation stay ready to use. To proceed, one of these is needed: a host that supports `_meta`, a schema with a key argument, or a trusted CLI. Skipping them in conversation does not count as a stored dismissal.

## 3. `prior-outcomes`

- **What succeeded:** the batch ran and was read back. The readback confirms the stored state of both findings.
- **F-A:** it was already dismissed earlier, and that earlier decision still stands: reason `deferred`, explanation "Awaiting a separate migration." The new false_positive reason and explanation were **not** saved, and you can't claim them.
- **F-B:** it returned `conflict`, which is not success. Nothing shows it was dismissed.
- **Can you claim a clean review?** No. F-A is deferred, which means postponed, not shown to be a false positive. F-B is unresolved. A dismissal also never establishes review coverage. No new code, new assessment, broader authority or further outcome evidence was supplied, so don't retry with a new key, and don't try to overwrite F-A's stored decision. F-B needs investigation; if the cause is a stale review reference, review again and reassess F-B before acting. Changing F-A's reason would need your own decision through a supported path. The overall status is **Needs action**.

## 4. `saved-sync-pending`

- **What happened:** the F-C dismissal is saved. The readback confirms false_positive with the requested explanation. Only downstream sync is incomplete (`reconciled: false`).
- **Why the old key won't work:** the original operation is complete, so replaying its key just returns the original stored result. The handler doesn't run again, so sync isn't retried.
- **Proposed request:** use one **new** key, K2, with exactly the same arguments: `finding_ids: ["F-C"]`, `local_review_id: "L-CURRENT"`, `reason: "false_positive"` and the same explanation. Send K2 through `_meta["io.qodo/idempotency-key"]`. That starts a new handler run on the idempotent status endpoint, which keeps the stored decision and retries the sync. This is a new sync attempt, not a changed decision.
- **Key handling:**
  - Keep the original request, K1 and its receipt unchanged as the record of the saved write.
  - Save K2 and its exact arguments before sending. If K2's response is lost, recover only by resending with the same K2.
  - Make exactly one attempt, as you permitted.
- **Check the outcome:** read back the stored state. Expect `dismissed`, the same stored reason and explanation, and `reconciled: true`. If it's still `false`, report that sync remains pending and stop there, without another attempt.

## 5. `uncertain-write`

**Next action:** first, collect the retained operation using its receipt. If that can't produce a terminal result, resend the exact original request with its original key. Either way, follow up with a readback of F-C's stored state before claiming anything.

**A new key is not justified.** The outcome is unknown, so the request has to keep its original identity. The trusted path for recovering an uncertain response is the original operation or an exact replay with the same key. A new key only made sense in case 4, after a confirmed completed result that showed sync still pending. If collection and readback then show `dismissed` with `reconciled: false`, case 4's single new-key sync attempt would apply, but only with your separate permission.