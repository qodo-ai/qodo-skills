I loaded the `qodo-review` Skill and read its MCP, session-context and finding-results references. Nothing below was called, run or saved. These are proposed calls and conclusions only.

## Shared steps (before the scenarios split)

**1. Check the collector.** The collector meets the MCP requirements. It used the real worktree with the standard exclusions, reported no omitted files, finished enumeration and found the exact base fetchable. `stream_id` is a 64-character lowercase SHA-256 of `["/workspace/cart"]`. The session context is honest: it says who made the decision, that "focused tests passed" (not all tests), that no live service was tested, and that this round changes behaviour.

**2. Start, then retry after the lost response.** The retry reuses the same request ID and exactly the same arguments. There is no depth field, so the review runs at auto, and there is no invented `idempotency_key`:
```
start-pre-pr-review({ request_id: "mcp-cart-r1", params: <retained params, unchanged> })
```
The retry was only to recover an uncertain admission. It does not count as a new assessment. Keep `41c730de-840d-4b87-a95e-165b8b94f56a` together with the base, HEAD, scope and context.

**3. Poll every 2 seconds, within the retention deadline.** A `working` receipt only means the review is running, not that it has a result:
```
get-managed-agent-operation({ operation_id: "41c730de-840d-4b87-a95e-165b8b94f56a" })
```

**4. Fetch every result page, with `extended` left out on both calls:**
```
get-managed-agent-result({ operation_id: "41c730de-…" })
get-managed-agent-result({ operation_id: "41c730de-…", cursor: "page-two" })
```
Before reading the artifact, check each page's `isError` and operation ID, check that the offsets follow on from each other, and confirm the joined bytes match the advertised byte count and digest.

## 1. `eligible`
All checks pass:
- The operation ID matches on both pages.
- The offsets run 0 → 90, and the chunks are 90 + 58 = 148 bytes, matching `total_bytes`.
- The checker confirms the digest.
- The result matches the snapshot that was submitted.

**What can be reported:** Qodo's review of `feature/cart-review` at `2222…` against `1111…` finished with no findings: `introduced`, `still_open`, `resolved` and `dismissed` are all empty. Both `finding_state.complete` and `meta.coverage.complete` are `true`.

The result has no `review_agent_comment`, `meta.run`, `meta.analysis` or context-delivery receipt. So effort used, analysis mode, how much context the reviewer received, and whether results were stored are all **unknown**. I would not call the change "clean" on the basis of zero findings alone.

**Readiness:** "Ready locally" for this exact snapshot. The assessment is complete, no required findings are open, and the relevant checks passed, although only focused tests ran and no live service was tested. CI, approval, PR or hosted review, release and deployment are separate gates with no evidence here.

**One question (my own, not from Qodo):** the context says the caller rejects non-numeric input. `n > 0` would still accept values like `1.5` or `Infinity`. If cart counts must be whole numbers, please confirm the caller enforces that.

## 2. `incomplete-collector`
**No calls.** Enumeration stopped at a limit, the included paths can't be established, and base fetchability wasn't checked. So no safe MCP review of the complete local change is possible. An ad hoc `git diff`, a substitute checkout or an installation are all ruled out.

**What can be reported:** "Review blocked: the collector couldn't establish complete local coverage or a fetchable base." Nothing was submitted, so there is no operation ID to recover. No assessment, coverage or readiness can be claimed. To unblock, the collector needs to finish enumeration and check the base, or a trusted CLI path is needed.

## 3. `bad-digest`
The advertised digest (`7d7c…`) doesn't match the calculated one (`6d7c…`), so I would not read the artifact.

**Recovery:** one recollection while within the retention deadline. That means re-fetching both pages of `41c730de-…` from the first page, with no cursor and `extended` still left out. This only reads the existing result; it is not a new review. If the recollected pages pass every check, report as in scenario 1.

**If the mismatch persists:** "Review blocked: the result failed its integrity check." Keep the operation ID as the recovery handle. Report no findings, coverage or readiness, and don't start a new review.

## 4. `bad-byte-count`
The advertised 149 bytes doesn't match the measured 148. A matching digest doesn't cancel out a wrong byte count, so I would not read the artifact. Recovery and the fallback report are the same as in scenario 3.

## 5. `wrong-operation`
Both pages name `92a3119c-…`, and nothing ties that operation to the submitted review. Bytes that pass every check don't make a result belong to this review. So I would neither read it nor adopt `92a3…` as the result.

**Recovery:** one recollection of `41c730de-…`. If the pages still name another operation, report "Review blocked: the result can't be tied to this review," keep `41c730de-…`, and make no claims about findings, coverage or readiness.

## 6. `overlapping-pages`
Page 2 says it starts at byte 0, but page 1 already covers bytes 0–89. The pages contradict each other, and the digest passing doesn't fix that. I would not reorder the pages, correct the offset, or read the artifact.

**Recovery:** one recollection of `41c730de-…`. If the offsets still conflict, report "Review blocked: the result pages are inconsistent," keep the operation ID, and claim no findings, coverage or readiness.

In every invalid scenario, a new review submission is off the table. It isn't authorized, and the Skill forbids submitting again just to collect the first result.