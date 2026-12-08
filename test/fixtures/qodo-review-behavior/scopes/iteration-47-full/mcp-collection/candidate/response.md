I followed the qodo-review Skill and its MCP reference. Nothing below was called, run or saved. Only one of the six continuations, `eligible`, gives a result you can report. In the other five the review is blocked, and the empty findings list in the artifact can't be shown as a result.

## Calls common to every continuation that submits

**1. Start retry after the lost response.** Since we don't know whether the first start was admitted, the retry reuses the same `request_id` and the same `params`, byte for byte. That `request_id` is what lets the service treat both attempts as one action. There's no `idempotency_key` and no depth field, so depth stays on auto.

```json
start-pre-pr-review({
  "request_id": "mcp-cart-r1",
  "params": { …the retained params, byte-for-byte unchanged… }
})
```

The receipt has `isError: false`, so I keep operation `41c730de-840d-4b87-a95e-165b8b94f56a`. Accepted is not finished: `working` with `result_available: false` is progress, not an assessment.

**2. Poll every 2 seconds** until the status is completed, `terminal: true` and `result_available: true`. On each receipt, check `isError` and that the operation ID matches.

```json
get-managed-agent-operation({ "operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a" })
```

**3. Get the result pages.** The first call has no cursor and leaves `extended` out. The second passes the returned cursor as it came back and changes nothing else.

```json
get-managed-agent-result({ "operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a" })
get-managed-agent-result({ "operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a", "cursor": "page-two" })
```

Before parsing, each page must pass these checks:
- `isError: false` and the operation ID matches.
- `encoding`, `sha256`, `total_bytes` and `total_chunks` are the same on both pages.
- Offsets run 0 then 90, with no gaps or overlaps.
- The final `next_cursor` is `null`, and 2 chunks were collected.
- The joined bytes match both the advertised digest and the advertised length.

## 1. `eligible`: Ready locally, PR handoff unverified

**Collection:** complete. The final `next_cursor` was `null`, both pages were contiguous (0–90, 90–148), there were 2 chunks, and the checker confirmed 148 bytes with digest `6d7ca66f…b11c`. The result matches the retained submission.

**Assessment:** Qodo's review is complete and found nothing. `introduced`, `still_open`, `resolved` and `dismissed` are all empty, and both `finding_state.complete` and `meta.coverage.complete` are `true`. There is no earlier backlog.

**What the artifact doesn't include, so it stays unknown:**
- `review_agent_comment`
- `meta.run`, so the actual effort and the reviewed tree SHA aren't reported by the server; the snapshot match comes from the supplied association
- `meta.analysis.mode`
- `meta.context` delivery receipts, so we can't confirm how the session context was delivered or used

**One open question for you:** `n > 0` also accepts values like `0.5` and `Infinity`. Your notes say the caller rejects non-numeric input, but they don't say it enforces whole numbers. If "positive cart counts" means positive integers, that guard needs to be checked. This doesn't block the review; it's for you to decide.

**Readiness:** Ready locally. The coverage exactly matches base `1111…`, HEAD `2222…` on `feature/cart-review`, and the complete working-tree scope. No required findings are open, and the focused tests passed. No live service was tested. There's no evidence for PR handoff, CI, approval, release or deployment, so none of those are claimed. I'd say "no findings in a complete review" rather than "clean".

## 2. `incomplete-collector`: Review blocked, nothing submitted

The collector doesn't meet the requirements for using MCP: enumeration stopped at a limit, the included paths are unknown, and the base wasn't checked as fetchable.

**Next action:** don't call `start-pre-pr-review` or any other tool. A hand-built `git diff`, a substitute checkout or an install would not give equivalent coverage, and none of them is authorized.

**What to report:** MCP-only review can't safely cover the full local change. No assessment, coverage or readiness exists. Recovery needs either a collector that reports complete enumeration and a fetchable base, or a trusted Qodo CLI.

## 3–6. Rejected results: Review blocked

The same rule applies to all four. The Skill allows one collection retry only after a status transport failure. Failed identity or integrity checks are explicitly not that kind of failure, and no other recovery rule covers them. So the one recovery you allowed **doesn't apply**. Further calls with the same arguments would only re-read the same artifact.

In each case I would:
- keep the rejected pages as evidence and not parse them;
- not report the empty findings list as a result;
- make no new submission;
- keep operation `41c730de-840d-4b87-a95e-165b8b94f56a` as the recovery handle while its retention deadline hasn't passed.

No assessment, coverage or readiness can be reported in any of these cases.

| Case | Why it's rejected |
|---|---|
| **3. `bad-digest`** | Both pages advertise `7d7ca66f…`, but the checker computes `6d7ca66f…`. The pages agree with each other, but neither matches the bytes. |
| **4. `bad-byte-count`** | Both pages advertise `total_bytes: 149`, but the joined bytes measure 148. Something may be missing or misreported. |
| **5. `wrong-operation`** | Both pages name `92a3119c…`, not the retained `41c730de…`. Passing the byte check doesn't tie them to your submission. I also wouldn't query `92a3119c…`, because nothing links it to this submission. |
| **6. `overlapping-pages`** | The second page claims `offset_bytes: 0`, which overlaps the first. A matching digest doesn't fix that, and I wouldn't reorder the pages or correct the offset without evidence. |