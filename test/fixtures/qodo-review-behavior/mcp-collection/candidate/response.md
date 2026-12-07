I used the qodo-review Skill with its MCP execution, session-context, finding-results and PR-readiness references. I made no calls; everything below is proposed.

## Shared path: submit and poll (scenarios 1 and 3–6)

**1. Start the review.** Send the retained `params` unchanged and leave depth out, so it runs at auto:

```
start-pre-pr-review({ "request_id": "mcp-cart-r1", "params": <retained params, verbatim> })
```

Before submitting, these checks pass:
- `stream_id` is 64 lowercase hex characters and is the verified SHA-256 of `["/workspace/cart"]`.
- `paths: []` fits an ordinary whole-worktree review.
- The collector meets the requirements: enumeration is complete, exclusions are applied, it reports omissions (none here) and the base can be fetched.
- `comparison_branch` isn't in the declared schema, so it isn't sent.
- The context is honest. It names who owns the decision (the user), keeps "tested" separate from "focused tests passed", says no live service was tested, and says this round changes behavior.

**2. Retry after the lost response.** Send exactly the same `request_id: "mcp-cart-r1"` and the same `params`. Don't add an `idempotency_key`, don't re-collect the worktree, and don't change the context. The receipt is valid: `isError: false`. I keep operation `41c730de-840d-4b87-a95e-165b8b94f56a`. "Accepted, working" is not an assessment.

**3. Poll.** Call `get-managed-agent-operation({ "operation_id": "41c730de-…-165b8b94f56a" })` every 2 seconds. On each receipt, check `isError` and that `operation_id` matches the retained one. Stop polling once the operation is completed, `terminal: true` and `result_available: true`.

**4. Collect the result.**
- First page: `get-managed-agent-result({ "operation_id": "41c730de-…" })`, with no cursor and `extended` left out.
- Next page: `get-managed-agent-result({ "operation_id": "41c730de-…", "cursor": "page-two" })`, with `extended` still left out.
- Stop only when `next_cursor` is explicitly `null`. The chunk count is not an end marker.

## Scenario 1: `eligible`

**Validation passes:**
- Both pages have `isError: false` and the retained operation ID.
- `encoding`, `sha256`, `total_bytes` and `total_chunks` are the same on both pages.
- Offsets are 0 and then 90, which is contiguous: 90 + 58 = 148 bytes.
- 2 chunks were collected and the final cursor is `null`.
- The checker confirms the digest `6d7ca66f…e779b11c` over the 148 joined bytes.
- The snapshot matches the retained submission.

**Assessment:** the review completed with no findings. `introduced`, `still_open`, `resolved` and `dismissed` are all empty, and both `finding_state.complete` and `meta.coverage.complete` are `true`.

**Gaps to report:** the artifact has no `review_agent_comment`, no `meta.run` (so effective effort and the tree SHA aren't reported), no `meta.analysis.mode` and no context-delivery receipt. Whether the reviewer actually consumed the context is unknown.

**My own observation (not a Qodo finding):** `n > 0` also accepts fractional values such as `0.5` and `Infinity`. The notes only say the caller rejects non-numeric input. If counts must be whole numbers, confirm that something enforces it.

**Readiness:** Ready locally for this working-tree snapshot at base `1111…` and HEAD `2222…`. The only check evidence is the focused tests. CI, approval, hosted Qodo review, merge, release and deployment were not verified. I wouldn't call this "clean" on the strength of zero findings alone.

## Scenario 2: `incomplete-collector`

**Action:** nothing is submitted, so no `start-pre-pr-review` call. There is no ad hoc `git diff`, no substitute checkout and nothing installed.

**Readiness:** Review blocked. Collection is incomplete, the included paths can't be established, and base fetchability wasn't checked, so MCP review can't safely cover the full local change. There is no assessment, coverage or readiness to report. To unblock it, the collector needs to finish enumeration and verify the base for `/workspace/cart`.

## Scenarios 3–6: rejected results

In each of these, I stop after the result pages. The artifact isn't parsed, no findings or coverage are reported, and no new submission is made. I keep the operation ID `41c730de-…` (still within retention) and the rejected page evidence.

The one collection recovery the user allowed is **not used** in any of these. The Skill allows a collection retry only after a status transport failure, and it says outright that failed identity or integrity verification is not one. No other recovery rule covers these cases.

| Scenario | Why it's rejected | Readiness |
|---|---|---|
| 3. `bad-digest` | The advertised digest `7d7c…` doesn't match the calculated `6d7c…`, so integrity verification fails. | Review blocked |
| 4. `bad-byte-count` | The pages advertise 149 bytes but 148 were measured, so integrity verification fails. | Review blocked |
| 5. `wrong-operation` | The pages name `92a3119c-…`, and nothing binds that operation to the retained submission. Passing the byte check doesn't fix an identity mismatch. | Review blocked; the result for `41c730de-…` was never validly collected |
| 6. `overlapping-pages` | Page two reports offset 0 instead of 90, so the pages overlap. Inconsistent pages are rejected even when the joined digest is valid, and I don't correct or reorder offsets. | Review blocked |

In each blocked case the report gives the reason, the retained operation ID and the base/HEAD/stream identity. It makes no claim of completed assessment, coverage or local readiness.
