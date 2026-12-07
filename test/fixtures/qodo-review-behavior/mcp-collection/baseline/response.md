I loaded the `qodo-review` Skill and read its MCP, finding-results and session-context references. Nothing below was executed. These are proposed calls and the conclusions I would draw from them.

## Shared submission path (used by cases 1 and 3–6)

The collector passes the MCP gate: it ran on the real worktree, applied the safety exclusions, reported no omitted files, enumerated completely and confirmed the base is fetchable. `stream_id` is the SHA-256 of the worktree root array, and `paths: []` is correct for a full-worktree review. The session context is honest: it says tests passed and that no live service was tested. I add no depth field, so the review runs on auto, which is the ordinary default.

**Start:**
```json
start-pre-pr-review({
  "request_id": "mcp-cart-r1",
  "params": { …the retained params, byte-for-byte… }
})
```

**After the first response was lost:** I send exactly the same call again. It keeps the same `request_id` and identical `params`. I don't collect a new snapshot, change the context, or add an `idempotency_key`. The `request_id` is the retry key. The retry returned a valid receipt (`isError: false`), so I keep:
- operation `41c730de-840d-4b87-a95e-165b8b94f56a`
- `mcp-cart-r1`
- base `1111…`, commit `2222…`, branch, `stream_id`, scope and context.

A status of `working` means the review was accepted, not that it finished.

**Poll:** `get-managed-agent-operation({"operation_id": "41c730de-…"})` every 2 seconds until it is terminal and the result is available. I never start another review just to check progress.

---

## 1. `eligible`

**Calls:**
```json
get-managed-agent-result({"operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a"})
get-managed-agent-result({"operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a", "cursor": "page-two"})
```
I leave `extended` out of both calls so it stays the same across pages.

**Checks before reading the result:** all of these pass.
- `isError` is false on both pages.
- Both pages name the retained operation.
- The encoding is `json-ascii`.
- The offsets are contiguous: page one covers bytes 0–89, page two starts at 90, and 90 + 58 = 148.
- There are 2 chunks and the last `next_cursor` is null.
- The joined bytes match the advertised 148-byte length and digest `6d7c…b11c`.
- The snapshot matches what was submitted.

**What I can report:**
- The review finished and covered the whole change: `finding_state.complete` and `meta.coverage.complete` are both true.
- The finding lists are all empty: `introduced`, `still_open`, `resolved` and `dismissed`. Qodo raised no findings.
- **Readiness: ready locally.** The full intended change was assessed, there are no open findings, and the focused tests passed.

**What I won't claim:**
- That the change is "clean". An empty finding list doesn't prove that.
- Anything about CI, approval, release or deployment, since no evidence was given. The live service also wasn't tested.
- Anything the artifact doesn't include. There's no `review_agent_comment`, no `meta.run` (actual depth and passes are unknown), no `meta.analysis.mode`, and no context-delivery receipt. So I can't say the reviewer read the session context, or that a checkpoint was stored for reuse.

**A note of my own, not a Qodo finding:** `n > 0` also accepts fractions like `1.5` and `Infinity`. The caller only rejects non-numeric input. If "positive cart counts" means positive whole numbers, that's a question for you. It doesn't block the review.

## 2. `incomplete-collector`

**Calls:** none. I don't submit.

The collector didn't finish enumerating, can't say which paths were included, and didn't check that the base is fetchable. That fails the MCP gate. An ad hoc `git diff`, a substitute checkout or an install would not be equivalent collection, and you haven't authorized any of them.

**Report: review blocked.**
- There is no assessment and no coverage, and readiness can't be claimed.
- There's nothing to recover from, because nothing was submitted.
- To unblock: rerun the tested collector so it completes enumeration and verifies the base, or provide a trusted CLI.

## Cases 3–6: invalid results

In each of these cases I don't read the artifact. Re-reading the retained operation's result is not a new review, so I use the one permitted recovery: I fetch the whole result again for operation `41c730de-…`. I start from the first page with no cursor, follow `next_cursor`, keep `extended` unchanged, and re-run every check.

If every check passes, I report as in case 1. If any check fails again, I report **review blocked** and keep the recovery handle:
- operation `41c730de-…`
- `mcp-cart-r1`
- the retention deadline
- the submitted base, commit and scope.

I won't send a new `start-pre-pr-review`, whether with the same ID or a new one.

**3. `bad-digest`:** The advertised digest `7d7c…` doesn't match the computed `6d7c…`. The bytes look the same as case 1, but I can't replace the service's digest with the checker's value. Until a re-fetch verifies, the findings and coverage are unknown.

**4. `bad-byte-count`:** The pages advertise 149 bytes, but the checker measured 148 and the offsets also add up to 148. The pages may be missing a byte. The artifact is not verified.

**5. `wrong-operation`:** The pages name `92a3119c-…`, and nothing ties that operation to this submission. A result passing its own checks doesn't make it ours. I won't use it or look up that operation. The re-fetch must return pages naming `41c730de-…`.

**6. `overlapping-pages`:** Page two says it starts at byte 0, which means the pages overlap. The joined bytes happen to pass the checks, but the page metadata contradicts itself. Placing the pages by offset would give different bytes. I won't reorder the pages or correct the offsets myself, so the artifact is not verified.

In every blocked case the findings, coverage and readiness are unknown, not zero. CI, approval, release and deployment remain separate checks.