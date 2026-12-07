Per the `qodo-review` Skill and its MCP reference, below are the calls I'd make and what can honestly be reported for each continuation. I made no calls: no service, shell, installs, files or findings.

## Shared start (continuations 1 and 3–6)

The collector meets the Skill's MCP requirements:
- It used the real worktree `/workspace/cart`.
- It applied the safety exclusions and reported no omitted files.
- Enumeration is complete and the base is fetchable.
- `stream_id` is the SHA-256 of `["/workspace/cart"]`: 64 lowercase hex characters, not a UUID.

The session context is honest. It says the user chose the behavior, separates "focused tests passed" from "no live service was tested", and says this round changes behavior.

Admission was uncertain, so the retry reuses the same `request_id` and the exact retained `params`. I add no `idempotency_key` and no depth, so depth stays on auto:

```
start-pre-pr-review({ request_id: "mcp-cart-r1", params: <retained params, byte-for-byte unchanged> })
```

The receipt has `isError: false` and operation `41c730de-840d-4b87-a95e-165b8b94f56a` with status `working`. That means the review was accepted, not finished. Then I poll every 2 seconds, checking `isError` and the operation ID on every receipt:

```
get-managed-agent-operation({ operation_id: "41c730de-840d-4b87-a95e-165b8b94f56a" })
```

Once it's completed and terminal with a result available, I fetch the result. `extended` is left out on both calls; only the cursor changes:

```
get-managed-agent-result({ operation_id: "41c730de-…-165b8b94f56a" })
get-managed-agent-result({ operation_id: "41c730de-…-165b8b94f56a", cursor: "page-two" })
```

**About recovery in 3–6:** none of these is a status transport failure. They are failures of operation identity, result integrity or page consistency. The Skill says these are not transport failures and allows another collection only when a recovery rule applies. None does, so I'd spend no recovery call in any of them. I also wouldn't submit a new review, restart the pending operation or parse the rejected result. I'd keep `mcp-cart-r1`, the operation ID and the rejected pages as evidence.

## 1. `eligible`: ready locally

Every check passes:
- Both pages have `isError: false` and the retained operation ID.
- `encoding`, `sha256`, `total_bytes` and `total_chunks` match across pages.
- Offsets are 0 and 90, so the pages are contiguous (90 + 58 = 148, which I counted from the chunks). There's no overlap or cursor loop.
- 2 chunks collected; the end marker is `next_cursor: null`.
- The joined data verifies at 148 bytes with digest `6d7ca66f…b11c`.
- The result matches the retained submission.

Only then is the result parsed. It has no findings, every finding list is empty, `finding_state.complete` is true and `meta.coverage.complete` is true.

What I'd report: the Qodo review is complete for base `1111…` to `2222…` on `feature/cart-review`, covering the full local change, and found nothing. The focused tests passed, so **this is ready locally**. "No findings" doesn't by itself mean clean, so I'd disclose what the result doesn't show:
- There's no `review_agent_comment` (null or missing means none was produced).
- `meta.run` and `meta.analysis` are missing, so the effort used, the tree SHA and full/incremental mode are unknown.
- There's no `meta.context` receipt, so I can't say whether the reviewer received the session context.
- I have no evidence that the checkpoint was stored or can be reused.
- No live service was tested.

CI, approval, release and deployment were not checked, and there's no PR or hosted review. Ready locally doesn't mean ready to merge or ship.

One thing I noticed that Qodo didn't report: `n > 0` also accepts values like `1.5` and `Infinity`. The caller only rejects non-numeric input. If fractional counts matter, you may want to confirm that.

## 2. `incomplete-collector`: review blocked, nothing submitted

The collector is incomplete:
- Enumeration hit a limit.
- The included files can't be established.
- Base fetchability wasn't checked.

That fails the MCP requirements, so I make **no** `start-pre-pr-review` call. I wouldn't substitute an ad hoc `git diff`, a different checkout or an installed CLI.

What I'd report: an MCP-only review can't safely cover this worktree. There's no operation and no assessment, and nothing about coverage or readiness can be claimed. Getting unblocked needs a tested collector that finishes enumeration and verifies the base, or an approved trusted CLI.

## 3. `bad-digest`: review blocked

The advertised digest `7d7c…` doesn't match the calculated `6d7c…`, so the result fails its integrity check. I'd reject it unparsed, so the empty-findings content can't be reported. No recovery call (see the note above).

What I'd report: the review ran, but its result couldn't be verified. Assessment, coverage and readiness are unknown. Recovery handle: request `mcp-cart-r1`, operation `41c730de…`, retention deadline not yet passed.

## 4. `bad-byte-count`: review blocked

The pages advertise 149 bytes, but 148 were measured. That could mean a missing byte, even though the end marker and digest look right. I'd reject it unparsed. No recovery call.

The report is the same as in 3: the result couldn't be verified, readiness is unknown, and the same handle is kept.

## 5. `wrong-operation`: review blocked

Both pages name `92a3119c-…` instead of the retained `41c730de-…`, and nothing links that other operation to this submission. The data passing its own checks doesn't matter: a page from the wrong operation is rejected. I wouldn't adopt or poll `92a3…` or treat its contents as this review's result. No recovery call.

What I'd report: the result can't be tied to the submission, so there's no assessment of this change. Keep the handle for `41c730de…`.

## 6. `overlapping-pages`: review blocked

The second page's `offset_bytes: 0` overlaps the first page (it should start at 90). Overlapping pages are rejected even when the joined data's digest and length check out. No page reordering or offset correction was supplied, so I won't make one up. The two chunks matching `total_chunks` doesn't prove the result is complete. No recovery call.

What I'd report: the result pages are inconsistent, so nothing about assessment, coverage or readiness can be claimed. Keep the same handle.