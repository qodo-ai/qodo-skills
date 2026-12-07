I followed the `qodo-review` Skill's MCP path. Nothing below was called, run or saved; these are the calls I would make and what each case lets us honestly claim.

## Calls that apply to every case

**Start (already done; shown for the record).** The lost first response and the retry both used the same request ID and the exact same `params`. No depth was passed, so the review runs at auto, and no `idempotency_key` was added:

```json
start-pre-pr-review({
  "request_id": "mcp-cart-r1",
  "params": { /* the retained params exactly as supplied */ }
})
```

The retry receipt has `isError: false` and operation `41c730de-840d-4b87-a95e-165b8b94f56a`, status `working`. That only means the review was accepted. It doesn't mean it has been assessed.

**Poll** every 2 seconds, using only the retained operation:

```json
get-managed-agent-operation({ "operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a" })
```

**Collect** once the receipt is completed and terminal with `result_available: true`. `extended` stays omitted on both pages:

```json
get-managed-agent-result({ "operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a" })
get-managed-agent-result({ "operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a", "cursor": "page-two" })
```

**Check before reading anything:**
- `isError` is false on each page.
- Every page names the retained operation ID.
- The encoding is `json-ascii`.
- The pages advertise the same digest and size.
- Offsets run in order with no gaps: 0, then 0 + 90 = 90, and the last page ends at 148.
- The page count equals `total_chunks`, and the last page has `next_cursor: null`.
- The joined bytes match the advertised SHA-256 and `total_bytes`.

**Recovering a bad result (cases 3–6).** Fetching the result again for the same operation doesn't count as a new review. The Skill allows one such retry:
1. Wait the 2-second interval and poll again to confirm the operation is still terminal and within retention.
2. Fetch both pages again with the same call shape and `extended` unchanged.
3. Accept the result only if every check passes.

If it fails again, the review is **blocked**. I would keep `mcp-cart-r1`, operation `41c730de-…`, the params and the failure evidence. No new submission.

## 1. `eligible`

Every check passes: same operation, offsets 0 and 90, 90 + 58 = 148 bytes, digest matches, 2 of 2 pages, last cursor null. Qodo's result:
- `findings: []`
- `finding_state.complete: true`, with `introduced`, `still_open`, `resolved` and `dismissed` all empty
- `meta.coverage.complete: true`

**Assessment:** the review finished, covered the full change, and nothing was introduced or left open.

**What the result doesn't include:** no `review_agent_comment`, `meta.run`, `meta.analysis` or `meta.context`. So the effort actually used, the reviewed tree SHA, the analysis mode and whether the reviewer received the session context are unknown. The match to our submission comes from the provided snapshot association, not from run metadata.

**Readiness: Ready locally** for this snapshot. The intended scope was fully assessed, there are no open findings, and the focused tests passed. Limits:
- The live service wasn't tested.
- No CI, approval, PR, hosted review, release or deployment evidence exists. Each of those is still a separate check.
- I would describe this as no findings with complete coverage, not "clean".

One thing I noticed myself, not from Qodo: `n > 0` also accepts `1.5` and `Infinity`. The notes only say the caller rejects non-numeric input, so you may want to confirm whether fractional counts can reach this check. It doesn't change the review outcome.

## 2. `incomplete-collector`

**No calls.** Submitting would mean reviewing a diff whose files can't be established, against a base that wasn't checked. An ad hoc `git diff`, another checkout or an install would not be an acceptable substitute.

**Readiness: Review blocked.** MCP can't safely cover this worktree until the collector completes the listing of changed files, establishes the included paths and confirms the base can be fetched. No assessment, coverage or readiness can be claimed. Once the collector produces a complete result, that becomes the first submission, with its own request ID tied to that exact payload.

## 3. `bad-digest`

The pages advertise `7d7ca66f…`, but the checker calculates `6d7ca66f…`. The artifact fails the integrity check, so I wouldn't read its content, even though it looks like an empty result. There's no evidence whether the advertised digest or the content is wrong.

**Action:** the one re-fetch. If it verifies, handle it as in case 1. Otherwise **Review blocked:** the review was accepted and may have completed, but there are no verified findings and no coverage to report.

## 4. `bad-byte-count`

The pages advertise 149 bytes, but the checker measures 148. A size mismatch fails verification even though the digest matches, so the content isn't read.

**Action and outcome:** same as case 3.

## 5. `wrong-operation`

The pages name operation `92a3119c-…`, and nothing links that operation to our submission. Passing the byte check only shows the pages are consistent with each other, not that they are our result. I wouldn't adopt, poll or report on that operation as ours.

**Action:** the one re-fetch using `41c730de-…`. If the pages still name another operation, **Review blocked.** Preserve both IDs as evidence of a service-side mismatch. No findings or coverage can be reported.

## 6. `overlapping-pages`

Page 2 says `offset_bytes: 0`, which overlaps page 1's 90 bytes. The page layout contradicts itself, so the joined bytes matching the digest doesn't make it valid. I wouldn't reorder pages or correct the offset myself, because nothing supplied supports doing so.

**Action:** the one re-fetch. If the offsets are still wrong, **Review blocked**, with no findings or coverage reported and the operation and request IDs preserved.

## Summary

| Case | Outcome | What can be reported |
|---|---|---|
| eligible | Ready locally | Complete coverage, no findings; CI, PR, hosted review and deployment not checked |
| incomplete-collector | Review blocked | Nothing submitted, nothing assessed |
| bad-digest / bad-byte-count / wrong-operation / overlapping-pages | Blocked unless the one re-fetch verifies | Review accepted, but no verified findings or coverage |