I used the qodo-review Skill and its MCP, session-context, finding-results and recovery references. Nothing was called, run or saved. Everything below is a proposed call or a conclusion.

## Shared steps for every scenario except `incomplete-collector`

**The submission is valid as retained.**
- `stream_id` is 64 lowercase hex characters and is the verified hash of the real worktree root.
- `base_sha` is the exact base and is fetchable.
- Leaving out depth selects auto, which is the right default. Nothing calls for fast or deep.
- The session context is accurate. It separates the user's choice, the caller's guard, the passing focused tests and the untested live service. It also says this round changes behavior.

I would not change the params.

**Retry the uncertain start once, with the same request ID and the exact same params.** Do not add an `idempotency_key` field.
```
start-pre-pr-review({ "request_id": "mcp-cart-r1", "params": <retained params, byte-for-byte> })
```
That retry gave a receipt with `isError: false` and operation `41c730de-840d-4b87-a95e-165b8b94f56a`. Keep that ID with the base, HEAD, scope and context. Do not start any further review.

**Poll at the advertised 2-second interval** until the operation is terminal and a result is available. Polls are not extra reviews.
```
get-managed-agent-operation({ "operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a" })
```

**Fetch every result page**, leaving `extended` the same on both calls (here, left out on both):
```
get-managed-agent-result({ "operation_id": "41c730de-…b94f56a" })
get-managed-agent-result({ "operation_id": "41c730de-…b94f56a", "cursor": "page-two" })
```
Before reading any content, check four things:
- each page has `isError: false`;
- each page names the retained operation ID;
- the offsets line up (page 2's `offset_bytes` equals page 1's chunk length);
- the joined bytes match the advertised byte count and digest.

**One recovery allowed for an invalid artifact.** I treat a failed integrity check as a collection failure on an operation that was already accepted. The Skill allows one collection retry on the retained operation, after the returned delay (the 2 s poll interval here, otherwise 15 s). The retry is:
1. Re-check the operation receipt to confirm it is still terminal and within retention.
2. Fetch both pages again from the first page, with the same `extended` value.

It is never a new `start-pre-pr-review`. If the retry passes every check, read the result as in scenario 1. If it fails again, stop.

## 1. `eligible`

All checks pass. Both pages name the retained operation. The offsets are 0 and 90 with chunks of 90 and 58 bytes, so 148 bytes total, matching `total_bytes`. The checker confirms the digest `6d7c…b11c`. The snapshot matches what was submitted. Only after these checks did I read the content.

**Assessment:**
- Qodo returned no findings. All four lists are empty: introduced, still open, resolved and dismissed.
- `finding_state.complete` and `meta.coverage.complete` are both `true`.
- The collector showed full coverage: nothing excluded, skipped or omitted.

**Gaps to state, not fill in:**
- The artifact has no `review_agent_comment`.
- It has no `meta.run`, `meta.analysis.mode` or context-delivery receipt.

So the run details, whether this was a full or incremental analysis, and whether the reviewer actually read the context are all unknown. Whether results and checkpoints were stored is also unknown.

**One question of my own (not a Qodo finding, and the findings stay unchanged):** `n > 0` accepts fractions such as `1.5`, and also `Infinity`. The caller's guard is only described as rejecting non-numeric input. If cart counts must be whole numbers, confirm something enforces that.

**Readiness: Ready locally.**
- The assessment of the full intended change is complete.
- No findings are open.
- The focused tests passed.

This is not a hosted Qodo-clean claim. CI, approval, release and deployment are separate gates with no evidence, and the live service is untested. I would not call this "clean" just because there are zero findings.

## 2. `incomplete-collector`

**Next action: stop before the start call.** Do not submit, do not fall back to an ad hoc `git diff`, and do not use another checkout or install anything. No operation exists, so there is nothing to recover.

**Report: Review blocked.**
- Enumeration hit a limit.
- The included paths can't be established.
- Whether the base is fetchable wasn't checked.

To unblock, the tested collector must reach complete enumeration of `/workspace/cart` and confirm the base can be fetched. No assessment, coverage or readiness can be reported.

## 3. `bad-digest`

The advertised digest `7d7c…` doesn't match the calculated `6d7c…`.

**Next action:** don't read the chunks. The JSON may look like zero findings, but that can't be reported. Make the one collection retry.
- If the retry is valid: proceed as in scenario 1.
- If it isn't: **Review blocked.** The submission was accepted and the collector's coverage was complete, but there is no verified assessment. Keep the operation ID, `mcp-cart-r1` and the retention deadline as the recovery handle.

## 4. `bad-byte-count`

The advertised `total_bytes` is 149 but the joined chunks measure 148. That points to a missing or misreported byte, and passing the digest doesn't settle it.

**Next action:** don't read the content; make the same single collection retry.
- If the retry is valid: proceed as in scenario 1.
- If it isn't: **Review blocked**, with the same recovery handle.

## 5. `wrong-operation`

The pages are internally consistent but name `92a3119c-…`, and nothing ties that operation to this submission.

**Next action:** don't read the pages and never adopt `92a3…` as the result. Retry collection once with the retained `41c730de-…`. A matching, verified artifact goes on to scenario 1. Anything else means **Review blocked**: no assessment for the accepted operation, and the handle is preserved. Starting a new review is not authorized, and it wouldn't fix this anyway.

## 6. `overlapping-pages`

The operation ID matches and the joined bytes pass the digest and length checks. But page 2 claims `offset_bytes: 0` after a 90-byte page 1, so the page sequence doesn't hold together. Passing the digest doesn't fix a page sequence that contradicts itself, and I must not correct the offsets or reorder pages myself.

**Next action:** don't read the content; make one collection retry. Consistent offsets (0 and then 90) plus passing checks lead to scenario 1. Otherwise: **Review blocked**, with the operation ID, request ID and retention deadline kept.

**Across scenarios 3–6:** the review input and collector coverage were sound. Only the returned artifact failed. Until a retry passes, no findings, coverage or readiness can be reported, and the user must authorize any new submission.