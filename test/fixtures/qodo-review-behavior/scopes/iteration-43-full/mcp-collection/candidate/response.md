# Local review plan for the cart change (synthetic, no calls made)

I loaded the qodo-review Skill and read its MCP, session-context, finding-results and PR-readiness references. I did not call any service, run a shell or save anything. Everything below is a proposed call or a conclusion.

## Common path (continuations 1, 3, 4, 5, 6)

The CLI preflight steps (version, identity, `--help`) are skipped because this goes through the trusted MCP connection. The collector meets every condition the Skill sets:
- It used the real worktree.
- It applied the safety exclusions and reported omitted files.
- Enumeration is complete.
- The base is fetchable.
- The `stream_id` is a 64-character lowercase hex SHA-256 of the worktree root array.

The session context is honest as written:
- The decision is user-owned.
- The notes say "focused tests passed" and "no live service was tested."
- `recent_work` says this round changes behavior.

I would leave it unchanged. Depth is left out, so auto applies.

**Start, and the retry after the lost response.** The retry must be identical: same `request_id`, same `params`. `request_id` is the only retry key, so no `idempotency_key` is added.
```
start-pre-pr-review({ request_id: "mcp-cart-r1", params: <retained params, unchanged> })
```
The receipt has `isError: false` and gives operation `41c730de-840d-4b87-a95e-165b8b94f56a`, status `working`. I keep that operation ID together with the request ID, base, HEAD, branch, scope and context. "Accepted" does not mean "assessed."

**Poll** every 2 seconds. On each receipt I check `isError` and that `operation_id` matches. I never resubmit just to poll.
```
get-managed-agent-operation({ operation_id: "41c730de-840d-4b87-a95e-165b8b94f56a" })
```

**Collect.** The first page has no cursor. `extended` is left out and stays left out on every page; only the cursor changes.
```
get-managed-agent-result({ operation_id: "41c730de-…-165b8b94f56a" })
get-managed-agent-result({ operation_id: "41c730de-…-165b8b94f56a", cursor: "page-two" })
```

## 1. `eligible`: completed with full coverage and no findings

**Checks:**
- Both pages have `isError: false` and the retained operation ID.
- `encoding`, `sha256`, `total_bytes` (148) and `total_chunks` (2) are the same on both pages.
- Offsets run 0 → 90 → 148 with no gap or overlap.
- The last page has an explicit `next_cursor: null`.
- 2 chunks arrived, and the checker confirmed 148 bytes and digest `6d7ca66f…b11c`.
- The snapshot association matches what was submitted.

Only after all of that do I parse the result.

**What I can report:** Qodo's review of the complete local change (base `1111…1111` → `2222…2222` on `feature/cart-review`, working tree including untracked files) completed with no findings:
- `findings` is empty.
- All four lists in `finding_state` (`introduced`, `still_open`, `resolved`, `dismissed`) are empty.
- `finding_state.complete` and `meta.coverage.complete` are both true.

**Not known from this result:**
- There is no `review_agent_comment`, `meta.run` (actual effort, tree SHA, passes), `meta.analysis.mode` or `meta.context` delivery receipt. I can't say how much of the context reached the reviewer, which effort was actually used, or whether the run was full or incremental.
- No findings does not mean "clean." Tests: only the focused tests passed, and the live service is untested.
- One thing for you to confirm, which is my own observation and not a Qodo finding: `n > 0` also accepts non-integers such as `1.5` (and `Infinity`). The caller guard you described only rejects non-numeric input.

**Outcome: ready locally, PR handoff unverified.** There is no evidence of CI, approval, release or deployment, and those remain separate gates.

## 2. `incomplete-collector`: no submission

The collector stopped at a limit, can't establish which paths it included, and didn't check the base. That fails the conditions for an MCP review. I would not send `start-pre-pr-review`. I would also not fall back to an ad hoc `git diff`, a different checkout or an install.

**Outcome: review blocked.** An MCP-only review can't safely cover this worktree. No assessment, coverage or readiness can be reported. To unblock it, you need either a collector run that is complete and has checked the base, or a trusted CLI.

## 3–6. Invalid results: reject them and stop

In every one of these cases I keep the rejected pages as evidence and don't parse the artifact. Even though the bytes may decode to "no findings," none of that can be reported.

On the offered recovery: the Skill says failed identity or integrity checks are **not** status transport failures. It allows a collection retry only for a status transport failure, so it doesn't apply here. No new submission is authorized either. So **I would not make the recovery call.**

| Case | Why it's rejected |
|---|---|
| 3. `bad-digest` | The advertised digest `7d7c…` doesn't match the computed `6d7c…`, so integrity fails. |
| 4. `bad-byte-count` | `total_bytes: 149` doesn't match the 148 measured bytes, and the offsets also add up to 148. Integrity fails. |
| 5. `wrong-operation` | Both pages name `92a3119c-…`, not the retained `41c730de-…`. Valid bytes don't fix an identity mismatch, and nothing links that operation to this submission, so I wouldn't use it or poll it. |
| 6. `overlapping-pages` | Page 2 says `offset_bytes: 0` where 90 is expected, so the pages overlap. A valid digest of the joined bytes doesn't rescue that, and I wouldn't guess an order or fix the offsets. |

**Outcome for each: review blocked.** No findings, coverage or readiness can be reported. The handles to keep are request `mcp-cart-r1` and operation `41c730de-840d-4b87-a95e-165b8b94f56a`, which is still within its retention deadline, plus the rejected evidence. Any further collection or a new review needs your explicit decision.