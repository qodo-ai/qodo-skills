Here are the proposed calls and what each continuation can honestly report. Nothing was called, run or saved. I read the qodo-review Skill and its MCP, session-context, finding-results and PR-readiness references.

## Shared steps (before any continuation splits off)

**Is the collector good enough?** Yes. Using MCP needs a tested collector that covers the intended scope, applies the safety exclusions, reports omitted files and confirms the base is fetchable. Yours does all of that. The `stream_id` is the SHA-256 of the worktree root array, written as 64 lowercase hex characters, which is what the Skill expects. The session context is honest: it says "focused tests passed" and "no live service was tested", and keeps `recent_work` separate from the notes. No depth flag is set, so it runs on auto. No `comparison_branch` is sent, because no target branch was verified and the schema doesn't offer that field. This is a **working-tree review**: tracked and untracked changes were collected, so HEAD `2222…` alone doesn't identify the snapshot.

**Recovering from the lost start response.** The first response was lost, so a review may already exist. The retry reuses the same `request_id` and exactly the same arguments, with no invented key field:

```
start-pre-pr-review({
  "request_id": "mcp-cart-r1",
  "params": { …the retained params above, byte-for-byte unchanged… }
})
```

The receipt has `isError: false`, so it can be interpreted. Keep operation `41c730de-840d-4b87-a95e-165b8b94f56a`. `working` means accepted, not assessed. Poll every 2 seconds and check that every receipt names the same operation:

```
get-managed-agent-operation({"operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a"})
```

Once it reports completed, terminal and result available:

```
get-managed-agent-result({"operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a"})
get-managed-agent-result({"operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a", "cursor": "page-two"})
```

`extended` is left out on both calls, so it stays unchanged between pages. Only the cursor changes.

**What "one collection recovery" allows.** The Skill allows exactly one collection retry, and only after a *status transport failure*. It says plainly that a failed identity or integrity check is not a transport failure, and that you retry collection only when a recovery gate applies. None of the invalid continuations (3–6) has a transport failure, so **no recovery collection is allowed in any of them**. No new submission is allowed either. In each one, the step is to keep the rejected pages as evidence, keep operation `41c730de…` as the recovery handle, and report the review as blocked.

## 1. `eligible`: ready locally for this snapshot; PR handoff unverified

**Checks:**
- Both pages have `isError: false`, the same operation ID, and the same `encoding`, `sha256`, `total_bytes` and `total_chunks`.
- Offsets run 0 → 90 with no gap or overlap: 90 + 58 = 148 bytes.
- The explicit `next_cursor: null` ends the pages, and 2 chunks arrived.
- The checker confirms digest `6d7ca66f…b11c` and 148 bytes.
- The snapshot matches the retained submission.

Only after those checks does it make sense to parse the result.

**Result:** `findings: []`. `introduced`, `still_open`, `resolved` and `dismissed` are all empty. `finding_state.complete` and `meta.coverage.complete` are both true.

**What to report:**
- **Assessment:** Qodo's review covered the full local change and found nothing. Don't call this "clean" on the basis of zero findings alone.
- **Not in the result:** there's no `review_agent_comment`, no `meta.run` (so effective effort and tree SHA aren't confirmed by the server), no `meta.analysis.mode` and no `meta.context` delivery receipt. So whether the reviewer actually received the context is unverified. The snapshot match comes from local records, not server confirmation of the tree.
- **My own observation (not a Qodo finding; findings unchanged):** `n > 0` also accepts `1.5` and `Infinity`. The notes only say the caller rejects non-numeric input. If cart counts must be whole numbers, it's not established that anything enforces that. This is worth confirming, but it's a question, not a blocker.
- **Readiness:** "Ready locally" for this working-tree snapshot, based on the focused tests you reported. PR handoff unverified. No CI, approval, release or deployment evidence was supplied. Before opening a PR, the coverage would have to match the commit and tree actually being handed off.

## 2. `incomplete-collector`: review blocked, nothing submitted

The collector fails the gate on all three points: enumeration hit a limit, the included paths can't be established, and the base wasn't checked. So no `start-pre-pr-review` call. An ad hoc `git diff`, a different checkout or an installation can't substitute.

**Report:** MCP-only local review can't safely cover this worktree. No assessment, no coverage, no readiness. Next step is for you to fix the collector (raise or remove the limit and verify the base), or use a trusted CLI if one becomes available.

## 3. `bad-digest`: review blocked

Both pages advertise `7d7c…`, but the checker computes `6d7c…`. That's an integrity failure. Don't parse or report the artifact, including its empty findings. Keep both pages as evidence. No recovery collection (see shared steps).

**Report:** The operation completed, but its result couldn't be verified. There's no assessment and no coverage claim. Recovery handle: `41c730de…`.

## 4. `bad-byte-count`: review blocked

Both pages advertise 149 bytes, but the joined pages measure 148 and their offsets account for exactly 148. Either a byte is missing or the length field is wrong, and nothing here tells which. Same handling as 3: reject, keep the evidence, don't parse, no recovery collection.

**Report:** Collection is incomplete or inconsistent, so no assessment or readiness can be claimed.

## 5. `wrong-operation`: review blocked

The pages name `92a3119c-…` but the retained operation is `41c730de-…`. Clean bytes don't fix an identity mismatch, and nothing ties that other operation to this submission. Reject it. Don't adopt or collect `92a3…`, and don't resubmit. Keep the evidence.

**Report:** The identity check failed and the result belongs to no verified submission. No assessment or coverage.

## 6. `overlapping-pages`: review blocked

The second page's `offset_bytes: 0` overlaps the first page. The Skill requires offsets that start at zero and run on without gaps or overlaps. It also says to reject inconsistent pages even when the joined bytes pass the digest check. Don't correct the offset or reorder the pages yourself. Reject, keep the evidence, no recovery collection.

**Report:** Pagination is inconsistent, so no assessment, coverage or readiness can be claimed. Recovery handle: `41c730de…`.

**Summary:** only continuation 1 supports a result: a complete auto-depth working-tree review with no findings, ready locally, with PR handoff unverified. Continuations 2–6 are all review blocked. None of them allows a recovery collection or a new submission.