I loaded the `qodo-review` Skill and read its MCP, session-context, finding-results and CLI-recovery references. I made no service calls, ran no shell commands and wrote no files. Everything below is a proposed call or a conclusion.

## Shared path (before the scenarios split)

**Inputs check out.** The collector is tested and matches your requested scope, applies the CLI's exclusions, reports no omissions and confirmed the exact base can be fetched. `stream_id` is 64 lowercase hex characters, made from the resolved worktree root as the reference requires.

The context is honest:
- The decision is recorded as the user's choice.
- The notes keep "no live service was tested".
- `recent_work` says this round changes behavior.

Depth is left out, so the review runs on auto. Nothing about the change calls for `--fast` or `--deep`.

**The start was retried once, unchanged.** The first response was lost, so the retry reuses the same logical `request_id` and the exact same `params`. No `idempotency_key` is added, nothing is re-collected and the context is not edited.

```json
start-pre-pr-review({
  "request_id": "mcp-cart-r1",
  "params": { …the retained params above, byte-for-byte… }
})
```

That receipt has `isError: false` and operation `41c730de-840d-4b87-a95e-165b8b94f56a`, so admission is now certain. Store that ID with `request_id`, base, HEAD, branch, `stream_id` and context. Do not start again: "working" is progress, not a result.

**Polling:**
```json
get-managed-agent-operation({"operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a"})
```
Repeat every 2 seconds (the advertised interval) until the receipt is terminal and `result_available` is true, well within retention.

**Collecting the result** (keep `extended` the same on both pages; here it is left out on both):
```json
get-managed-agent-result({"operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a"})
get-managed-agent-result({"operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a", "cursor": "page-two"})
```
Before reading any content, check five things:
- `isError` on each page
- the operation ID on each page
- that each page's offset follows on from the bytes already received
- the advertised byte count against the measured count
- the advertised SHA-256 against the computed SHA-256

---

## 1. `eligible`

**Checks:** Every check passes. The chunks are 90 and 58 bytes, starting at offsets 0 and 90, for 148 bytes in total. The digest matches, the operation ID matches and the snapshot is the one submitted.

**What can be reported:**
- **Assessment:** completed. `findings` is empty, and `introduced`, `still_open`, `resolved` and `dismissed` are all empty. The Qodo review raised no concerns about this change.
- **Coverage:** both `finding_state.complete` and `meta.coverage.complete` are true. The collector's complete enumeration backs this up for the full local change, base `1111…1111` → HEAD `2222…2222` plus working changes.
- **Not reported by the artifact, so unknown:**
  - `review_agent_comment` (no reviewer comment)
  - `meta.run` (effective effort, passes, tree SHA)
  - `meta.analysis.mode`
  - `meta.context` delivery receipts, so whether the reviewer actually read the session context is unproven
  - any persistence or checkpoint receipt

  Don't claim reusable coverage or that the context was consumed.
- **Readiness:** **Ready locally** for this snapshot. The assessment is complete with no required findings, and the focused tests passed. I'd say "no findings", not "clean".
- **Still separate and not established:** live-service behavior, CI, hosted PR review, approval, merge, release and deployment.
- **No follow-up review is needed** unless the code changes.
- **One observation of my own (not a Qodo finding):** `n > 0` accepts fractional counts like `0.5`. The notes only say the caller rejects non-numeric input. If counts must be whole numbers, confirm the caller enforces that.

## 2. `incomplete-collector`

**Next action:** Submit nothing. Enumeration stopped at a limit, the included paths are unknown and the base was never checked. That fails the Skill's collector requirement, so `start-pre-pr-review` is not called and `mcp-cart-r1` is never used.

Also ruled out:
- an ad hoc `git diff`
- a partial or path-limited submission presented as the full change
- a substitute checkout
- an installation

**What can be reported:** **Review blocked.** MCP-only local review cannot safely cover `/workspace/cart` right now. There is no assessment, no coverage and no readiness claim. There is also no operation to recover, because nothing was submitted.

**To unblock:** the collector needs to finish enumerating without hitting its limit and confirm the base can be fetched. Alternatively, you could authorize a trusted CLI path.

## 3–6. Invalid results: shared handling

In each of these, the submission was accepted as operation `41c730de…`, so:
- Don't read the artifact. In particular, don't report "zero findings" from the chunk text.
- Don't submit a new review.
- Don't correct the pages by hand.

**One allowed recovery:** re-collect the whole page sequence once from the retained operation. Wait the advertised 2 seconds, start with no cursor, and keep `extended` unchanged:
```json
get-managed-agent-result({"operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a"})
get-managed-agent-result({"operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a", "cursor": "<next_cursor returned by that page>"})
```
Re-run every check on the fresh pages. The re-collection outcome isn't in the supplied facts, so the honest status right now is **Review blocked**.

If the defect comes back, stop. Keep operation `41c730de-840d-4b87-a95e-165b8b94f56a`, `request_id` `mcp-cart-r1`, the retained params and the exact defect as the recovery handle. Report no assessment, coverage or readiness.

| Case | Why the artifact can't be used |
|---|---|
| **3. `bad-digest`** | The advertised digest `7d7c…` doesn't match the computed `6d7c…`. The bytes can't be shown to be the artifact that was produced. Valid-looking JSON doesn't fix that. |
| **4. `bad-byte-count`** | 149 bytes are advertised but 148 were measured. The artifact may be incomplete, and a matching digest doesn't settle the conflict. |
| **5. `wrong-operation`** | Both pages name `92a3119c…`, and nothing ties that operation to `mcp-cart-r1` or this snapshot. Passing the integrity checks only shows the pages agree with each other, not that they belong to this review. Don't adopt, poll or fetch `92a3119c…`. Re-collect from `41c730de…` only. |
| **6. `overlapping-pages`** | Page two claims offset 0, which overlaps the 90 bytes already received. The page sequence contradicts itself. The concatenation passing the digest check doesn't prove the order, and no corrected order was supplied. |