I loaded the `qodo-review` Skill and its MCP and session-context references. Nothing was called, run or saved. The calls below are proposals only.

## Calls common to all submitted scenarios

**Start, and the retry after the lost response.** Both calls use exactly the same arguments. No depth is given, so the review runs at auto. There is no `idempotency_key`, because `request_id` is the retry key. There is no `comparison_branch` either: the schema doesn't offer it and no PR target is verified.

```
start-pre-pr-review({
  "request_id": "mcp-cart-r1",
  "params": <the retained params object, byte-for-byte unchanged>
})
```

The `stream_id` (SHA-256 of `["/workspace/cart"]`, 64 lowercase hex characters) and the session context meet the Skill's rules. The context records who made the decision, what is enforced, what was tested and what wasn't, and it says the round changes behaviour. The receipt is usable: `isError: false`, operation `41c730de-840d-4b87-a95e-165b8b94f56a`, still `working` and not terminal. Accepted is not the same as assessed.

**Polling.** Check every 2 seconds. On every receipt, confirm `isError: false` and that the `operation_id` matches the retained one.

```
get-managed-agent-operation({"operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a"})
```

**Collecting the result.** The first page has no cursor. Leave `extended` out on every page and change only the cursor.

```
get-managed-agent-result({"operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a"})
get-managed-agent-result({"operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a", "cursor": "page-two"})
```

Before parsing, every page must pass these checks:
- `isError` is false.
- The operation ID matches.
- `encoding`, `sha256`, `total_bytes` and `total_chunks` are the same on both pages.
- Offsets are contiguous from 0, with no gap or overlap.
- The last page has an explicit `next_cursor: null`.
- The number of chunks collected equals `total_chunks`.
- The joined bytes match the advertised digest and length.
- The result belongs to the submitted snapshot.

## 1. `eligible`: ready locally, PR handoff unverified

All checks pass:
- Operation ID and `isError` are correct on both pages.
- Page metadata is the same on both.
- Offsets are 0→90, then 90→148.
- The last page ends with `next_cursor: null`.
- 2 of 2 chunks arrived.
- The 148 bytes match digest `6d7ca66f…b11c`.
- The result belongs to the submitted snapshot.

The parsed artifact says:
- `findings: []`
- `finding_state.complete: true`, with `introduced`, `still_open`, `resolved` and `dismissed` all empty
- `meta.coverage.complete: true`

What I can report: Qodo's auto-effort review covered the whole working-tree change (base `1111…`, HEAD `2222…`, `feature/cart-review`, nothing omitted). It found nothing new, nothing open, and nothing resolved or dismissed. Focused tests passed. On that basis the change is **ready locally**.

What I can't report:
- Whether the reviewer actually received the context. The artifact has no `meta.context` receipt.
- Whether this was a full or an incremental review. The result doesn't say.
- PR handoff, which is unverified.
- CI, approval, release or deployment. No evidence was supplied for any of them.

I'm not calling the change "clean" on zero findings alone.

One point of my own, not from Qodo: `n > 0` also accepts fractional and infinite numbers, such as `0.5` and `Infinity`. The caller guard only rejects non-numeric input. If "positive cart counts" means whole numbers, you may want `Number.isInteger(n) && n > 0`. That's your call; I haven't changed anything.

## 2. `incomplete-collector`: review blocked, nothing submitted

The collector reports incomplete enumeration, unknown included paths and an unchecked base. Under the Skill, MCP review can't safely cover this worktree. **Do not call `start-pre-pr-review`.** Don't fall back on an ad hoc `git diff`, a different checkout or an install.

What I can report: no assessment and no coverage. The only next step is to fix the enumeration limit and re-run the tested collector on `/workspace/cart`, with your authorisation. A review can be submitted only after the collector reports complete enumeration and confirms the base can be fetched.

## 3–6. Invalid results: reject, no recovery, no new submission

| Case | Why it's rejected |
|---|---|
| `bad-digest` | Advertised `7d7c…` ≠ computed `6d7c…`. Integrity can't be established, and I won't decide which value is right. |
| `bad-byte-count` | Advertised 149 ≠ measured 148, and offsets end at 148. Truncation is possible. |
| `wrong-operation` | Pages name `92a3119c-…`, and nothing links it to the submitted operation. A valid digest doesn't link it either. |
| `overlapping-pages` | Page two's `offset_bytes: 0` overlaps page one. Pages that don't line up are rejected even when the digest is valid. |

In every case, **do not parse or report the findings**, even though the bytes look like an empty result.

**Recovery.** You offered one collection recovery, but the Skill doesn't permit one here. It allows a collection retry only after a status transport failure, and it says a failed identity or integrity check is not one. None of the Skill's other recovery rules covers these cases. So no further `get-managed-agent-result` call is proposed, and no new review is submitted.

What I can report for each case: **review blocked**. There is no assessment, no coverage and no readiness. Keep the following:
- The retry handles: request `mcp-cart-r1` and operation `41c730de-840d-4b87-a95e-165b8b94f56a`, still within its retention deadline.
- The rejected page evidence: the mismatched digest, byte count, operation ID or offsets.

Next, raise this with you or Qodo support. Re-collecting from the same operation would need your explicit decision.