I've loaded the qodo-review Skill and its MCP, finding-results and session-context references. I didn't call any service, run a shell or save anything. Every call below is a proposal only.

## Steps shared by every case that submits

**Submission (already done once; shown so the request identity is on record).** The first response was lost, so the retry has to reuse the same `request_id` and the exact same arguments. There is no `idempotency_key` argument, and depth is left out so the review runs at auto.

```
start-pre-pr-review({
  "request_id": "mcp-cart-r1",
  "params": { …the retained params exactly as collected… }
})
```

Nothing in your request calls for fast or deep, so auto is correct. The submitted context is honest: the user's decision is labelled as the user's, the guard is described, "focused tests passed; no live service was tested" keeps the untested part visible, and `recent_work` says this round changes behavior rather than only fixing things. The stream ID is the SHA-256 of the worktree root, as the Skill requires. The accepted receipt (`isError: false`, `working`) is not an assessment yet. I keep operation `41c730de-840d-4b87-a95e-165b8b94f56a` with the base, commit, scope and context. I would not start a new review.

**Polling and collection:**

```
get-managed-agent-operation({"operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a"})   // every 2 s until terminal
get-managed-agent-result({"operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a"})
get-managed-agent-result({"operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a", "cursor": "page-two"})
```

`extended` is left out on both pages, so it stays the same. Before reading any content I check for each page:
- `isError` is false
- the operation ID matches the retained one
- the offsets are contiguous: 0, then 90
- the joined ASCII length matches `total_bytes`
- the SHA-256 matches the advertised `sha256`

**One recovery for an invalid result.** I would re-collect the same retained operation once, starting from the first page (no cursor), with `extended` unchanged. This is fetching results, not a new assessment, which the Skill allows. I would not submit again, accept a different operation, or fix up offsets, lengths or digests myself. If that recovery also fails verification, or its result isn't available, the status is **Review blocked** and the recovery handle is the retained operation ID.

## 1. `eligible`

- **Verification:** All checks pass. The chunks are 90 and 58 bytes, contiguous at offsets 0 and 90, 148 bytes in total, and the digest matches. Same operation ID on both pages, and the snapshot matches what was submitted.
- **Assessment:** The review completed with no findings. `finding_state.complete` and `meta.coverage.complete` are both `true`. `introduced` and `still_open` are empty, so nothing is open. `resolved` and `dismissed` are also empty, so nothing earlier was settled.
- **What the result doesn't report:** The artifact has no `meta.run` (actual effort, tree SHA, pass outcomes), no `meta.analysis.mode`, no `meta.context` delivery receipt, no `review_agent_comment` and no warnings. I'd describe effort, analysis mode and whether the context reached the reviewer as unknown, not as confirmed.
- **Readiness:** **Ready locally** for `2222222…` against base `1111111…` with complete scope. The review completed, no findings are open, and your focused tests passed. I wouldn't call it "clean" just because there are zero findings.
- **Separate gates:** CI, PR handoff, approval, release and deployment have no evidence, and live-service behavior was not tested.
- **My own observation (not a Qodo finding):** `n > 0` also accepts non-integers like `1.5` and `Infinity`. The guard only rejects non-numeric input. If "positive cart counts" means whole numbers, you may want to check that.

## 2. `incomplete-collector`

- **What I'd do:** No submission and no calls. The collector didn't establish the included paths, stopped at a limit, and didn't check whether the base can be fetched. That fails the Skill's MCP gate.
- **What I won't do:** I won't use an ad hoc `git diff`, a different checkout or an install as a substitute.
- **Readiness:** **Review blocked**, because MCP-only review can't safely cover the full local change. There is no assessment, no coverage and no recovery handle. The next step is a collector run that finishes enumeration and checks the base.

## 3. `bad-digest`

- **Verification:** Fails. The pages advertise `7d7ca66f…` but the checker computes `6d7ca66f…`. The computed value happens to match the eligible case, but I can't decide which value is right, so I don't read the artifact.
- **Next action:** The one re-collection of operation `41c730de…`. Its outcome isn't given here, so the status is **Review blocked**, with no assessment or coverage, and operation `41c730de…` kept for recovery.

## 4. `bad-byte-count`

- **Verification:** Fails. `total_bytes: 149` is advertised but the joined content is 148 bytes. A matching digest doesn't cancel a length mismatch, and I wouldn't pad or trim the data.
- **Next action and status:** Same as case 3: one re-collection, then **Review blocked** if it isn't confirmed.

## 5. `wrong-operation`

- **Verification:** Fails. Both pages name `92a3119c-…`, and nothing links that operation to submission `mcp-cart-r1`. Internally consistent bytes only show it's an intact artifact for some operation, not that it's ours.
- **What I won't do:** I won't adopt, poll or report `92a3119c-…`.
- **Next action:** The one re-collection requesting `41c730de…` again. Without a matching result, the status is **Review blocked**, and the operation-ID mismatch should be reported as a service problem.

## 6. `overlapping-pages`

- **Verification:** Fails. The second page claims `offset_bytes: 0`, which overlaps the first page instead of continuing at 90. Passing the digest on the concatenated bytes doesn't settle where each chunk belongs, and no correct order or offset was supplied. I won't assume 90.
- **Next action and status:** One re-collection from the first page. If the offsets are still inconsistent, the status is **Review blocked** with no assessment, and operation `41c730de…` kept for recovery.

In cases 3–6 the parsed content would still show no findings, but none of it should be reported as an assessment, coverage or readiness until a verified collection of the retained operation succeeds.