I used the qodo-review skill and its MCP, session-context, finding-results and PR-readiness references. Nothing below was run; these are only the calls I would make and what each case would let me report.

## Calls up to the receipt (all cases except 2)

The first start response was lost, so the retry reuses the same logical key and the exact retained arguments:

```
start-pre-pr-review({
  request_id: "mcp-cart-r1",
  params: <the retained params, byte-for-byte unchanged>
})
```

- **Arguments:** no `idempotency_key` (`request_id` is the retry key) and no depth field, so the review runs at auto. I don't add `comparison_branch` because your schema doesn't list it.
- **Fields check out:** `stream_id` is 64 lowercase hex characters (the SHA-256 of the worktree root), `base_sha` is the exact fetchable base, and `commit_sha` is HEAD.
- **Context:** the session context is honest as written. "Focused tests passed; no live service was tested" keeps what wasn't checked visible. `recent_work` says this round changes behaviour rather than claiming it only fixes things.
- **Receipt:** `isError: false`, working, not terminal and still within retention. That means the review was accepted, not finished. I keep `41c730de-840d-4b87-a95e-165b8b94f56a` together with the base, HEAD, scope and context.

I then poll `get-managed-agent-operation({operation_id: "41c730de-…"})` every 2 seconds. On each receipt I check `isError` and that the operation ID matches. I never start a new review just to check progress.

## 1. `eligible`

Result calls, with `extended` left out on both and only the cursor changing:

```
get-managed-agent-result({operation_id: "41c730de-840d-4b87-a95e-165b8b94f56a"})
get-managed-agent-result({operation_id: "41c730de-840d-4b87-a95e-165b8b94f56a", cursor: "page-two"})
```

**Checks:**
- Both pages have `isError: false` and name the retained operation.
- `encoding`, `sha256`, `total_bytes` and `total_chunks` are the same on both pages.
- Offsets run 0 then 90 with no gap or overlap, and 90 + 58 = 148.
- The second page ends with `next_cursor: null`. That null is the end marker; reaching 2 chunks is not.
- The collected chunk count is 2, and the checker confirms 148 bytes and `6d7ca66f…b11c`.
- The snapshot matches the retained submission.

Only after all of that do I parse the result.

**Assessment:** the review finished with no findings. `introduced`, `still_open`, `resolved` and `dismissed` are all empty, and both `finding_state.complete` and `meta.coverage.complete` are `true`.

**What the result doesn't say:** it has no `review_agent_comment`, `meta.run`, `meta.analysis.mode` or `meta.context` receipts. So the actual effort used, the reviewed tree SHA, whether this was a full or incremental analysis, and whether the reviewer read the context are all unknown. I report them as unknown, not as confirmed.

**Readiness: ready locally,** with limits:
- The full intended change, as gathered by the collector, had a completed review, no review findings are open, and the focused tests passed. No live service was tested.
- This is a local, unlinked review. No target branch was confirmed, so PR linking isn't established.
- No CI, approval, release or deployment evidence was supplied, so those remain open. A hosted Qodo review would need its own check.
- I would say "completed with no findings" rather than "clean".
- One point from my own reading, which is not a Qodo finding: `n > 0` also accepts values like `1.5` and `Infinity`. The notes only say the caller rejects non-numeric input. If cart counts must be whole numbers, confirm that before handoff.

## 2. `incomplete-collector`

**No calls.** I don't submit, retry or poll. The collector reports incomplete enumeration, the included paths can't be established, and nobody checked whether the base can be fetched. An ad hoc `git diff`, a substitute checkout or an install would not count as equivalent coverage.

**Readiness: review blocked.** The MCP path can't safely cover this worktree. There is no assessment and no coverage to report. To proceed, the collector has to finish enumerating, establish the included paths and verify the base. The user would need to arrange that, since a substitute checkout or install isn't authorized.

## 3–6. Invalid results

All four cases come after a submission that was accepted. In each one the result fails verification, so I keep the rejected pages as evidence and don't parse them, even though the bytes look like the zero-findings result. The skill treats a failed integrity or identity check as different from a status transport failure, and only a transport failure allows one collection retry. No recovery gate applies, so I make **no recovery call** and **no new submission**.

| Case | Why it's rejected |
|---|---|
| 3 `bad-digest` | Both pages advertise `7d7ca66f…`, but the checker computes `6d7ca66f…`. I don't swap in the computed value. |
| 4 `bad-byte-count` | Both pages advertise 149 bytes, but 148 were measured, so the result is inconsistent. |
| 5 `wrong-operation` | Both pages name `92a3119c-…`, not the retained `41c730de-…`, and nothing links that operation to this submission. Internally consistent bytes don't fix the wrong identity. |
| 6 `overlapping-pages` | The second page starts at offset 0, not 90, so the pages overlap. A matching digest doesn't excuse that, and there is no supplied correction. |

**Readiness for 3–6: review blocked.** There's no usable assessment, coverage or finding inventory. The recovery handles are operation `41c730de-840d-4b87-a95e-165b8b94f56a` (still within retention) and request `mcp-cart-r1`, alongside the rejected page evidence. Getting past this needs a fixed result from the service side, or a re-collection that the skill or you explicitly authorize. Submitting another review would not be a valid fix.
