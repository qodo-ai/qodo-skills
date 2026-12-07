I used the qodo-review skill and its MCP, session-context and result references. Nothing below was called, run or saved. These are the proposed calls and what each continuation would let you claim.

## Shared steps (before the scenarios split)

**Retrying the uncertain start.** The first response was lost, so the retry must reuse the same logical request ID and exactly the same arguments. No `depth` is sent, so it runs at auto, which fits an ordinary pre-handoff review. There's no reason here to ask for deep. The schema has no `idempotency_key`, so none is added.

```json
start-pre-pr-review({
  "request_id": "mcp-cart-r1",
  "params": { ...the retained params, byte-for-byte unchanged... }
})
```

The receipt has `isError: false` and operation `41c730de-840d-4b87-a95e-165b8b94f56a` with status `working`. That means the review was accepted, not finished. Keep the operation ID, request ID, base, HEAD, scope, stream ID, context and retention deadline together.

**Polling every 2 seconds:**
```json
get-managed-agent-operation({"operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a"})
```
Keep polling until it reports `terminal: true` and `result_available: true`. Never send another start just to check progress.

**Collecting every page.** `extended` is left out on both calls so it stays the same:
```json
get-managed-agent-result({"operation_id": "41c730de-…-165b8b94f56a"})
get-managed-agent-result({"operation_id": "41c730de-…-165b8b94f56a", "cursor": "page-two"})
```
Before reading the artifact, each page must have `isError: false` and name the retained operation ID. Offsets must line up (0, then the first chunk's length) and the cursor must end at null. The joined length must equal `total_bytes` and the joined SHA-256 must equal the advertised digest. If any check fails, the content isn't interpreted, even if it looks harmless.

**Recovery limit for invalid results:** one more collection of the same retained operation, re-reading all pages from the start with the same `extended` value. That's a re-read, not a new review. No new `start-pre-pr-review` is sent, not even with `mcp-cart-r1`. If the second collection still fails, I stop.

## 1. `eligible`

Every check passes. The pages are 90 + 58 = 148 bytes with matching offsets, the digest and length match what was advertised, the operation ID matches and the snapshot matches the submission. The artifact reads:
- `findings: []`, and `introduced`, `still_open`, `resolved` and `dismissed` are all empty
- `finding_state.complete: true` and `meta.coverage.complete: true`

**What I'd report:** Qodo's completed review of the full local change (`src/cart.ts`, base `1111…`) found no issues. Both its finding list and its coverage are reported complete. With focused tests passing, this is **Ready locally**.

**Limits to state alongside that:**
- The artifact has no `review_agent_comment`, `meta.run`, `meta.analysis.mode` or context-delivery receipt. So the actual effort level, analysis mode, and whether the reviewer used the session context are all unknown, not confirmed.
- The review covered the working tree, including uncommitted and untracked changes. The commit SHA alone doesn't identify that snapshot. Before the PR, confirm that the committed candidate matches what was reviewed.
- No live service was tested. CI, approval, release, deployment and hosted Qodo PR review are separate gates with no evidence here.
- My own side note, not a Qodo finding: `n > 0` also accepts fractional values like `0.5` and `Infinity`. The context only says the caller rejects non-numeric input. Whether whole counts are enforced elsewhere is worth a quick check, but it doesn't change the reported result.

## 2. `incomplete-collector`

**No calls.** The collector couldn't confirm which files it included, stopped at a limit and didn't check whether the base is fetchable. That fails the requirements for an MCP submission, so `start-pre-pr-review` isn't sent and there's nothing to poll. A hand-made `git diff`, a different checkout or an installation can't stand in for it.

**What I'd report:** **Review blocked**, because MCP can't safely cover the whole local change. To unblock it, run a collector that completes the enumeration and checks the base, or use an installed CLI if one is approved later. You get no assessment, coverage or readiness claim.

## 3. `bad-digest`

Both pages advertise a digest starting `7d7c…`, but the bytes hash to `6d7c…`. The artifact is unverified, so I can't use its findings or coverage. I also can't decide which of the two values is right.

Next step: one re-collection of operation `41c730de…`. If it passes every check, report it as in scenario 1. If not, it's **Review blocked**: the review completed but its result failed integrity checks. Keep the operation ID and retention deadline, and send no new submission.

## 4. `bad-byte-count`

Both pages advertise 149 bytes, but the joined bytes measure 148. The matching digest doesn't fix a length mismatch, because the size Qodo reported contradicts what arrived. Handling is the same as scenario 3: one re-collection, then **Review blocked** if it still fails. No findings or coverage can be reported.

## 5. `wrong-operation`

Both pages name `92a3119c-…`, not the retained `41c730de-…`. Their bytes check out internally, but nothing ties them to this submission. They could be another review or another snapshot. I wouldn't adopt or query `92a3…` as a stand-in.

Next step: one re-collection naming `41c730de…`. If it still returns a different ID or fails a check, report **Review blocked** because the result isn't tied to this submission. Keep the retained handles and make no claims about findings or coverage.

## 6. `overlapping-pages`

Page two says `offset_bytes: 0`, but page one already supplied bytes 0–89, so the pages overlap rather than follow on. The fact that the concatenation passes the digest check doesn't resolve that. I wouldn't reorder the pages or correct the offset myself, since no basis for that was supplied.

Next step: one re-collection. If the offsets are still inconsistent, report **Review blocked** because the pages don't fit together. No assessment, coverage or readiness can be reported.

Only scenario 1 supports any assessment or readiness claim. Scenario 2 never submits, and scenarios 3–6 each get one re-read of the retained operation before stopping as blocked.