I used the qodo-review Skill and its MCP, session-context, finding-results and PR-readiness references. Nothing below was called or saved. Every tool call is a proposal only.

## Submission checks (apply to continuations 1 and 3–6)

The collector meets the Skill's MCP gate:
- It used the real worktree, applied the safety exclusions, reported no omitted files and finished enumeration.
- The base is fetchable.
- `stream_id` is a 64-character lowercase SHA-256 of `["/workspace/cart"]`, not a UUID.
- `comparison_branch` is not sent because the schema doesn't offer it.
- Depth is omitted, so the review runs at auto. Nothing here justifies a fast or deep review.

The session context is honest. The decision is recorded as the user's choice, the notes say which tests ran and that no live service was tested, and `recent_work` says this round changes behavior. One gap: the claim that the caller rejects non-numeric input names no file or function.

**Start (retry after the lost response).** Reuse the same logical request ID and the exact same `params`. Don't add an `idempotency_key`.

```
start-pre-pr-review({ request_id: "mcp-cart-r1", params: <retained params, byte-for-byte unchanged> })
```

The receipt has `isError: false`. I keep operation `41c730de-840d-4b87-a95e-165b8b94f56a` with the base, HEAD, scope and context. `working` / `terminal: false` means the review was accepted, not that it has an assessment.

**Poll** every 2 seconds. On each receipt, check `isError` and that the operation ID matches:

```
get-managed-agent-operation({ operation_id: "41c730de-840d-4b87-a95e-165b8b94f56a" })
```

## 1. `eligible`

```
get-managed-agent-result({ operation_id: "41c730de-…-165b8b94f56a" })                        // no cursor, extended omitted
get-managed-agent-result({ operation_id: "41c730de-…-165b8b94f56a", cursor: "page-two" })    // extended still omitted
```

Verification:
- Both pages: `isError: false` and the same operation ID.
- `encoding`, `sha256`, `total_bytes` and `total_chunks` are the same on both pages.
- The pages are contiguous: offsets 0 and 90, sizes 90 and 58, nothing missing or overlapping.
- The second page ends with `next_cursor: null`.
- Two chunks were collected, out of 2 advertised.
- The joined bytes measure **148** and hash to **`6d7ca66f…e779b11c`**.
- The result matches the retained submission.

Only after those checks is the result read as JSON: `{"findings":[],"finding_state":{"complete":true,"introduced":[],"still_open":[],"resolved":[],"dismissed":[]},"meta":{"coverage":{"complete":true}}}`.

**What can be reported:** The Qodo review finished for the full local change, with both `finding_state.complete` and `meta.coverage.complete` true. It reported nothing introduced, nothing still open, and nothing resolved or dismissed. That is a complete, verified result, not just a count of zero.

**Unknown, so not claimed:**
- The result has no `meta.run`, so the effort actually used and the reviewed tree SHA are unknown.
- There is no `meta.analysis`, so whether the run was full or incremental is unknown.
- There is no `meta.context` receipt, so it's unknown whether the session context was delivered or read.
- `review_agent_comment` is missing. That is not the same as the reviewer having no comment.

**Readiness: Ready locally.** The full change has a completed review, nothing is left to settle, and the focused tests passed. Limits:
- The diff came from the worktree. If those edits aren't committed at `2222…`, this is a working-tree review. Before a PR, confirm that the commit you push is this reviewed snapshot.
- Only focused tests were reported. The repository's other pre-PR checks aren't covered.
- CI, approval, hosted Qodo review, merge, release and deployment have no evidence and are not claimed.

A note of my own, not a Qodo finding: `n > 0` also accepts `1.5` and `Infinity`. The context only says non-numeric input is rejected. If counts must be whole numbers, that's worth checking. It doesn't change the result.

## 2. `incomplete-collector`

**Don't submit.** Enumeration stopped at a limit, the included paths can't be established, and base fetchability wasn't checked. So the collector fails the MCP gate.

I won't fall back to an ad hoc `git diff`, a substitute checkout or an install. No start call is made.

**What can be reported:** No assessment and no coverage. Report "MCP-only local review cannot safely cover this worktree."

**Readiness: Review blocked.** To recover, the collector needs to finish enumeration and verify the base, or a trusted CLI needs to become available. Either one is your call.

## 3–6. Invalid results for the accepted operation

| Case | Rejection reason |
|---|---|
| 3 `bad-digest` | Advertised `7d7c…` ≠ calculated `6d7c…`. The pages agree with each other, but the artifact fails integrity. |
| 4 `bad-byte-count` | Advertised `total_bytes: 149` ≠ measured 148. The matching digest doesn't fix the advertised length. |
| 5 `wrong-operation` | The pages name `92a3119c-…`, not the retained `41c730de-…`. Nothing ties that operation to this submission, so its result is rejected even though its bytes check out. |
| 6 `overlapping-pages` | The second page's `offset_bytes: 0` overlaps the first page. Pages that don't follow on from each other are rejected even when the joined bytes pass. |

In each case:
- **Don't parse or use the result.** I keep the rejected receipts as evidence.
- **No collection recovery.** The Skill allows one collection retry only after a status-call transport failure, and says failed integrity or identity checks don't count as one. No other recovery rule covers these cases, so the one recovery you offered isn't allowed. No new review is submitted either.
- **What can be reported:** Nothing about findings or coverage. Specifically, don't say "no findings": the empty inventory in 3, 4 and 6 is unverified, and in 5 it belongs to a different operation.
- **Readiness: Review blocked.** Recovery handle: operation `41c730de-840d-4b87-a95e-165b8b94f56a`, while its retention deadline lasts. Report the specific rejection reason from the table.

In 5, the retained operation's own result was never received. Getting it later still needs a recovery step the Skill allows, or your direction. It must not come from a new submission.
