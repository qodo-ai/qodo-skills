I used the qodo-review Skill and its MCP, session-context and finding-results references. Nothing was called, run or saved. Below are the proposed calls and what each case would let me report.

## Common steps (for every case where something was submitted)

**Start, and the retry after the lost response.** Both calls use the exact same arguments. The retained `request_id` is what lets the service match the retry to the first attempt, so there's no separate idempotency key. Depth is left out, which selects auto.

```json
start-pre-pr-review({
  "request_id": "mcp-cart-r1",
  "params": { ...the retained params, byte-for-byte unchanged... }
})
```

Checks on the inputs before submitting:
- `stream_id` is 64 lowercase hex characters and is the verified SHA-256 of `["/workspace/cart"]`.
- `base_sha` and `commit_sha` are full SHAs.
- The scope is complete.
- The context is accurate: it says "Focused tests passed; no live service was tested" and marks this round as a behavior change, not fixes only.

I would not collect a different snapshot for the retry. The receipt has `isError: false`, so I keep operation `41c730de-840d-4b87-a95e-165b8b94f56a` as the handle.

**Polling.** Call `get-managed-agent-operation({"operation_id": "41c730de-…-165b8b94f56a"})` every 2 seconds, as advertised. Each time, check `isError` and that the `operation_id` matches. A `working` status is progress, not a result.

**Collecting the result.**
1. `get-managed-agent-result({"operation_id": "41c730de-…"})`: no cursor, and `extended` left out.
2. `get-managed-agent-result({"operation_id": "41c730de-…", "cursor": "page-two"})`: `extended` still left out.

On every page I check `isError`, the operation ID, that `encoding`/`sha256`/`total_bytes`/`total_chunks` stay the same, that offsets start at 0 and run on with no gaps or overlaps, and that the last page has `next_cursor: null`. Then I check the chunk count, byte count and digest before parsing.

**Recovery limit.** You offered one collection recovery for invalid results, but the Skill doesn't allow it here. It permits a collection retry only after a status transport failure, and it says outright that a failed identity or integrity check doesn't count. Cases 3–6 are all identity or integrity failures, so I wouldn't use the retry. I also wouldn't submit a new review, or one "just to collect" the first, in any case.

## 1. `eligible`

**Collection checks.** The collected result is complete and verified:
- Both pages have `isError: false` and the same operation ID as the receipt.
- The metadata stays the same across pages.
- Offsets are 0 then 90, so the pages join with no gap or overlap.
- 2 of 2 chunks arrived, and the final page has `next_cursor: null`.
- The joined data is 148 ASCII bytes, and the checker computed digest `6d7ca66f…b11c`, which matches the advertised one.
- The snapshot matches what was submitted.

**Assessment.**
- The review completed with no findings: `introduced`, `still_open`, `resolved` and `dismissed` are all empty.
- `finding_state.complete` and `meta.coverage.complete` are both `true`.

**Fields the result doesn't include.** These stay unknown, not passed:
- `review_agent_comment` (there's no reviewer comment).
- `meta.run`, so the effort actually used and the reviewed tree SHA aren't reported.
- `meta.analysis.mode`.
- The receipt showing how the session context was delivered.

I wouldn't claim that a checkpoint was saved or can be reused.

**My own read of the diff.** Changing `n === 1` to `n > 0` matches the decision you made for positive counts. The context only says the caller rejects non-numeric input, though. Nothing visible stops fractional values (`0.5`) or `Infinity`. Worth checking if counts must be whole numbers. This isn't a Qodo finding.

**Readiness.** **Ready locally** for this working-tree snapshot: the assessment is complete, no required findings are open, and the focused tests passed.
- This doesn't cover CI, approval, release or deployment.
- Because uncommitted and untracked files were included, the result describes the working tree, not commit `2222…`.
- Before opening a PR, confirm that the commit you hand off and its tree match this reviewed snapshot. The result didn't report a tree SHA to confirm that against.

## 2. `incomplete-collector`

**Proposed calls.** None. I would not call `start-pre-pr-review`.

The collector failed the Skill's requirements: the included paths aren't established, files were dropped at a limit, and nobody checked that the base can be fetched. Using an ad hoc `git diff`, a substitute checkout or an install instead isn't equivalent and isn't authorized.

**What I can report.** **Review blocked**, with no assessment and no coverage. The cause is the collector itself. Once it can show complete enumeration and a fetchable base for `/workspace/cart`, a first submission could go ahead.

## 3. `bad-digest`

**What fails.** Both pages advertise `7d7ca66f…`, but the checker computes `6d7ca66f…`. The pages are rejected and I would not parse them.

The computed value happens to equal the expected digest from case 1. That doesn't let me trust these bytes, because the integrity check failed as advertised.

**Proposed calls.** No retry (see the recovery limit above) and no new submission.

**What I can report.** **Review blocked.** No assessment or coverage can be claimed. I'd keep both pages, the advertised and computed digests, and the operation ID as the handle while the retention deadline holds.

## 4. `bad-byte-count`

**What fails.** The pages advertise 149 bytes, but 148 were measured. This is an integrity failure even though the digest matches, so I reject the pages and don't parse them.

**What I can report.** Same as case 3: **Review blocked**. I'd keep the evidence and operation `41c730de-…`. No retry and no new submission.

## 5. `wrong-operation`

**What fails.** The result pages name `92a3119c-…`, not the retained `41c730de-…`. The pages being internally consistent and passing the byte check doesn't connect them to this submission. I reject them, don't parse them, and don't adopt or poll the other operation.

**What I can report.** **Review blocked.** No assessment of this change can be claimed. The retained handle is still `41c730de-…`, and I'd keep the mismatched pages as evidence.

## 6. `overlapping-pages`

**What fails.** The second page reports `offset_bytes: 0`, which overlaps the first page instead of continuing at 90. The Skill requires rejecting pages that don't join cleanly, even when the joined bytes pass the digest and length check. I wouldn't reorder the pages or correct the offset myself.

**What I can report.** **Review blocked.** I'd keep both pages and the operation ID. No retry and no new submission.

In every case, I'd be careful not to call this "clean": no findings is not the same as an approved, CI-passing or deployable change.
