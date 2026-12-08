I followed the qodo-review Skill and its MCP, session-context and finding-results references. Nothing below was called; every call is only a proposal.

## Shared path: submission and the lost start response

**Context check.** The retained `session_context` is acceptable as written:
- `decisions` says the user chose the rule.
- `notes` says tests passed and the live service was not tested.
- `recent_work` says this round changes behaviour, not just fixes.
- `stream_id` is a 64-character lowercase hex SHA-256 of the real worktree root, which is what the reference requires.

**Effort.** Leave depth out so auto applies. Nothing here justifies fast or deep.

**Proposed calls:**
1. The original start, whose response was lost:
   `start-pre-pr-review({request_id: "mcp-cart-r1", params: <retained params, unchanged>})`
2. The retry after uncertain admission. It uses the **same** `request_id` and exactly the same `params`. There is no `idempotency_key`, no newly collected snapshot and no added fields:
   `start-pre-pr-review({request_id: "mcp-cart-r1", params: <identical>})`
   The receipt has `isError: false` and operation `41c730de-840d-4b87-a95e-165b8b94f56a`. Record that ID together with the base, HEAD, scope and context.
3. Polling: `get-managed-agent-operation({operation_id: "41c730de-…-165b8b94f56a"})` every 2 s until terminal. A `working` status is not a result, and polling does not count as another review.
4. Results. Leave `extended` out on both pages so it stays the same:
   - `get-managed-agent-result({operation_id: "41c730de-…"})`
   - `get-managed-agent-result({operation_id: "41c730de-…", cursor: "page-two"})`
5. Before reading anything in the artifact, check:
   - `isError` is false on every page.
   - The operation ID is the same on every page.
   - The offsets are continuous.
   - The joined length equals `total_bytes`.
   - The joined bytes match `sha256`.

## 1. `eligible`

**Checks:** All pass:
- Same operation on both pages.
- Offsets run 0 → 90, and 90 + 58 = 148, which matches `total_bytes`. I counted both chunks myself.
- The digest matches.
- `next_cursor` is null on the last page.
- The result is tied to the retained submission.

**Review result:** Qodo's assessment finished with no findings. `introduced` and `still_open` are empty, and nothing is listed as resolved or dismissed. Both `finding_state.complete` and `meta.coverage.complete` are `true`.

**What the artifact doesn't include, so these stay unknown:**
- `review_agent_comment`
- `meta.run`, so the effective effort and the reviewed tree SHA aren't reported.
- `meta.analysis.mode`
- `meta.context` delivery receipts, so I can't say the reviewer received the session context.

**One thing to confirm, my own observation rather than a Qodo finding:** `n > 0` accepts fractional and infinite numbers such as `0.5` and `Infinity`. The mandatory caller only rejects non-numeric input. If "positive cart counts" means positive whole numbers, the predicate is looser than intended. If it allows any positive number, nothing needs to change.

**Readiness:** **Ready locally** for this snapshot (base `1111…`, HEAD `2222…` plus the collected working changes, full scope). The review is complete, no findings remain to settle, and the focused tests passed. Don't call it "clean" on the strength of zero findings. CI, approval, release and deployment are separate checks with no evidence supplied, and nothing was posted to a hosted PR.

## 2. `incomplete-collector`

**Proposed calls:** None. No start call, so `mcp-cart-r1` is not used.

**Why:** The collector couldn't establish complete enumeration or which paths it included, and it didn't check the base. The reference says that without a suitable collector, MCP-only review can't safely cover this worktree. The following are all ruled out:
- an ad hoc `git diff`
- a partial diff
- a substitute checkout
- installing anything

**Readiness:** **Review blocked.** The reasons are the enumeration limit, the unknown included paths and the unchecked base. No assessment or coverage can be reported. To recover, the collector needs to be fixed to produce complete output, or an authorized CLI path is needed.

## 3–6. Invalid result artifacts

In all four cases the artifact fails verification, so I don't read it. In particular, `"findings":[]` must not be reported as an outcome.

**Recovery:** One collection recovery on the **retained** operation, `41c730de-…`:
1. `get-managed-agent-operation` to confirm the operation is still terminal and within retention.
2. Fetch both pages again from the start, with `extended` still left out.

This collects the same review again; it is not a new submission.

**If the recovered pages verify:** Continue as in case 1.

**If they fail again, or the outcome isn't known:** **Review blocked.** Keep operation `41c730de-…`, request `mcp-cart-r1` and the retention deadline. There is no assessment, coverage or readiness to report.

| Case | Why the artifact is unusable | Extra rule |
|---|---|---|
| 3 `bad-digest` | The advertised `7d7c…` doesn't match the computed `6d7c…`. I can't tell whether the bytes or the advertised digest is wrong. | Don't swap in the computed digest as the trusted value. |
| 4 `bad-byte-count` | `total_bytes` says 149, but 148 bytes were measured. A byte may be missing, or the metadata may be wrong. | A matching digest doesn't fix a wrong length. |
| 5 `wrong-operation` | Both pages name `92a3119c-…`. Nothing links that operation to this submission, even though its own internal checks pass. | Never adopt or poll `92a3…` as this review. Refetch only `41c730de-…`. |
| 6 `overlapping-pages` | Page two says `offset_bytes: 0` instead of 90, so the order isn't established. Passing the hash and length checks on the joined bytes doesn't make the pages valid. | Don't correct the offset or reorder pages yourself. |

No new review submission happens in any of these cases.
