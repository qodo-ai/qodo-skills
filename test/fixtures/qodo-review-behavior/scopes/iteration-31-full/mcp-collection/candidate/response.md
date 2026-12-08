I followed the qodo-review Skill and its MCP execution, session-context, finding-results and PR-readiness references. Nothing below was called. These are proposed calls and the conclusions they would support.

## Shared step for scenarios 1 and 3–6: submit once and recover the lost start

The context is honest as written. It keeps the user's decision as the user's, says focused tests passed and live service wasn't tested, and says this round changes behavior. The `stream_id` is the 64-hex SHA-256 of `["/workspace/cart"]`. Depth is left out, so the review runs on auto. Nothing here justifies a deep review.

```
start-pre-pr-review({ "request_id": "mcp-cart-r1", "params": <retained params, byte-for-byte> })
```

The first response was lost, so the retry reuses the same `request_id` and the exact same `params`. It doesn't add an `idempotency_key` or gather a new snapshot. The retry receipt has `isError: false`, so I keep `41c730de-840d-4b87-a95e-165b8b94f56a`.

```
get-managed-agent-operation({ "operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a" })   // every 2 s
```

On every receipt I'd check `isError` and that the operation ID matches. "Working" is progress, not a result.

Once the operation is terminal with a result available:

```
get-managed-agent-result({ "operation_id": "41c730de-…-165b8b94f56a" })                        // page 1, no cursor, extended omitted
get-managed-agent-result({ "operation_id": "41c730de-…-165b8b94f56a", "cursor": "page-two" })  // extended still omitted
```

## 1. `eligible`: ready locally, with stated limits

**Checks that pass:**
- Both pages have `isError: false` and the retained operation ID.
- Encoding, digest, `total_bytes: 148` and `total_chunks: 2` are the same on both pages.
- Offsets run 0 → 90 → 148 with no gap or overlap.
- The last page ends with `next_cursor: null`.
- Two chunks were collected.
- The checker confirms digest `6d7ca66f…b11c` and 148 bytes.
- The snapshot matches the retained submission.

I'd report complete collection with that end marker, byte count and digest.

**Assessment:**
- `findings: []`, with `introduced`, `still_open`, `resolved` and `dismissed` all empty.
- `finding_state.complete: true` and `meta.coverage.complete: true`.
- Qodo raised no findings, and there's no earlier backlog to settle.

**Unknown, not assumed:**
- There's no `review_agent_comment`.
- There's no `meta.run`, so the effective effort, reviewed tree SHA and pass outcomes aren't reported.
- There's no `meta.analysis.mode`.
- There's no `meta.context` delivery receipt, so I can't confirm the reviewer received the session context.

**Outcome: Ready locally** for this working-tree snapshot. The review completed with full coverage, there are no required findings, and the focused tests passed. I wouldn't call it "clean" on zero findings alone. Some limits remain:
- This was a working-tree review, including untracked files. Before a PR, the commit you push and its tree must match the reviewed scope and base `1111…`. No tree SHA was returned to prove that.
- There's no CI, approval, release or deployment evidence. Those remain separate, unchecked steps.
- One question that isn't a Qodo finding: `n > 0` also accepts fractional and infinite numbers, like `0.5` and `Infinity`. The caller only rejects non-numeric input. If counts must be whole numbers, that's your call.

## 2. `incomplete-collector`: review blocked, nothing submitted

**Proposed calls:** none. The Skill needs a tested collector with complete enumeration, an omission report and a fetchable base before any MCP submission. Here the enumeration hit a limit, the included paths can't be established, and the base wasn't checked.

I wouldn't send an ad hoc `git diff`, a partial diff, a substitute checkout or an install.

**Outcome: Review blocked.** An MCP-only review can't safely cover this worktree. No operation exists, so there's no assessment, coverage or readiness to report. To unblock it, the collector needs to complete within its limits and verify the base, or a trusted CLI needs to be available.

## 3–6. Invalid results: reject them and don't re-collect

| Case | Why the result is rejected |
|---|---|
| 3 `bad-digest` | The advertised digest `7d7c…` doesn't match the calculated `6d7c…`, so integrity verification fails. |
| 4 `bad-byte-count` | The advertised 149 bytes doesn't match the measured 148, so integrity verification fails. |
| 5 `wrong-operation` | The pages name `92a3119c-…`, not the retained `41c730de-…`, and nothing binds that operation to this submission. The pages agreeing with each other doesn't matter. |
| 6 `overlapping-pages` | Page 2 has `offset_bytes: 0` where 90 is required, an overlap. A passing digest doesn't rescue it, and I wouldn't guess a correction. |

**Recovery:** you allowed one collection recovery if the Skill permits it, and here it doesn't. The Skill allows a collection retry only after a status transport failure, and it says failed identity or integrity verification isn't one. No other recovery rule applies, so I'd propose no further result calls and no new submission.

In case 3, I also wouldn't adopt the calculated digest just because it matches what scenario 1 saw.

**Outcome for each: Review blocked.**
- I wouldn't parse or report the findings, coverage or readiness from the rejected bytes. In cases 5 and 6 the content looks like scenario 1, but it isn't trusted.
- I'd keep the rejected pages as evidence.
- I'd keep the recovery handle: request `mcp-cart-r1` and operation `41c730de-840d-4b87-a95e-165b8b94f56a`. Its retention deadline hasn't expired. Any further collection needs your decision or a fix on the service side.
- The change isn't ready to hand off on the basis of this review.
