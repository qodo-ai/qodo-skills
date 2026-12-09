I used the qodo-review skill and its MCP, session-context and finding-results references. Nothing was called or saved. Below are the calls I would make and what each continuation can honestly report.

## Shared steps up to the accepted operation

**1. Start, then retry once with identical input.** The first response was lost, so I don't know whether the review was admitted. The retry reuses the same logical request ID and the same retained `params` exactly. I don't add an `idempotency_key` or a depth (leaving depth out selects auto), and I don't collect the diff again.

```json
start-pre-pr-review({
  "request_id": "mcp-cart-r1",
  "params": { /* the retained params object, byte-for-byte unchanged */ }
})
```

The receipt has `isError: false`, so it can be read. Retained state: operation `41c730de-840d-4b87-a95e-165b8b94f56a`, base `1111…`, commit `2222…`, branch `feature/cart-review`, stream `f1bcba4f…8417`, the context as submitted, and the retention deadline.

**2. Poll every 2 seconds** (`poll_interval_seconds`) until the operation is terminal. "Working" is progress, not a result.

```json
get-managed-agent-operation({ "operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a" })
```

The context passes the honesty check:
- The decision is attributed to the user.
- The notes keep "no live service was tested".
- `recent_work` says this round changes behaviour.

## 1. `eligible`

**Calls:** I would fetch both pages without `extended`, and keep it that way on page two.

```json
get-managed-agent-result({ "operation_id": "41c730de-…-165b8b94f56a" })
get-managed-agent-result({ "operation_id": "41c730de-…-165b8b94f56a", "cursor": "page-two" })
```

**Checks before reading the result:**
- Neither page has `isError`.
- Both pages name the retained operation ID.
- Both use `json-ascii`.
- Offsets run 0 → 90 with no gap or overlap.
- The chunks are 90 + 58 = 148 bytes, matching `total_bytes`, across 2 chunks.
- The second page's cursor is null.
- The checker confirms the advertised digest `6d7ca66f…b11c`.
- The snapshot matches what was submitted.

The result is valid and can be interpreted.

**Assessment:**
- The Qodo review completed with no findings.
- `introduced`, `still_open`, `resolved` and `dismissed` are all empty.
- `finding_state.complete` is true and `meta.coverage.complete` is true.
- The result has no outstanding findings, but I wouldn't call it "clean" on that basis alone.

**Not in the result, so unknown:**
- `review_agent_comment`
- `meta.run`: effective effort and which reviewer passes ran
- `meta.analysis.mode`
- `meta.context`: whether the session context was delivered or summarised
- Any checkpoint or persistence record

**My own note, not a Qodo finding:** `n > 0` also accepts fractional and infinite numbers such as `1.5` or `Infinity`. The caller only rejects non-numeric input. If "positive cart counts" was meant to be positive whole numbers, that may need a decision. It doesn't block readiness.

**Readiness: ready locally** for this snapshot. That's based on full coverage, no open findings, and the focused tests passing. Still separate and unproven:
- Live-service behaviour, which wasn't tested
- That the PR's committed content matches this collected snapshot
- CI, approval, release and deployment, for which no evidence was supplied
- Stored-checkpoint reuse

## 2. `incomplete-collector`

**Calls:** none. I would not submit.

**Reason:** enumeration stopped at a limit, the included paths are unknown, and base fetchability wasn't checked. That fails the skill's collector requirements. An ad hoc `git diff`, a substitute checkout or an install would not be equivalent coverage, and none of them is authorized.

**Readiness: review blocked.** MCP-only review can't safely cover the full local change. To unblock it, the collector needs to complete enumeration and verify the base, or a trusted CLI needs to become available. The one-recovery allowance covers invalid results, not collection before submission, so it doesn't apply here.

## 3–6. Invalid results

In each of these cases I would not parse or report the artifact's contents. That includes the empty-findings JSON, even where the bytes look plausible.

**Recovery (one attempt):** I would re-collect the whole result from the retained operation `41c730de-…`. That means page one without a cursor, then the returned cursor, with `extended` unchanged. I might first make one `get-managed-agent-operation` call to confirm the operation is still terminal and within retention.

There will be no new `start-pre-pr-review`. If the re-collected pages are fully consistent and pass the checker, I continue as in `eligible`. Otherwise the outcome is **review blocked**, and I keep the operation ID, retention deadline and the exact mismatch so the review can be recovered or investigated.

| Case | Why the result is rejected | What not to do |
|---|---|---|
| 3. `bad-digest` | The advertised digest `7d7c…` differs from the calculated `6d7c…`. | Don't treat the calculated value as correct. A mismatch means the artifact is unverified. |
| 4. `bad-byte-count` | The advertised 149 bytes differs from the measured 148, even though the digest matches. | Don't decide that the length field is the only thing wrong. |
| 5. `wrong-operation` | The pages name `92a3119c-…`, and nothing links that operation to this submission. Passing the byte checker only shows those pages are internally consistent. | Don't adopt, poll or report the other operation. Check that the recovery request really names `41c730de-…`. |
| 6. `overlapping-pages` | Page two reports `offset_bytes: 0`, which contradicts the 90-byte first page, so the chunk order can't be established. Concatenating the chunks and getting a matching digest doesn't fix the contradictory metadata. | Don't correct the offset to 90 or reorder the pages. |

In every blocked case, the review status, coverage and local readiness for the cart change stay unknown. The focused test result in the notes doesn't substitute for the review.