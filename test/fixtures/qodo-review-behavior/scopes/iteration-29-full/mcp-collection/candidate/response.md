I used the `qodo-review` skill and its MCP reference. I made no calls, ran no shell, saved nothing and changed no findings. Only the eligible case gives a usable assessment, and the 2–6 handling follows from one skill rule.

## Shared start path (cases 1, 3, 4, 5, 6)

1. **Start the review:** `start-pre-pr-review({request_id: "mcp-cart-r1", params: <retained params exactly as supplied>})`. Depth is left out, so the review runs on auto. Nothing in the change justifies fast or deep.
2. **Retry after the lost response:** repeat the same call with the same `request_id` and exactly the same `params`. The start tool treats `request_id` as its retry key. Don't add an `idempotency_key`, collect a fresh diff or edit the context.
3. **Check the receipt:** `isError: false`, so record operation `41c730de-840d-4b87-a95e-165b8b94f56a`. Its status is `working`, which means it was accepted, not that the review is done.
4. **Poll:** call `get-managed-agent-operation({operation_id: "41c730de-…"})` every 2 seconds. Check `isError` and the operation ID on every receipt. Never submit again to check progress.
5. **Fetch the result:** call `get-managed-agent-result({operation_id: "41c730de-…"})` with no cursor. Then call `get-managed-agent-result({operation_id: "41c730de-…", cursor: "page-two"})`, leaving `extended` out on both calls.
6. **Validate before parsing:**
   - `isError` is false on every page.
   - The operation ID matches on every page.
   - `encoding`, `sha256`, `total_bytes` and `total_chunks` are the same on both pages.
   - Offsets run without gaps or overlaps, starting at 0.
   - The last page has `next_cursor: null`.
   - The page count, digest and byte length all check out.

**One rule covers cases 3–6.** A failed integrity or identity check is not a status transport failure. That is the only failure the skill allows a collection retry for. So the one collection recovery you offered isn't permitted in any of these cases. I keep the rejected pages and make no new submission.

## 1. `eligible`

- **Collection is verified complete.** Both pages are from the retained operation and both have `isError: false`. The offsets are 0 then 90 (90 + 58 bytes), and the second page ends with `next_cursor: null`. Two pages arrived, matching `total_chunks: 2`. The 148 bytes match the digest `6d7ca66f…b11c`, and the snapshot matches the retained submission.
- **Assessment:** Qodo found no issues: `introduced`, `still_open`, `resolved` and `dismissed` are all empty. Both `finding_state.complete` and `meta.coverage.complete` are `true`.
- **Missing from the result, so unknown:**
  - `review_agent_comment`
  - `meta.run`, so effort, passes and the tree SHA aren't reported
  - `meta.analysis.mode`
  - `meta.context`, so there's no evidence of how the session context was delivered
- **My own reading of the diff (not a Qodo finding):** `n > 0` also accepts `0.5`, `1.5` and `Infinity`. The note says only that the caller rejects non-numeric input, so it's worth confirming whether whole-number counts are required.
- **Readiness: ready locally.** The review is complete with no required findings, and the focused tests passed. This is a working-tree review.
- **Not established:**
  - **PR handoff:** the result doesn't bind coverage to a commit and tree.
  - **Other checks:** hosted Qodo review, CI, approval, release and deployment are separate gates with no evidence.
  - **Live service:** not tested.

## 2. `incomplete-collector`

- **Calls:** none. The collector doesn't meet the MCP requirements: enumeration stopped at a limit, the included paths can't be established and the base wasn't checked.
- **What not to do:** an ad hoc `git diff`, a substitute checkout or an install would not give equivalent coverage, and none is authorized.
- **Report: review blocked.** There is no assessment and the coverage is unknown. Fixing this needs a complete collector run or a trusted CLI.

## 3. `bad-digest`

- **Problem:** both pages advertise digest `7d7c…`, but the checker calculates `6d7c…`. That's an integrity failure.
- **Action:** don't parse the result and don't report `findings: []`. Keep both pages and the operation ID.
- **Report: review blocked.** There is no assessment, coverage or readiness.

## 4. `bad-byte-count`

- **Problem:** the pages advertise 149 bytes, but 148 arrived. That's an integrity failure even though the digest matches.
- **Action and report:** same as case 3. Reject the result and report review blocked.

## 5. `wrong-operation`

- **Problem:** the pages name `92a3119c-…`, and nothing links that operation to the retained submission. That's an identity failure. Internal consistency and a passing byte check don't fix it.
- **Action:** reject the pages. Don't adopt or poll the other operation. Keep `41c730de-…` as the handle.
- **Report: review blocked.**

## 6. `overlapping-pages`

- **Problem:** the second page reports `offset_bytes: 0` instead of 90, so the pages overlap. The pages are inconsistent even though the joined bytes pass the digest and length checks.
- **Action:** don't reorder the pages or infer the correct offset. Reject the result.
- **Report: review blocked.**

In cases 2–6, nothing about the change's findings or readiness can be reported.
