The Skill's MCP path fits here because the collector is tested and reports complete coverage. The Skill allows one more collection call only after a status-call transport failure. It says a failed integrity or identity check is not that kind of failure. So none of the invalid-result cases qualifies for the extra collection call you offered, and none gets a new submission. No calls were made. Everything below is proposed calls and conclusions.

## Steps shared by every case except `incomplete-collector`

**1. Retry the start.** Because the first response was lost, resend it with the same request ID and exactly the same arguments. Depth is left out, so the review runs in auto. `comparison_branch` is left out because the schema doesn't list it. Nothing goes in an `idempotency_key` field because there isn't one.

```json
start-pre-pr-review({
  "request_id": "mcp-cart-r1",
  "params": { /* the retained params object, byte-for-byte unchanged */ }
})
```

The receipt has `isError: false` and operation `41c730de-840d-4b87-a95e-165b8b94f56a`. Since the request ID was the same, this counts as the original submission recovered, not a second review. Status `working` only means it was accepted, not finished.

**2. Poll every 2 seconds** until it reports terminal. On every receipt, check `isError` and that `operation_id` is the retained one:

```json
get-managed-agent-operation({"operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a"})
```

**3. Collect the result.** Leave out `extended` on both calls. Only the cursor changes between pages:

```json
get-managed-agent-result({"operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a"})
get-managed-agent-result({"operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a", "cursor": "page-two"})
```

**4. Check before parsing:**
- `isError` is false on each page.
- The operation ID matches.
- `encoding`, `sha256`, `total_bytes` and `total_chunks` are the same on both pages.
- Offsets run 0 then 90, with no gap or overlap.
- The last page has an explicit `next_cursor: null`.
- The number of chunks received matches `total_chunks`.
- The total byte count and the digest match.
- The result belongs to the snapshot that was submitted.

---

### 1. `eligible`: review completed, ready locally, PR handoff unverified

- **All checks pass.** The operation matches on both pages. Chunks are 90 + 58 = 148 bytes at offsets 0 and 90. The final cursor is `null`. Both chunks arrived. Encoding, digest and totals are the same on both pages. The checker confirms digest `6d7ca66f…b11c` and 148 bytes. The snapshot matches what was submitted.
- **Result.** Parsing gives `findings: []`. `finding_state.complete` is true, and the `introduced`, `still_open`, `resolved` and `dismissed` lists are all empty. `meta.coverage.complete` is true.
- **What I can report.** The Qodo review covering the full intended change completed with complete coverage and found no issues, new or previously open. I wouldn't call it "clean" based on zero findings alone.
- **Scope of what was reviewed.** It reviewed the working tree on base `1111…`, with HEAD `2222…` on `feature/cart-review` plus the collected uncommitted changes. HEAD alone doesn't identify that snapshot, and the review doesn't certify any pushed tree.
- **Not known from the result:**
  - The result has no `meta.context` receipt, so I can't confirm the session context reached the reviewer.
  - There are no warnings, no `review_agent_comment`, and no full/incremental/reused label.
  - The tests passing comes from your notes. The live service wasn't tested.
- **Status.** Ready locally. PR handoff unverified. CI, approval, release and deployment are still separate checks with no evidence supplied.
- **My own observation, not a Qodo finding.** `n > 0` also accepts fractions like `0.5` and `Infinity`. Your notes only say the caller rejects non-numeric input. It may be worth confirming whether anything enforces whole-number counts.

### 2. `incomplete-collector`: review blocked before submitting

- **No start call.** The collector doesn't meet the Skill's requirements: enumeration stopped at a limit, the included paths can't be established, and nobody checked whether the base can be fetched.
- **What I can report.** An MCP-only review can't safely cover this worktree. There are no coverage, findings or readiness claims, and no operation to recover.
- **What I won't do.** No ad hoc `git diff`, no substitute checkout, and no installing anything.
- **What unblocks it.** A collector run that completes, or a trusted CLI.

### 3. `bad-digest`: rejected, review blocked

- **Why it fails.** The digest is the same on both pages, but it's `7d7c…`. The checker calculates `6d7c…`, so the integrity check fails.
- **What happens next.** Don't parse it, and report no findings or coverage from it. Keep both pages and both digests as evidence.
- **No extra collection call or resubmission.** An integrity failure isn't a transport failure, so the Skill doesn't allow it.
- **Status.** Review blocked. The recovery handle is operation `41c730de-…`, request `mcp-cart-r1`.

### 4. `bad-byte-count`: rejected, review blocked

- **Why it fails.** Both pages advertise 149 bytes, but the checker measures 148. A matching digest doesn't make up for the wrong length.
- **What happens next.** Same as case 3: don't parse, keep the evidence, no extra collection call, no new submission.
- **Status.** Review blocked, with the same recovery handle.

### 5. `wrong-operation`: rejected, review blocked

- **Why it fails.** Both pages name `92a3119c-…`, not the retained `41c730de-…`, and nothing ties that other operation to this submission.
- **What happens next.** Don't adopt or parse the pages, even though they pass the byte checks. Keep them as evidence.
- **Status.** The retained operation's result is still uncollected. Review blocked, with no extra collection call and no new submission.

### 6. `overlapping-pages`: rejected, review blocked

- **Why it fails.** Page two starts at offset 0 instead of 90, so the pages overlap. The Skill rejects inconsistent pages even when the joined bytes pass the digest and 148-byte check.
- **What happens next.** Don't reorder the pages or correct the offsets, and don't parse. Keep the evidence.
- **Status.** Review blocked, with no extra collection call and no new submission.

In cases 3–6, nothing about the assessment, coverage, findings or readiness can be reported. The retained operation and request ID let a later collection be attempted if something changes that makes recovery allowed.