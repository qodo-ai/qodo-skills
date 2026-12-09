I used the qodo-review Skill and its MCP, session-context, finding-results and PR-readiness references. Nothing below was called, run or saved.

## Steps shared by every case

**Collector check.** MCP can't read the worktree, so the review may only go ahead with the tested collector. In your report the scope is complete, the safety exclusions were applied, no files were omitted and the exact base can be fetched. `stream_id` is the SHA-256 of `["/workspace/cart"]`, as the Skill requires. The session context keeps decisions, notes and recent work separate. It says "focused tests passed" and that no live service was tested, which is honest. No depth is sent, so the review runs at auto.

**Start, and the retry after the lost response.** Both calls are identical, with the same logical request ID and the exact retained arguments:

```
start-pre-pr-review({ request_id: "mcp-cart-r1", params: <retained params, unchanged> })
```

There is no `idempotency_key`, no depth field and no new request ID. The retry returned `isError: false` with operation `41c730de-840d-4b87-a95e-165b8b94f56a`, status `working`. That means the review was accepted, not that it finished.

**Polling.** Every 2 seconds:

```
get-managed-agent-operation({ operation_id: "41c730de-840d-4b87-a95e-165b8b94f56a" })
```

On each receipt, check `isError` and confirm the operation ID matches. Stop once a receipt shows `terminal: true` and `result_available: true`.

---

### 1. `eligible`

```
get-managed-agent-result({ operation_id: "41c730de-840d-4b87-a95e-165b8b94f56a" })
get-managed-agent-result({ operation_id: "41c730de-840d-4b87-a95e-165b8b94f56a", cursor: "page-two" })
```

`extended` is left out of both calls. Every check passes:
- Both pages have `isError: false` and the retained operation ID.
- Encoding, digest, `total_bytes` and `total_chunks` are the same on both pages.
- The offsets run 0 → 90, and 90 + 58 = 148, so there's no gap or overlap.
- The second page ends with `next_cursor: null`.
- 2 chunks were collected. The checker confirms digest `6d7ca66f…b11c` and 148 bytes.
- The snapshot matches the retained submission.

The assembled result has `findings: []` and every finding bucket (introduced, still open, resolved, dismissed) is empty. Both `finding_state.complete` and `meta.coverage.complete` are `true`.

**What I can honestly report:** Qodo's auto review of the working-tree change from base `1111…` to HEAD `2222…` on `feature/cart-review` completed with full coverage and no findings. Some information was not returned, so it stays unknown: `review_agent_comment`, `meta.run`, `meta.analysis.mode`, and any receipt showing the session context was delivered.

**Readiness: ready locally, with limits.** This was a working-tree review, so HEAD only links the snapshot; it doesn't certify a pushed tree. The PR handoff is unverified. There is no evidence for CI, approval, release or deployment. No findings doesn't mean "clean". The test result comes from your notes; I didn't see it independently.

**Something to confirm (my observation, not a Qodo finding):** `n > 0` accepts fractions such as `0.5`. The notes only say the caller rejects non-numeric input. If cart counts must be whole numbers, check that the caller enforces it.

### 2. `incomplete-collector`

**No calls.** The collector didn't finish listing files, can't say which paths it included, and didn't check the base. So it doesn't meet the Skill's requirements. I wouldn't send `mcp-cart-r1`, and I wouldn't use an ad hoc `git diff`, another checkout or an install instead.

**Report: review blocked.** MCP-only review can't safely cover this worktree. There is no assessment, coverage or readiness. To unblock it, the collector needs a complete run with the base check done.

### 3–6. Invalid results (shared outcome)

In each case I would reject the artifact before parsing it and keep the rejected pages as evidence. **I would make no recovery call.** The Skill allows one extra collection only after a status transport failure, and it says outright that a failed identity or integrity check is not one. No other recovery rule applies, and you haven't authorized a new submission.

**Report: review blocked.** Keep the handle (operation `41c730de-…`, request `mcp-cart-r1`, retention deadline) so a person can follow up. There is no assessment, no coverage claim and no readiness. I wouldn't interpret the JSON that came back.

| Case | Why it's rejected |
|---|---|
| 3. `bad-digest` | Both pages advertise `7d7c…`, but the checker calculates `6d7c…`. The bytes may look fine, but the artifact fails its own integrity claim. |
| 4. `bad-byte-count` | The pages advertise 149 bytes, but 148 were measured. The digest matching doesn't make up for the wrong length. |
| 5. `wrong-operation` | Both pages name `92a3119c-…`, not the retained `41c730de-…`. The pages agree with each other, but nothing ties them to this submission. I wouldn't adopt or collect `92a3…`. |
| 6. `overlapping-pages` | The second page's offset is 0, not 90, so the pages overlap. The Skill says to reject inconsistent pages even when the joined bytes pass the digest check. I wouldn't reorder or fix the offsets myself. |