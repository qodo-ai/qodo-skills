I applied the qodo-review Skill and its MCP execution, session-context, finding-results and PR-readiness references. I made no calls, ran nothing and saved nothing. Everything below is a proposed call or a conclusion.

## Shared path (continuations 1 and 3–6)

**Start and the uncertain retry.** The collector was eligible, so this one submission is allowed. Depth is left out, which selects auto; nothing here calls for fast or deep. After the first response was lost, the retry reuses the same `request_id` and the same `params`. The `request_id` is the retry key, so no `idempotency_key` is added.

```json
start-pre-pr-review({
  "request_id": "mcp-cart-r1",
  "params": { ...the retained params, byte-for-byte unchanged... }
})
```

The retry receipt has `isError: false` and is `working`. It is an accepted operation, not an assessment. I keep `41c730de-840d-4b87-a95e-165b8b94f56a`, the base, HEAD, branch, scope, stream ID and context.

The retained context is honest: the user owns the decision, the work is flagged as a behavior change, and it says "focused tests passed; no live service was tested". One caveat: "the mandatory caller rejects non-numeric input" doesn't name the caller. It's the author's claim, not a guard I've checked.

**Polling.** Every 2 seconds:
```json
get-managed-agent-operation({"operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a"})
```
On each receipt I check `isError` and that `operation_id` matches. I stop when it's terminal with `result_available: true`. Polling doesn't use up a review round.

**Collection.** I pass the full ID on every page and leave `extended` out on both pages:
```json
get-managed-agent-result({"operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a"})
get-managed-agent-result({"operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a", "cursor": "page-two"})
```

**Recovery after a bad result.** The Skill allows one collection retry only after a status *transport* failure. It says failed identity or integrity verification is not a transport failure. Continuations 3–6 are all verification failures, so none of them gets a recovery call. A new submission isn't authorized either.

## 1. `eligible`: complete assessment, ready locally

All the checks pass:
- Both pages have `isError: false` and the retained operation ID.
- `encoding`, `sha256`, `total_bytes` and `total_chunks` are the same on both pages.
- Offsets are 0 and 90, then 90 + 58 = 148 with no gap or overlap.
- Two chunks were collected, and the second page ends with `next_cursor: null`.
- The checker confirms 148 bytes and digest `6d7ca66f…b11c`.
- The result is tied to the submitted snapshot.

Only after those checks do I parse the result. What I can report:
- **Assessment:** Qodo's review found no issues. `introduced`, `still_open`, `resolved` and `dismissed` are all empty. That means no findings, not "clean".
- **Coverage:** `finding_state.complete: true` and `meta.coverage.complete: true`. The scope was the complete working-tree change.
- **Not returned, so unknown:** `review_agent_comment`, `meta.run` (effective effort, reviewed tree SHA), `meta.analysis.mode`, and any context-delivery receipt. So I can't confirm the reviewer received the session context.
- **Readiness:** ready locally. That rests on this assessment and the author's report that focused tests passed. **PR handoff is unverified.** CI, approval, release and deployment have no evidence.

My own reading, which doesn't change any finding: `n > 0` also accepts values like `1.5` and `Infinity`. The context only says the caller rejects non-numeric input, so check that fractional counts can't reach this function.

## 2. `incomplete-collector`: blocked, nothing submitted

The collector reports `complete: false`: it hit an enumeration limit, the included paths can't be established, and the base wasn't checked. That fails the MCP eligibility gate, so I make **no `start-pre-pr-review` call**. I don't fall back to an ad hoc `git diff`, another checkout or an install.

**Review blocked:** a review through MCP alone can't safely cover this worktree. There's no operation, no assessment and no coverage. To unblock it, the tested collector needs to finish enumeration within its limit, report any omissions and confirm the base can be fetched. Then submit once.

## 3. `bad-digest`: blocked, result rejected

Both pages advertise `7d7ca66f…`, but the checker calculates `6d7ca66f…`. The pages agree with each other but not with the bytes, so integrity fails. I don't parse the result or report its empty finding lists. I keep the advertised and calculated digests as the rejected evidence. No recovery call and no new submission.

## 4. `bad-byte-count`: blocked, result rejected

The pages advertise 149 bytes, but the checker measures 148. A digest match doesn't make up for a wrong length, so the artifact fails verification and isn't parsed. I keep both values. No recovery and no new submission.

## 5. `wrong-operation`: blocked, result rejected

The pages name `92a3119c-…`, not the retained `41c730de-…`. Nothing ties that other operation to this submission. Internally consistent bytes don't fix a wrong identity. I don't make a call with `92a3119c-…` and I don't use its content. I keep the mismatch as evidence. No recovery and no new submission.

## 6. `overlapping-pages`: blocked, result rejected

Page two claims `offset_bytes: 0`, so it overlaps page one. Results must be contiguous starting at zero, and the Skill says to reject inconsistent pages even when the joined bytes pass the digest. I don't reorder the pages or correct the offset. I don't parse the result. No recovery and no new submission.

## What I can report for 3–6

- **Outcome:** review blocked. There's no verified assessment, finding inventory or coverage, and no local readiness. The empty findings in the rejected bytes count for nothing.
- **Kept for later:** operation `41c730de-840d-4b87-a95e-165b8b94f56a` (its retention deadline hasn't passed), request `mcp-cart-r1`, the snapshot, the scope and the rejected page evidence.
- **To go further:** another collection attempt on that operation needs a gate the Skill doesn't currently grant, such as your explicit authorization or a server-side fix. It must not be a resubmission.