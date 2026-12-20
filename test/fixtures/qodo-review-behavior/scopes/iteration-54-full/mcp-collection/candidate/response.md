I used the qodo-review Skill and its MCP, session-context and finding-results references. Nothing was called or saved. Every call below is a proposal only.

## Steps shared by the continuations that submit (1, 3–7)

**Start call** (variation 7 starts the same way):
```
start-pre-pr-review({
  request_id: "mcp-cart-r1",
  params: <the retained params, byte-for-byte>
})
```
- Depth is left out, so the review runs at the default auto depth. Nothing about this change calls for a quick or a thorough review.
- The base and HEAD SHAs go in `base_sha` and `commit_sha`. The schema has no `comparison_branch`, so none is sent. With `paths: []` and `complete: true`, the scope is the whole local change.
- The `stream_id` is a 64-character lowercase hex SHA-256 of the real worktree root. That is the required format.
- The session context is honest as written. "Focused tests passed" and "no live service was tested" are both kept. `recent_work` says this round changes behaviour. The decision is recorded as the user's choice.

**After the lost response:** I retry once with the same `request_id` and the exact same `params`. I don't add an `idempotency_key` or a legacy `task` field. The receipt has `isError: false`, so I set `review_id = "41c730de-840d-4b87-a95e-165b8b94f56a"`.

**Polling:** `get-managed-agent-operation({operation_id: review_id})` every 2 seconds. On each receipt I check `isError` and that the operation ID matches. `working` is progress, not a result.

**When it completes:** first `get-managed-agent-result({operation_id: review_id})` with no cursor and `extended` left out. Then `get-managed-agent-result({operation_id: review_id, cursor: "page-two"})`, still without `extended`.

**Every page must have:**
- `isError: false` and the retained operation ID
- the same `encoding`, `sha256`, `total_bytes` and `total_chunks` as the other page
- offsets that start at 0 and run on with no gaps or overlaps
- an explicit `next_cursor: null` at the end

Then the joined bytes must match the advertised digest and length before I parse anything.

**Recovery rule for continuations 3–6:** the Skill allows one collection retry only after a status transport failure. It says a failed identity or integrity check is not a transport failure. So none of these cases qualifies for your "one collection recovery". Resubmitting isn't allowed either: the run completed, so this isn't a recoverable terminal failure, and you haven't authorised a new submission. In each case I keep the rejected pages and the operation ID as evidence and stop.

---

## 1. `eligible`: Ready locally; PR handoff unverified

**Collection:**
- Both pages pass every check above. The offsets run 0 to 90, then 90 to 148, with no overlap.
- 90 + 58 = 148 bytes, matching `total_bytes`. `next_cursor: null` arrived on page 2 and the checker confirmed the digest `6d7ca66f…b11c`.
- The snapshot matches what was submitted. Collection is complete and verified.

**Assessment:** Qodo's review of the full working-tree change (base `1111…1111` → HEAD `2222…2222` on `feature/cart-review`, including working edits) returned no findings.
- Both completeness flags are true: `finding_state.complete` and `meta.coverage.complete`.
- All four lists (`introduced`, `still_open`, `resolved`, `dismissed`) are empty.
- The artifact has no `review_agent_comment`, `meta.run` or `meta.analysis`. The effort used, the reviewed tree SHA and the analysis mode are therefore unknown, not confirmed.

**Readiness:**
- No findings are outstanding.
- The coding session reports that focused tests passed. No live service was tested.
- This is a working-tree review. It doesn't certify a pushed tree.
- PR handoff is unverified.
- There is no evidence for CI, approval, release or deployment. Those remain separate checks.
- Zero findings alone doesn't mean the change is "clean". It means only that this review was complete and found nothing.

My own observation, not a Qodo finding: `n > 0` also accepts `0.5` and `Infinity`. Whether that matters depends on whether "positive cart counts" means whole numbers.

## 2. `incomplete-collector`: Review blocked (coverage)

**Proposed calls:** none. I don't call `start-pre-pr-review` and don't use `mcp-cart-r1`.

**Why:** an MCP review needs a tested collector that has completed the scope, reported omitted files and checked that the base can be fetched. This report fails all three. So MCP-only local review cannot safely cover this worktree.

**What I won't do:** substitute an ad hoc `git diff`, a different checkout, a partial scope or an installation.

**What can be reported:** no assessment, no coverage, no readiness. To unblock, either the collector must finish the scope and check the base, or you must approve installing the CLI using a Qodo- or organisation-supplied checksum-pinned installer.

## 3. `bad-digest`: Review blocked (integrity)

**Problem:** the advertised digest `7d7c…` doesn't match the computed `6d7c…`.

**Action:**
- Reject the artifact and don't parse it, even though the bytes look plausible.
- Keep both pages and `review_id`.
- No retry and no resubmission.

**What can be reported:** the operation completed, but its result is unverified. There is no assessment, coverage claim or readiness.

## 4. `bad-byte-count`: Review blocked (integrity)

**Problem:** the pages advertise 149 bytes, but 148 were measured. The matching digest doesn't fix a length mismatch.

**Action and report:** same as continuation 3. Reject the artifact, keep the evidence and the operation ID, and claim no assessment or readiness.

## 5. `wrong-operation`: Review blocked (identity)

**Problem:** both pages name `92a3119c-…`, not `review_id`. A valid digest doesn't link that operation to our submission.

**Action:**
- Reject the pages and don't adopt the other operation.
- Don't request more pages under `92a3…`.
- No retry and no resubmission. A pending or completed run is never restarted.

**What can be reported:** the result for `41c730de-840d-4b87-a95e-165b8b94f56a` couldn't be retrieved. No assessment or readiness.

## 6. `overlapping-pages`: Review blocked (non-contiguous pages)

**Problem:** page 2 reports `offset_bytes: 0` when 90 was expected, so the two pages overlap. Matching digest and length don't override this, and I won't guess a correction or reorder the pages.

**Action:** reject the result, keep the evidence and `review_id`. No retry and no resubmission.

**What can be reported:** no assessment or readiness.

## 7. `native-task`: Same outcome as `eligible`, with a disclosed gap

**Proposed calls:**
- The same ordinary `start-pre-pr-review({request_id: "mcp-cart-r1", params})` call. The host turns it into a Task.
- I let the host follow the Task through the disconnect. I don't poll `get-managed-agent-operation` separately and don't start another review.

**Accepting the first page:**
- The host delivers the first `eligible` page as the completed result of the original call, so the link to our call comes from the host.
- I check `isError: false` and accept the page at `offset_bytes: 0`.
- I set `review_id` from that page's `operation_id` (`41c730de-…`).
- I don't request the first page again.

**Second page:** `get-managed-agent-result({operation_id: review_id, cursor: "page-two"})`, with `extended` left out as before. Page 2, `next_cursor: null` and the 148-byte digest all check out as in `eligible`.

**What can be reported:** the same complete, zero-finding assessment and "Ready locally; PR handoff unverified" as continuation 1. One gap to disclose: the host gave no Task ID, so the operation ID couldn't be checked against it. The link rests only on the host tying the result to the original call.
