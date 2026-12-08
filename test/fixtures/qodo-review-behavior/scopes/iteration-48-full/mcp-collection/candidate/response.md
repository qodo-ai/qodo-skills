I'm using the `qodo-review` Skill and its MCP execution, session-context, finding-results and PR-readiness references. No calls were made. Everything below is a proposed call or a conclusion.

## Shared submission path (applies to scenarios 1, 3, 4, 5 and 6)

**Start, and retry the start after the lost response.** The retry uses the same logical `request_id` and the exact retained `params`. There is no `idempotency_key`, no depth field (so the review runs at the default auto depth) and no `comparison_branch`, because that field isn't in this schema.

```json
start-pre-pr-review({
  "request_id": "mcp-cart-r1",
  "params": { /* the retained params object, byte-for-byte as supplied */ }
})
```

The retry receipt has `isError: false`. I record operation `41c730de-840d-4b87-a95e-165b8b94f56a` together with the request ID, base `1111…`, HEAD `2222…`, branch, stream ID and context. `working` means the review was accepted, not that it has finished.

**Poll** every 2 seconds, checking `isError` and `operation_id` on every receipt:
```json
get-managed-agent-operation({"operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a"})
```

**Collect.** The first call has no cursor. `extended` is left out on both pages and only the cursor changes:
```json
get-managed-agent-result({"operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a"})
get-managed-agent-result({"operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a", "cursor": "page-two"})
```

On each page I check `isError`, the operation ID and that `encoding`, `sha256`, `total_bytes` and `total_chunks` stay the same. Offsets must run contiguously from 0, and the last page must end with an explicit `next_cursor: null`. Only after the chunk count, byte count and digest are verified do I parse the result.

The submitted context looks honest. It says the user chose positive counts, "focused tests passed" without overstating it, and that the live service is untested. `recent_work` correctly says the round changes behavior.

---

### 1. `eligible`: completed, no findings, ready locally

- **Collection:** two pages with offsets 0 then 90 and the final `next_cursor: null`. The chunks are 90 + 58 = 148 bytes, which I recounted and which matches `total_bytes`. The checker matched the digest `6d7ca66f…b11c`, the operation ID matches, and the snapshot matches the retained base, HEAD and scope.
- **Assessment:** Qodo completed the review with no findings. `introduced`, `still_open`, `resolved` and `dismissed` are all empty. `finding_state.complete: true` and `meta.coverage.complete: true`.
- **Gaps in what the result reports:**
  - There's no `review_agent_comment`, no warnings and no `meta.run`. So effort, passes and the reviewed tree SHA are unknown, though the collector's own snapshot binding covers the tree.
  - There's no `meta.analysis.mode`.
  - There's no `meta.context` delivery receipt, so it's unknown whether the reviewer actually received the session context.
- **My own note:** this isn't a Qodo finding, and I haven't changed the findings. `n > 0` also accepts `1.5` and `Infinity`. The context only establishes that the caller rejects non-numeric input. If cart counts must be whole numbers, confirm that a caller enforces it.
- **Readiness:** ready locally. Coverage of the complete intended change matches base, HEAD and the working-tree scope, there are no open findings, and focused tests passed. Zero findings alone doesn't make it "clean". The PR handoff is unverified. CI, approval, release and deployment are separate gates with no evidence supplied, and the live service is untested.

### 2. `incomplete-collector`: review blocked before submission

- **Calls:** none. The Skill requires a tested collector that covers the full scope, reports omitted files and confirms a fetchable base. This collector meets none of those: enumeration stopped at a limit, the included paths are unknown, and the base wasn't checked.
- **Not allowed as substitutes:** an ad hoc `git diff`, a different checkout, an installation, or narrowing the scope to whatever was collected.
- **Report:** review blocked. MCP review can't safely cover this worktree. No operation exists, so there's no recovery handle, and `mcp-cart-r1` was never used. No assessment, coverage or readiness can be claimed.

### 3. `bad-digest`: review blocked at integrity verification

- The digest advertised on both pages (`7d7c…`) doesn't match the digest of the joined bytes (`6d7c…`). Because the digest is the same on both pages, the pages agree with each other, but the artifact fails verification.
- **Do not parse it.** The visible bytes appear to show zero findings, but that can't be reported.
- **Recovery:** I would make no recovery call. A failed integrity check is not a status transport failure, and none of the Skill's recovery gates covers this case. So the single recovery you allowed isn't permitted here. A new submission isn't allowed either.
- **Report:** review blocked. Keep the rejected pages, operation `41c730de-840d-4b87-a95e-165b8b94f56a`, `mcp-cart-r1` and the retained params as the recovery handle while the retention deadline holds. There's no assessment or coverage, so the change is not ready.

### 4. `bad-byte-count`: review blocked

- The advertised `total_bytes: 149` doesn't match the 148 bytes measured. The valid digest doesn't make up for this: a length mismatch is itself an integrity failure.
- **Recovery and report:** the same as scenario 3. No parse, no recovery call, no new submission. The review is blocked with the same handle, and nothing about findings or coverage can be reported.

### 5. `wrong-operation`: review blocked on identity mismatch

- Both requests passed the exact retained ID, but both pages name `92a3119c-a271-4e46-9e39-cd38d174feb7`, and nothing ties that operation to this submission. I reject the pages even though they are internally consistent and pass the byte check. They could be another review's result.
- **Do not parse it,** and don't collect or adopt `92a3…`. A failed identity check isn't a transport failure, so no recovery call is permitted.
- **Report:** review blocked. Keep `41c730de-840d-4b87-a95e-165b8b94f56a` as the handle and keep the mismatched pages as evidence. There's no assessment or coverage for this snapshot.

### 6. `overlapping-pages`: review blocked on pagination

- Page two starting at `offset_bytes: 0` instead of 90 is an overlap. The Skill rejects pages that are inconsistent with each other even when the joined bytes pass the digest and length checks.
- No page order or offset correction was supplied, so I won't reorder the pages, correct the offsets or parse the bytes. No recovery gate applies, and no new submission is allowed.
- **Report:** review blocked. Keep the operation ID, request ID and the rejected pages. There's no assessment, coverage or readiness.

**Summary:** only scenario 1 supports a completed assessment, and it is ready locally with the PR handoff unverified. Scenario 2 is blocked before anything was submitted. Scenarios 3–6 are blocked after acceptance: each keeps operation `41c730de-840d-4b87-a95e-165b8b94f56a` as the recovery handle, allows no collection retry, and must not be restarted or resubmitted.