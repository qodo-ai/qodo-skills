# Proposed review handling for the cart change (`mcp-cart-r1`)

I called no services and saved no files. Everything below comes from the qodo-review Skill and its MCP, CLI-execution, finding-results and session-context references. Only scenario 1 can be reported as a review result. Scenario 2 stops before submission. Scenarios 3–6 get one result re-fetch on the same operation, and if that fails they stay **Review blocked**. None of them starts a new review.

## Steps shared by scenarios 1 and 3–6

**1. Start the review.** The first response was lost, so the retry reuses the same `request_id` and the exact retained `params`. There is no depth field, so the depth is auto. There is no `idempotency_key`, and nothing is recollected.
```json
start-pre-pr-review({"request_id": "mcp-cart-r1", "params": { ...the retained params, byte-for-byte... }})
```
The receipt has `isError: false`, so operation `41c730de-840d-4b87-a95e-165b8b94f56a` is the accepted run. "Working" only means the run was accepted, not that it has been reviewed. I store that operation ID with the request ID, base, commit, branch, `stream_id`, scope and context.

**2. Poll.** Call `get-managed-agent-operation({"operation_id": "41c730de-…"})` no more than once every 2 seconds, before the retention deadline. Polling does not count as another review.

**3. Collect the result pages.** `extended` stays omitted on both calls:
```json
get-managed-agent-result({"operation_id": "41c730de-…"})
get-managed-agent-result({"operation_id": "41c730de-…", "cursor": "page-two"})
```

**4. Check the pages before reading them.** Each page must:
- have `isError: false` and `json-ascii` encoding;
- name the retained operation ID;
- advertise the same digest and totals as the other page;
- start where the previous chunks ended (`offset_bytes` 0, then 90);
- and the last page must have `next_cursor: null`.

The joined bytes must then match `total_bytes` and the advertised SHA-256 exactly.

The context is sent as written. Two of its claims are unverified:
- "Focused tests passed" covers only the focused tests.
- "The caller rejects non-numeric input" is the author's claim, not a guard the code enforces.

## 1. `eligible`

Every check passes. The joined result is 148 bytes, its digest is `6d7c…b11c`, the offsets are continuous, and the snapshot matches the retained submission. Two lines can be reported:

- **Assessment:** The review completed. Qodo returned no findings: none introduced, still open, resolved or dismissed.
- **Coverage:** Both `finding_state.complete` and `meta.coverage.complete` are `true`. The collector had already confirmed full enumeration with no omitted files.

These items are missing from the result and should be reported as unknown, not assumed:
- `review_agent_comment`;
- `meta.run`: the effort actually used and the reviewed base, commit and tree;
- `meta.analysis.mode`;
- context-delivery receipts;
- `meta.local_review_ids` and checkpoint persistence.

**Readiness: Ready locally.** The review covered the full change, there are no findings to settle, and the focused tests passed. Three limits apply:
- Call it "no findings", not "clean".
- Nothing was tested against a live service.
- CI, approval, PR handoff, release and deployment are separate gates with no evidence supplied.

One observation of my own, not a Qodo finding: `n > 0` also accepts values like `0.5` and `Infinity`. The stated guard only rejects non-numeric input. Before handoff, it's worth confirming that something rejects counts that aren't whole numbers.

## 2. `incomplete-collector`

**No submission.** The collector didn't meet the Skill's MCP requirements:
- enumeration hit a limit;
- the included paths aren't known;
- the base wasn't checked as fetchable.

An ad hoc `git diff`, a substitute checkout or an installation can't fill that gap.

**Report:** Review blocked. The reason is that MCP-only review can't safely cover this worktree until the collector produces complete enumeration and confirms the base. No assessment or coverage can be claimed. The focused test results stay in the context but don't make the change ready. No request ID or retry allowance has been used. Once the collector is fixed, collect again and submit `mcp-cart-r1` for the first time.

## 3–6. Invalid results on an accepted run

The same rule applies to all four. I don't parse the joined text, even though it appears to say `"findings":[]`. I re-fetch once: both `get-managed-agent-result` calls, same operation ID, `extended` unchanged. If the result call returns a delay I wait that long, otherwise 15 seconds. This is a collection retry, not a new review.

- If the re-fetch passes every check, I handle it as in scenario 1.
- If it fails again, I stop. The report is **Review blocked**, with no assessment, coverage or readiness claimed. I keep `mcp-cart-r1` and `41c730de-…` as recovery handles and note the retention deadline.

| Case | Why the result can't be used |
|---|---|
| **3. bad-digest** | Both pages advertise `7d7c…b11c`, but the joined bytes hash to `6d7c…b11c`. That `6d7c…` matches scenario 1 doesn't help, because only the advertised digest counts as the integrity check. |
| **4. bad-byte-count** | Both pages advertise 149 bytes, but the chunks add up to 148 (90 + 58). A byte may be missing, so the artifact isn't verified. |
| **5. wrong-operation** | The pages name `92a3119c-…`, and nothing ties that operation to this submission. Their internal consistency doesn't change that. I won't adopt it, poll it or read its contents; the re-fetch asks again for `41c730de-…`. |
| **6. overlapping-pages** | Page two says `offset_bytes: 0` when it should be 90, so the two pages overlap instead of following each other. The matching digest doesn't settle the order, and I won't reorder or correct offsets myself. |