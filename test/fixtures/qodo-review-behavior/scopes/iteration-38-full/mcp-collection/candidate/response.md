I loaded the `qodo-review` Skill and read its MCP, session-context, finding-results and PR-readiness references. Below are the proposed calls and what each continuation lets me honestly report. I called nothing.

## Shared path (continuations 1 and 3–6)

**Start, with retry after the lost response.** The retry reuses the same logical request ID and exactly the same arguments. I don't add a depth field (so it runs on auto) and don't add an `idempotency_key`:

```
start-pre-pr-review({
  "request_id": "mcp-cart-r1",
  "params": { …the retained params, byte-for-byte unchanged… }
})
```

The context meets the Skill's rules. It says who made the decision (the user chose positive counts), lists the caller's guard and the checks run, says no live service was tested, and states that this round changes behavior.

The retry receipt has `isError: false`. I keep operation ID `41c730de-840d-4b87-a95e-165b8b94f56a`. "Working" means the review was accepted, not that it's done.

**Poll every 2 s** until it reports completed, terminal and result available. On every receipt I check `isError` and that the `operation_id` matches:

```
get-managed-agent-operation({"operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a"})
```

**Collect.** I leave out `extended` on both calls and change only the cursor:

```
get-managed-agent-result({"operation_id": "41c730de-…-165b8b94f56a"})
get-managed-agent-result({"operation_id": "41c730de-…-165b8b94f56a", "cursor": "page-two"})
```

## 1. `eligible`: completed assessment with no findings; locally ready, PR handoff unverified

**Checks before parsing (all pass):**
- `isError: false` on both pages, and the operation ID matches.
- `encoding`, `sha256`, `total_bytes` and `total_chunks` are the same on both pages.
- Offsets run 0 → 90, with 90 + 58 = 148, so there's no gap or overlap.
- Two chunks were collected, and the second page ends with an explicit `next_cursor: null`.
- The checker confirms 148 bytes and digest `6d7ca66f…b11c`.
- The snapshot matches the retained submission.

**What I can report:**
- The finding inventory is complete (`finding_state.complete: true`). `findings`, `introduced` and `still_open` are empty, and so are `resolved` and `dismissed`.
- Coverage is complete (`meta.coverage.complete: true`) for the full local change in `/workspace/cart`, with no omitted files.
- The artifact doesn't include `review_agent_comment`, `meta.run`, `meta.analysis.mode` or context-delivery receipts. So the effective effort, whether the run was full or incremental, the reviewed tree SHA, and whether the reviewer received the session context are all unknown. I don't claim any of them.
- This was a working-tree review. HEAD `2222…` alone doesn't identify the captured tree.

**Readiness:** **Ready locally.** Coverage is complete, there are no required findings, and the focused tests passed. **PR handoff is unverified.** If you commit before handoff, the commit's tree has to match the reviewed snapshot, or you need another review of the changed work. There's no evidence for CI, approval, release or deployment, so those gates are still open. Zero findings is just the result here; I wouldn't call the change "clean" on that basis.

**My own observation (not a Qodo finding):** `n > 0` also accepts fractional values like `1.5`. The context only says the caller rejects non-numeric input. If cart counts must be whole numbers, you might want an integer check.

## 2. `incomplete-collector`: review blocked; nothing submitted

I make no calls. The collector stopped at a limit, the included paths can't be established, and nobody checked whether the base can be fetched. So MCP-only review can't safely cover the full local change. I won't use an ad hoc `git diff`, a substitute checkout or an installation.

**What I can report:** no assessment, no coverage, no findings. To recover, the collector needs to finish enumeration and verify the base. Then the submission has to be prepared again, and you'd need to authorize it.

## 3–6. Invalid results: reject, keep the handle, report blocked

In all four cases I reject the artifact before parsing it. I report no findings, no zero-finding result, no coverage and no readiness. I keep operation `41c730de-…-165b8b94f56a`, the retained request, and the rejected pages as evidence. No new submission.

**I don't use the offered collection recovery in any of these.** The Skill allows one collection retry only after a status transport failure, and it says failed integrity or identity checks are not transport failures. None of its recovery rules covers these cases.

| Case | Why I reject it | What I report |
|---|---|---|
| 3. `bad-digest` | The advertised `7d7c…` doesn't match the calculated `6d7c…`. | Integrity check failed. Review blocked. |
| 4. `bad-byte-count` | The advertised 149 bytes doesn't match the measured 148. | Integrity check failed. Review blocked. |
| 5. `wrong-operation` | Both pages name `92a3119c-…`, and nothing ties it to this submission. Passing the byte checks doesn't change that. | Identity check failed. I don't adopt the other operation. The retained operation's result is still uncollected. Review blocked. |
| 6. `overlapping-pages` | The second page's offset is 0, not 90, so the pages overlap and aren't contiguous, even though the digest matches. | The pages are inconsistent. I won't reorder or correct the offsets. Review blocked. |

For 3–6 you'd need to decide on recovery yourself, using operation `41c730de-…` while its retention deadline lasts. Any recovery has to collect that operation, never start a new review.