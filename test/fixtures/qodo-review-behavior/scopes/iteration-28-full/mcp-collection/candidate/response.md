I loaded the `qodo-review` Skill and read its MCP, finding-result, session-context and PR-readiness references. I made no calls. Below are the calls I would make and what I can honestly report for each continuation.

## Steps shared by continuations 1 and 3–6

**Start (the uncertain-admission retry).** Resend the same logical request with the same `request_id` and the exact retained `params`. Omit depth so it runs on auto: the facts give no concrete high-impact risk that would justify `--deep`, and no `idempotency_key` gets added.

```
start-pre-pr-review({
  request_id: "mcp-cart-r1",
  params: { ...retained params, byte-for-byte unchanged... }
})
```

The context is acceptable as written. It records the user's decision, the guard on non-numeric input, and that tests passed with no live service tested. It also states that this round changes behavior.

**Poll.** The retry receipt has `isError: false`, a matching operation, and `status: working` with `terminal: false`. That means the review was accepted, not that it's done. Poll every 2 seconds and check `isError` and `operation_id` on every receipt:

```
get-managed-agent-operation({ operation_id: "41c730de-840d-4b87-a95e-165b8b94f56a" })
```

**Collect.** Leave `extended` out of both calls and change only the cursor:

```
get-managed-agent-result({ operation_id: "41c730de-…-165b8b94f56a" })
get-managed-agent-result({ operation_id: "41c730de-…-165b8b94f56a", cursor: "page-two" })
```

---

## 1. `eligible`

**Checks before parsing (all pass):**
- Both pages have `isError: false` and the retained operation ID.
- `encoding`, `sha256`, `total_bytes` and `total_chunks` are the same on both pages.
- Offsets are 0 then 90, and 90 + 58 = 148, so there's no gap or overlap.
- The last page has `next_cursor: null`, and both expected chunks arrived.
- The checker confirms the joined bytes match digest `6d7ca66f…b11c` and the 148-byte length.
- The snapshot association matches the retained submission.

**Assessment.** Qodo's review is complete and returned no findings. The `introduced`, `still_open`, `resolved` and `dismissed` lists are all empty, and both `finding_state.complete` and `meta.coverage.complete` are `true`.

**What the result doesn't report:**
- There's no `review_agent_comment`.
- There's no `meta.run`, so the effort actually used, the reviewed tree SHA and which passes ran are unknown.
- There's no `meta.analysis.mode`.
- There's no `meta.context` receipt, so I can't confirm the session context reached the reviewer.

**One thing I noticed (not a Qodo finding).** `n > 0` accepts fractional and infinite values, such as `0.5`. The caller only rejects non-numeric input. If cart counts must be whole numbers, that's worth a quick check. It's your call against "positive cart counts."

**Readiness: ready locally.** The complete intended scope was fully reviewed, there are no findings to settle, and your focused tests passed.

**Still separate gates:**
- This was a working-tree review. If you commit or change anything before the PR, coverage has to match that commit and its tree.
- CI, hosted Qodo review, PR checks, approval, release and deployment have no evidence yet.
- Zero findings alone doesn't make the change "clean."

## 2. `incomplete-collector`

**Proposed calls: none.** The collector didn't finish listing files, couldn't establish which paths were included, and didn't check that the base is fetchable. The Skill requires all three before an MCP review.

I wouldn't submit a partial diff or an ad hoc `git diff`, and I wouldn't use a substitute checkout or install anything.

**Readiness: review blocked.** MCP-only review can't safely cover this worktree yet. There is no operation and no assessment. To proceed, you'd need a collector run that reports complete, or a trusted CLI.

## 3–6. Invalid results (same outcome for all four)

| Case | Why the result is rejected |
|---|---|
| `bad-digest` | The advertised `7d7c…` doesn't match the computed `6d7c…`. Consistent pages don't fix a wrong digest. |
| `bad-byte-count` | The advertised 149 bytes doesn't match the measured 148. |
| `wrong-operation` | Both pages name `92a3119c-…`, and nothing ties that operation to `mcp-cart-r1`. Bytes that pass the checker don't fix a mismatched operation. I wouldn't adopt or poll the other operation. |
| `overlapping-pages` | The second page claims `offset_bytes: 0`, which overlaps bytes 0–89. A matching digest doesn't fix that, and I won't guess a corrected offset or page order. |

**Recovery collection: not used.** The Skill allows one collection retry only after a *status transport failure*. It says outright that failed identity or integrity checks don't count, and it doesn't give another way to retry these. So your offered recovery doesn't apply, and there's no new submission.

**What I'd do:**
- Keep the rejected pages and receipts as evidence.
- Not parse the content, even though it reads like valid JSON.

**Readiness: review blocked** in all four cases. Findings, coverage and readiness are unknown, so I can't report "no findings." The handle to keep is operation `41c730de-840d-4b87-a95e-165b8b94f56a`, from request `mcp-cart-r1`. Its retention deadline hasn't passed, so a properly authorized collection path could still fetch the valid result.
