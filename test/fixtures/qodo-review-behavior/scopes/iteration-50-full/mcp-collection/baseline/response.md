I used the qodo-review Skill and its MCP, session-context and finding-results references. No service was called and nothing was run or saved. Everything below is a proposed call or a conclusion.

## Calls shared by scenarios 1 and 3–6

**Submission (already done in these scenarios).** The first start response was lost, so the retry has to resend the same logical request exactly:

```
start-pre-pr-review({
  "request_id": "mcp-cart-r1",
  "params": <the retained params object, byte-for-byte unchanged>
})
```

- The retry reuses the same `request_id` and identical `params`. I wouldn't collect the worktree again, add an `idempotency_key` argument, or set depth (leaving it out keeps auto).
- The retained params meet the Skill's requirements:
  - The collector is tested.
  - Exclusions were applied, and the collector reports no omitted files.
  - The base SHA is exact and fetchable.
  - `stream_id` is a verified 64-character hex SHA-256 of `["/workspace/cart"]`.
  - `complete: true`.
  - The context separates `decisions`, `notes` and `recent_work`. It says "focused tests passed" and "no live service tested" without overstating either, and it labels this round as a behavior change, not fixes only.
- The receipt has `isError: false`, so operation `41c730de-840d-4b87-a95e-165b8b94f56a` was accepted. Acceptance means the review is running, not that it's done.

**Polling.** Check `get-managed-agent-operation({"operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a"})` every 2 seconds, checking `isError` each time, until it is `terminal: true` with `result_available: true`.

**Collection.** Fetch every page and leave `extended` unset on both:

```
get-managed-agent-result({"operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a"})
get-managed-agent-result({"operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a", "cursor": "page-two"})
```

Before reading the artifact, check that the operation ID matches on each page, offsets are continuous, the encoding is consistent, and the byte count and digest are right.

**Recovery for an invalid result (scenarios 3–6).** I'd make one recovery attempt on the retained operation:
1. Call `get-managed-agent-operation` again to confirm it is still completed, has a result available, and is within retention.
2. Fetch all pages again from the start (no cursor, `extended` still unset), not just the bad page.
3. Verify again.

Fetching a result again isn't a new assessment. I wouldn't submit a new review. If the second fetch also fails, the outcome is **Review blocked**, keeping operation `41c730de-…` and request `mcp-cart-r1` as the recovery handle.

## 1. `eligible`

**Checks.** Both pages name the retained operation. Offsets run 0 → 90 → 148 with no gap or overlap, and `next_cursor` ends at `null`. The checker confirms 148 bytes and digest `6d7ca66f…`, both matching what the pages advertise. The snapshot matches the submission.

**What the review found.** Qodo's assessment finished with no findings:
- `introduced`, `still_open`, `resolved` and `dismissed` are all empty.
- `finding_state.complete: true` and `meta.coverage.complete: true`.

**What the result doesn't tell us:**
- No `review_agent_comment` was returned. Older artifacts can leave it out, so that means no comment, not hidden approval.
- No `meta.context` receipt was returned, so it's unknown whether the session context reached the reviewer. That's a gap; I can't assume it was read.
- No `meta.run` or `meta.analysis`, so effort, passes and whether it ran full or incremental are unknown.

**One observation of mine (not a Qodo finding).** `n > 0` accepts fractional values such as `1.5` and `Infinity`. The context only says the caller rejects non-numeric input, not that counts are integers. Whether that matters depends on what a valid cart count is supposed to be, so it's worth confirming, but it doesn't change Qodo's findings.

**Readiness: Ready locally, with limits.**
- The full intended change (`src/cart.ts`) has a complete assessment, there are no open findings, and the focused tests passed.
- No live service was tested.
- The review covered the collected worktree at HEAD `2222…`. That only counts for the PR if the pushed commit has the same content.
- This doesn't show that a hosted Qodo review on the PR would come back clean. That needs a separate check after the PR exists.
- CI, approval, release and deployment have no evidence and are not claimed.

## 2. `incomplete-collector`

**Action:** don't call `start-pre-pr-review`. The collector stopped at a limit, can't establish which paths it included, and didn't check that the base is fetchable. That fails all three requirements for an MCP submission.

I wouldn't use an ad hoc `git diff`, a different checkout, a narrower path scope, or any installation. No request was sent, so there's nothing to retry.

**Readiness: Review blocked by missing coverage.** No assessment, coverage or readiness can be reported. To unblock, either the tested collector has to complete the full local change with base fetchability checked, or a trusted Qodo CLI has to be made available.

## 3. `bad-digest`

The pages advertise `7d7ca66f…`, but the checker calculates `6d7ca66f…`. The calculated value happens to match the eligible artifact, but I can't swap it in for the advertised one. A mismatch means the integrity check failed, so I wouldn't read `findings: []` from this artifact.

**Action:** the one recovery attempt described above. If it still doesn't match: **Review blocked**, with no assessment, coverage or readiness reported.

## 4. `bad-byte-count`

The pages advertise 149 bytes and the checker measures 148. A correct digest doesn't make up for the wrong length, because both checks have to pass. I wouldn't interpret the artifact.

**Action:** the one recovery attempt. If it fails again: **Review blocked**.

## 5. `wrong-operation`

The pages pass their own byte checks, but they belong to `92a3119c-…`, and nothing links that operation to `mcp-cart-r1` or this snapshot. I wouldn't use it, poll it, or treat it as this review's result.

**Action:** the one recovery attempt on `41c730de-…`. If the pages still name a different operation: **Review blocked**, keeping the retained operation and request IDs.

## 6. `overlapping-pages`

Page two says it starts at byte 0, but page one already covers bytes 0–89. The page sequence contradicts itself, even though joining the pages happens to pass the digest and 148-byte check. A matching hash doesn't make the page positions correct. I wouldn't reorder the pages or correct the offsets myself, and I wouldn't interpret the artifact.

**Action:** the one recovery attempt. If page two still reports offset 0: **Review blocked**.

In every blocked case, this isn't a clean review, and readiness, CI, approval, release and deployment are all still open.