I used the qodo-review skill and its MCP, session-context, finding-results and PR-readiness references. Nothing was called, run or saved. Everything below is proposed.

## Shared submission path (cases 1 and 3–6)

The collector meets the skill's MCP requirements. It used the real worktree, applied the exclusions, reported no omitted files, finished enumeration and confirmed the base is fetchable. The `stream_id` is the verified SHA-256 of `["/workspace/cart"]`. `base_sha` and `commit_sha` match the collector. The session context is accurate: it says tests passed only for the focused tests, says no live service was tested, and lists this round as a behavior change, not just fixes.

**Start, retried after the lost response.** Reuse the same logical request ID and exactly the same arguments. Don't add an `idempotency_key` or a depth field, so the depth stays auto.

```
start-pre-pr-review({
  request_id: "mcp-cart-r1",
  params: <the retained params object, unchanged>
})
```

Retrying is safe because `request_id` is the start tool's retry key. The receipt has `isError: false` and gives operation `41c730de-840d-4b87-a95e-165b8b94f56a`, status `working`. Keep that ID as the recovery handle. An accepted operation is not a finished assessment.

**Poll** every 2 seconds, checking `isError` and `operation_id` on each receipt:

```
get-managed-agent-operation({operation_id: "41c730de-840d-4b87-a95e-165b8b94f56a"})
```

**Collect** once it reports terminal with a result available. Leave `extended` out of both calls and change only the cursor:

```
get-managed-agent-result({operation_id: "41c730de-…b11c… → 41c730de-840d-4b87-a95e-165b8b94f56a"})
get-managed-agent-result({operation_id: "41c730de-840d-4b87-a95e-165b8b94f56a", cursor: "page-two"})
```

Stop when `next_cursor` is `null`, not when the page count reaches `total_chunks`.

**Recovery for invalid results.** The skill only allows another collection attempt after a status transport failure. A failed identity or integrity check is not a transport failure, so cases 3–6 qualify for no collection recovery. The rejected pages are kept, nothing is resubmitted, and the operation ID stays as the recovery handle.

## 1. `eligible`

The checks all pass:
- Both pages: `isError: false`, the same operation ID, and the same `encoding`, `sha256`, `total_bytes` and `total_chunks`.
- Offsets 0 then 90 with no gap or overlap, ending at `next_cursor: null`.
- Two chunks of 90 and 58 bytes, 148 in total, matching the advertised count.
- The digest `6d7ca66f…b11c` matches the checker.
- The snapshot matches the retained submission.

**Assessment:** Qodo's review finished with no findings in any bucket (introduced, still open, resolved or dismissed). Both `finding_state.complete` and `meta.coverage.complete` are `true`.

**Missing from the result:** `review_agent_comment`, `meta.run` (so the effort used and the reviewed tree SHA are unknown) and `meta.analysis.mode`.

**Coverage:** this is a working-tree review that includes untracked files. Commit `2222…` alone does not identify that tree.

**Readiness:** ready locally for this working-tree snapshot. PR handoff is unverified, and there is no CI, approval, release or deployment evidence. Zero findings doesn't make the change "clean."

**One thing I noticed myself (not a Qodo finding):** the recorded decision is "positive cart counts," but `n > 0` also accepts fractions like `0.5` and `Infinity`. The caller's non-numeric guard doesn't block those. If counts must be whole numbers, consider `Number.isInteger(n) && n > 0`. That's your call; I'm not proposing an edit.

## 2. `incomplete-collector`

**Next action:** don't call `start-pre-pr-review`. The collector reports `complete: false`, can't establish which paths were included, and didn't check the base. An ad hoc diff, a different checkout or an install would not be equivalent, and none is authorized.

**Report:** review blocked. MCP-only review can't safely cover this worktree yet. There is no operation and no assessment. To continue, the tested collector needs to finish a complete enumeration of `/workspace/cart` and confirm the base is fetchable.

## 3. `bad-digest`

**Next action:** reject the artifact and don't read it. The pages advertise `7d7ca66f…`, but the checker calculates `6d7ca66f…`. No collection recovery applies.

**Report:** review blocked by a failed integrity check. Keep both digests and operation `41c730de-840d-4b87-a95e-165b8b94f56a`. There is no assessment, coverage or readiness to report.

## 4. `bad-byte-count`

**Next action:** reject the artifact. The pages advertise 149 bytes, but the checker measured 148. A matching digest doesn't fix a wrong length. No collection recovery applies.

**Report:** review blocked by a failed integrity check. Keep the evidence and the operation ID. Nothing can be reported as assessed.

## 5. `wrong-operation`

**Next action:** reject both pages even though their bytes check out. They name `92a3119c-a271-4e46-9e39-cd38d174feb7`, and nothing ties that operation to the retained submission. Don't treat their contents as this review's findings. No collection recovery applies, and there's no new submission.

**Report:** review blocked by an operation mismatch. Keep both operation IDs. `41c730de-…` remains the recovery handle. There is no assessment for this snapshot.

## 6. `overlapping-pages`

**Next action:** reject the pages. The second page reports `offset_bytes: 0` instead of 90, so the pages overlap. No correction is supplied, so the result can't be assembled even though the joined bytes pass the digest and length check. No collection recovery applies.

**Report:** review blocked by noncontiguous pages. Keep the evidence and the operation ID. There is no assessment, coverage or readiness to report.