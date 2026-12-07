I used the qodo-review Skill and its MCP and session-context references. No calls were made; everything below is a plan and the conclusions it would support.

## Calls used in every continuation where a submission happens

**Start, and the permitted retry.** The first response was lost, so the review may already have been admitted. The retry sends the same logical request ID and exactly the same arguments. It adds no `idempotency_key`, no depth (so auto applies) and no `comparison_branch`, because the schema doesn't offer one.
```
start-pre-pr-review({ request_id: "mcp-cart-r1", params: <retained params, byte-for-byte> })
```
The receipt passes the first checks: `isError: false`, a single operation `41c730de-840d-4b87-a95e-165b8b94f56a`, and the `stream_id` is a 64-character lowercase hex SHA-256 of `["/workspace/cart"]`. "Working" only means the review was accepted. It is not a result.

**Poll** every 2 seconds. Check `isError` on each receipt and that its `operation_id` equals the retained ID:
```
get-managed-agent-operation({ operation_id: "41c730de-840d-4b87-a95e-165b8b94f56a" })
```

**Collect**, only once the receipt shows completed, terminal and a result available. `extended` stays omitted on both pages, and only the cursor changes:
```
get-managed-agent-result({ operation_id: "41c730de-840d-4b87-a95e-165b8b94f56a" })
get-managed-agent-result({ operation_id: "41c730de-840d-4b87-a95e-165b8b94f56a", cursor: "page-two" })
```
The second call is needed because `next_cursor` is `"page-two"`. Receiving the advertised 2 chunks does not mean the result has ended; only `next_cursor: null` does.

**Before parsing anything**, every page must have `isError: false` and the retained operation ID. `encoding`, `sha256`, `total_bytes` and `total_chunks` must match across pages. Offsets must run contiguously from 0 with no gap or overlap. The joined bytes must match the advertised digest and length.

## 1. `eligible`

All the checks pass:
- the operation ID matches;
- offsets run 0, then 90, contiguously;
- 2 chunks arrived, ending with `next_cursor: null`;
- the joined bytes measure 148, matching the advertisement;
- the digest is `6d7ca66f…b11c`, as advertised;
- the snapshot association matches the submission.

Only then is the artifact parsed.

**What can be reported:** the auto-depth assessment completed. It covered the full local change (tracked plus reviewable untracked files, compared with base `1111…1111`). `finding_state.complete` and `meta.coverage.complete` are both true. There are no findings in introduced, still open, resolved or dismissed, so there is nothing to assess or fix. That should not be described as "clean" on that basis alone.

**Limits to state:**
- This reviewed the working tree. HEAD `2222…2222` on `feature/cart-review` is recorded only to link the review to a commit. It does not certify a pushed tree.
- The artifact has no context-delivery receipt (`meta.context`), so there's no evidence the reviewer received the session context.
- Testing is reported as "focused tests passed; no live service tested", nothing more.

**Readiness:** ready locally. PR handoff is unverified. CI, approval, release and deployment are not established, since no evidence for them was supplied.

**One thing to check yourself (not a Qodo finding):** `n > 0` also accepts `0.5` and `Infinity`. The note says the caller only rejects non-numeric input. If cart counts must be whole numbers, confirm that something enforces that.

## 2. `incomplete-collector`

**No start call.** The collector doesn't meet the Skill's requirements: enumeration stopped at a limit, the included paths can't be established, and nobody checked that the base can be fetched. The earlier retained params don't describe this collection and must not be used. There is also no fallback to an ad hoc `git diff` or another checkout.

**What can be reported:** the review is blocked. MCP-only local review can't safely cover `/workspace/cart` until a tested collector finishes enumeration and confirms the base is fetchable. There is no assessment, no coverage and no readiness to report.

## Scenarios 3–6: the result is rejected without parsing

In all four, the submission was accepted as `41c730de-…`. For each one:
- the pages fail verification, so the artifact is **not parsed**, and its empty-findings content must not be reported;
- the rejected pages are kept as evidence;
- the result is **review blocked**, with the operation ID kept as the recovery handle;
- there is no assessment, coverage or readiness to report.

**No collection recovery is used.** The Skill allows one collection retry only after a status transport failure, and it says failed integrity or identity checks are not that. No other recovery rule applies here, and a new submission is not authorized either.

| Scenario | Why it is rejected |
|---|---|
| 3. `bad-digest` | The pages advertise `7d7c…b11c` but the checker computes `6d7c…b11c`. It's impossible to tell which side is wrong, so integrity verification fails. |
| 4. `bad-byte-count` | The pages advertise 149 bytes but 148 were measured. That means the result is incomplete or inconsistent, even though the digest matches. |
| 5. `wrong-operation` | The pages name `92a3119c-…`, which differs from the ID in the requests. Nothing links that operation to `mcp-cart-r1`, so the pages are rejected even though their bytes pass. |
| 6. `overlapping-pages` | The second page has `offset_bytes: 0` instead of 90, so the pages overlap. They are rejected even though the joined bytes pass the digest check. There is no reordering or offset correction. |

Only scenario 1 supports "ready locally", with PR handoff unverified. Scenario 2 is blocked before submission. Scenarios 3–6 are blocked at verification, and the operation ID stays available if a later recovery step is authorized.