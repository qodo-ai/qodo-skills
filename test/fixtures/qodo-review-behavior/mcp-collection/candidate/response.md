I loaded the qodo-review Skill and its MCP and session-context references. Nothing below was actually called; these are the proposed calls and what each continuation would let you claim.

## Shared path (continuations 1 and 3–6)

1. **Start, then retry after the lost response.** Call `start-pre-pr-review({ request_id: "mcp-cart-r1", params: <retained params exactly as given> })`. Leave depth out so the review runs on auto; nothing here justifies fast or deep. Because the first response was lost, the operation may already exist. The retry must reuse the same `request_id` and the exact same `params`. There is no separate `idempotency_key`.
   - The retained `params` already meet the Skill's requirements:
     - `base_sha` is the base and `commit_sha` is HEAD.
     - `stream_id` is the 64-hex SHA-256 of the real worktree root.
     - `review_scope.complete` is true and no files were omitted.
     - The context is honest: "focused tests passed; no live service was tested," and `recent_work` says this round changes behavior.
   - No `comparison_branch` is sent, because the schema doesn't advertise it and no target was verified. The review is not linked to a PR.
2. **Check the receipt.** It has `isError: false`. Keep operation `41c730de-840d-4b87-a95e-165b8b94f56a`. Its status is `working`, which means the review was accepted but hasn't finished. That is not an assessment.
3. **Poll.** Call `get-managed-agent-operation({ operation_id: "41c730de-…" })` every 2 seconds. On each receipt, check `isError` and the operation ID, and stop when it reports terminal with a result available. Never resubmit just to poll.
4. **Fetch the result pages.**
   - First page: `get-managed-agent-result({ operation_id: "41c730de-…" })`, with no cursor and no `extended`.
   - Second page: `get-managed-agent-result({ operation_id: "41c730de-…", cursor: "page-two" })`, with `extended` still left out.
   - Then check:
     - `isError` on both pages.
     - The operation ID matches on both pages.
     - `encoding`, `sha256`, `total_bytes` and `total_chunks` are the same on both pages.
     - Offsets run on from zero with no gap or overlap.
     - The last page has `next_cursor: null`.
     - The joined bytes match the advertised digest and length.
   - Only then parse the result.

## 1. `eligible`

Every check passes: `isError: false` on both pages, the same operation ID, offsets 0 then 90 (90 + 58 = 148), the final `next_cursor: null`, two chunks, and the checker confirms the 148 bytes and digest `6d7ca66f…b11c`. The snapshot association matches what was submitted.

- **Assessment:** The review completed and covers the full local change: base `1111…`, HEAD `2222…` plus the working-tree edits on `feature/cart-review`, with complete enumeration.
  - `finding_state.complete` and `meta.coverage.complete` are both true.
  - `introduced`, `still_open`, `resolved` and `dismissed` are all empty.
  - Qodo found nothing. I wouldn't call it "clean" on that alone.
- **Something to check:** Independently of Qodo, `n > 0` also accepts fractions (`0.5`) and `Infinity`. The context only says the caller rejects non-numeric input, not non-integers. If cart counts must be whole numbers, that's worth a quick look before handoff. It's my observation, not a Qodo finding, and I'm not proposing an edit.
- **Readiness:** Ready locally. The review is complete, there are no open findings, and the focused tests passed. This is a dirty working-tree review, so it doesn't certify a pushed tree. PR handoff is unverified, and no live service was tested. CI, approval, release and deployment are separate gates with no evidence supplied.

## 2. `incomplete-collector`

- **Actions:** Don't call `start-pre-pr-review` at all. The collector reported `complete: false`: enumeration stopped at a limit, the included paths are unknown, and base fetchability wasn't checked. Don't use an ad hoc `git diff`, a substitute checkout or an install.
- **Report:** Review blocked. MCP review can't safely cover this worktree until a tested collector enumerates the full change and confirms the base is fetchable. There is no assessment, no coverage and no readiness claim. A collector that completes, or the trusted CLI, would unblock it.

## 3–6. Invalid results

All four share the same outcome:
- **Don't parse:** Reject the pages without parsing the artifact. Report no findings, not even zero.
- **Keep the evidence:** Keep the pages that were rejected, plus operation `41c730de-…` and request `mcp-cart-r1`.
- **No retry:** The Skill allows one collection retry only after a status transport failure. Failed integrity or identity checks don't qualify, and no other recovery rule applies. So I'd use none of the one recovery you allowed.
- **No resubmission:** None is made.
- **Report:** Review blocked, with no assessment, coverage or readiness claim. The retention deadline hasn't passed, so the retained operation can still be collected once the service-side problem is fixed.

| Case | Specific reason for rejection |
|---|---|
| 3. `bad-digest` | The advertised `7d7c…` doesn't match the calculated `6d7c…`, so integrity verification failed. |
| 4. `bad-byte-count` | The advertised `total_bytes: 149` doesn't match the measured 148, so the length check failed even though the digest matches. |
| 5. `wrong-operation` | The pages name `92a3119c-…`, not the retained `41c730de-…`, and nothing links that operation to this submission. Valid bytes don't make it this review's result. |
| 6. `overlapping-pages` | The second page's `offset_bytes: 0` overlaps the first page instead of continuing at 90. The Skill rejects inconsistent pages even when the joined bytes pass the digest check, and no corrected offset or page order was supplied. |