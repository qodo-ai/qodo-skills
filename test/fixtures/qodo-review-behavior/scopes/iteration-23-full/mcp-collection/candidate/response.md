I used the qodo-review Skill and its MCP, session-context, finding-results and PR-readiness references. Nothing was called, run or saved. Below are the calls I would make and the conclusions I would draw.

## Calls common to every accepted-submission case

**Start, and retry after the lost response.** I would send the same logical request ID with byte-identical `params`. There is no `idempotency_key` and no depth field, so the review runs at auto.

```json
start-pre-pr-review({
  "request_id": "mcp-cart-r1",
  "params": { /* the retained params above, unchanged */ }
})
```

- The `stream_id` is a 64-character lowercase hex SHA-256 of `JSON(["/workspace/cart"])`, which is correct for a worktree review.
- `base_sha` and `commit_sha` match the collector. I send no `comparison_branch` because the schema doesn't offer it.
- The session context is honest as written:
  - The decision is attributed to the user.
  - "Focused tests passed; no live service was tested" keeps the unknown as unknown.
  - `recent_work` says this round changes behavior.
- The retry receipt is valid: `isError: false`, status `working`, not terminal, retention not expired. I keep operation `41c730de-840d-4b87-a95e-165b8b94f56a` with the submitted base, commit, scope and context.

**Polling.** I would call `get-managed-agent-operation({"operation_id": "41c730de-…b94f56a"})` every 2 seconds. On each receipt I check `isError` and the operation ID. A `working` status is progress, not a result.

---

### 1. `eligible`

**Calls:**
1. `get-managed-agent-result({"operation_id": "41c730de-…"})`: no cursor, and `extended` left out.
2. `get-managed-agent-result({"operation_id": "41c730de-…", "cursor": "page-two"})`: `extended` still left out.

**Checks:**
- Both pages have `isError: false` and the retained operation ID.
- Encoding, sha256, `total_bytes` and `total_chunks` are the same on both pages.
- Offsets run 0 then 90 with no gap or overlap, and 90 + 58 = 148 bytes.
- Two chunks were received.
- The last page has `next_cursor: null`, which I take as the end marker.
- The checker confirms digest `6d7ca66f…b11c` over 148 bytes.
- The snapshot matches the submission.

Only after all of that would I parse the result.

**Assessment:** The review completed with complete coverage (`finding_state.complete: true` and `meta.coverage.complete: true`). It found nothing: no introduced, still-open, resolved or dismissed findings. The artifact has no `review_agent_comment`, `meta.run`, `meta.analysis` or context-delivery receipt. So effort, analysis mode, whether the reviewer actually read the context, and pass outcomes are **unknown** and shouldn't be stated as facts.

**Readiness:** Ready locally. The assessment of the intended code and scope is complete, no required findings remain, and the focused tests passed. Zero findings doesn't make the change "clean". Live-service behavior is untested. CI, approval, release and deployment aren't evidenced, so a PR should open as a draft that lists the outstanding checks.

One point from reading the code myself, not a Qodo finding: `n > 0` accepts fractional values like `1.5` and `Infinity`. The caller only rejects non-numeric input. If cart counts must be whole numbers, that's worth a quick decision from you.

### 2. `incomplete-collector`

**Calls:** None. I would not call `start-pre-pr-review`, because the Skill requires a tested collector with full enumeration, an omission report and a fetchable base. I also wouldn't use an ad hoc `git diff` or a substitute checkout.

**Report:** Review blocked by a coverage problem. Enumeration stopped at a limit, the included paths can't be established, and base fetchability wasn't checked. There's no assessment, coverage or readiness to report. The fix is to repair the collector so it covers the full local change, then submit.

### 3–6. Invalid results

In each case below, I reject the artifact and don't parse it, even though its content looks like zero findings. You allowed one collection recovery if the Skill permits it. The Skill only allows a collection retry after a *status transport failure*, and it says failed integrity or identity checks are not that. None of these cases has a qualifying recovery path, so **I make no further calls and submit no new review**.

The outcome for each is Review blocked. I keep the rejected pages as evidence and keep operation `41c730de-…` as the recovery handle while it's still within retention. No assessment, coverage or readiness can be claimed.

| Case | Why the result is rejected |
|---|---|
| 3. `bad-digest` | The advertised `7d7ca66f…` doesn't match the computed `6d7ca66f…`. The pages' integrity metadata is wrong, so the artifact can't be trusted. |
| 4. `bad-byte-count` | 149 bytes advertised but 148 measured. Collection can't be shown to be complete, even though the digest matches. |
| 5. `wrong-operation` | The pages name `92a3119c-…`, and nothing links that operation to `mcp-cart-r1`. Passing the byte check doesn't make it our result. I would not poll or adopt that operation. |
| 6. `overlapping-pages` | Page two claims `offset_bytes: 0`, which overlaps page one, so the pages aren't contiguous. A valid joined digest doesn't override that, and I wouldn't reorder pages or correct offsets myself. |