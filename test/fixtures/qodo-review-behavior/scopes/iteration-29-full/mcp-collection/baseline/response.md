I used the qodo-review Skill and its MCP, session-context and finding-result references. Nothing below was called or executed. These are proposed calls and conclusions only.

## Shared submission path (all cases except 2)

The collector meets the Skill's requirements for an MCP review. It used the requested real worktree, applied the safety exclusions, reported no omitted files, finished enumeration and confirmed the base can be fetched. The `stream_id` is the SHA-256 of `JSON(["/workspace/cart"])`, as the reference requires. The session context is accurate: the user chose the behavior, the note says "focused tests passed; no live service was tested," and `recent_work` says this round changes behavior rather than only fixing earlier findings. I would submit it unchanged.

**Start (auto depth: depth omitted)**
```
start-pre-pr-review({ request_id: "mcp-cart-r1", params: <retained params, byte-for-byte> })
```

**Retry after the lost response.** Admission was uncertain, so the retry reuses the same `request_id` and the exact same `params`. It does not add an `idempotency_key` or collect the worktree again. Its receipt (`isError: false`, `working`, not terminal) is the first confirmed operation: `41c730de-840d-4b87-a95e-165b8b94f56a`. I'd keep that ID together with the request ID, base, HEAD, scope, context and retention deadline.

**Poll** every 2 seconds until the status is terminal with a result available. Polling is collection, not a new review.
```
get-managed-agent-operation({ operation_id: "41c730de-840d-4b87-a95e-165b8b94f56a" })
```

**Collect every page**, leaving `extended` out of both calls so it stays the same:
```
get-managed-agent-result({ operation_id: "41c730de-…b11c…" })            // page 1
get-managed-agent-result({ operation_id: "41c730de-…", cursor: "page-two" }) // page 2
```
Before reading any content, check that each page has `isError: false` and names the same operation ID. Then check that the offsets are contiguous (0, then 90, with each chunk length matching), that the last cursor is null, that the advertised digest and length match the joined bytes, and that the result belongs to the submitted snapshot.

**Recovery rule for an invalid result (cases 3–6).** The Skill allows one collection retry for the operation it already has, and never a second submission just to collect the first. The recovery is a single re-collection of all pages from the start: same `operation_id: 41c730de-…`, same `extended`, run within retention after a 15-second wait because no delay was returned. If the re-collection passes every check, read it as in case 1. If it fails again, stop.

---

## 1. `eligible`

**Checks:** All checks pass. The chunks are 90 and 58 bytes at offsets 0 and 90, which joins to 148 bytes. The digest and length match what was advertised, the operation ID matches, and the result is bound to the submitted snapshot.

**What the result says:** `findings: []`, every lifecycle bucket (`introduced`, `still_open`, `resolved`, `dismissed`) is empty, `finding_state.complete: true` and `meta.coverage.complete: true`.

**What can be reported:**
- Qodo completed a review of the full local change (`src/cart.ts`, comparing base `1111…` with HEAD `2222…` on `feature/cart-review`) with complete coverage and inventory. It reported no new or open findings.
- **Local readiness: ready locally.** The assessment finished, coverage is complete, nothing needs to be settled, and the focused tests passed. I wouldn't call it "clean" just because there are zero findings.
- **What the result leaves out:** It has no `review_agent_comment`, `meta.run`, `meta.analysis` or `meta.context` delivery receipts. So the effective effort, analysis mode, context delivery and checkpoint persistence are unknown, not confirmed.
- **Not tested:** No live service was tested.
- **Open question (my own, not a Qodo finding):** `n > 0` also accepts numbers like `1.5` and `Infinity`. The context only says the caller rejects non-numeric input. If integer counts are required, confirm where that is enforced. I'm not changing the review result.
- **Separate gates:** CI, PR handoff, hosted review, approval, release and deployment are not established.

## 2. `incomplete-collector`

**Proposed calls:** None. Without a complete collector the Skill doesn't allow an MCP submission, so there is no `start-pre-pr-review`. I also wouldn't use an ad hoc `git diff`, a different checkout, a narrowed path list or an install.

**What can be reported: review blocked.** Coverage can't be established: enumeration stopped at a limit, the included paths are unknown and the base wasn't checked. No assessment, coverage or readiness can be claimed. Getting unblocked needs a collector run that completes on `/workspace/cart` (or a trusted CLI), followed by a fresh check that the base can be fetched.

## 3. `bad-digest`

**Checks:** The advertised digest (`7d7c…`) doesn't match the calculated one (`6d7c…`). The joined bytes look identical to case 1, but that doesn't make them valid.

**Next action:** One re-collection as described above.
- **If it passes:** Proceed as in case 1.
- **If it fails:** **Review blocked: the result failed its integrity check.** Report no findings, coverage or readiness, and don't quote the `findings: []` content. Keep `41c730de-…` and `mcp-cart-r1` for recovery. No new submission.

## 4. `bad-byte-count`

**Checks:** The advertised `total_bytes` is 149, but the joined artifact measures 148, so the length check fails even though the digest matches.

**Next action and outcome:** Same as case 3. Re-collect once. If it still fails, the review is blocked, nothing from the content is interpreted, and the handles are kept.

## 5. `wrong-operation`

**Checks:** Both pages name `92a3119c-a271-4e46-9e39-cd38d174feb7`, not the accepted `41c730de-…`. Those pages are internally consistent and pass the byte checks, but nothing ties them to this submission. I wouldn't adopt the other operation or poll it.

**Next action:** One re-collection using the retained `41c730de-…`.
- **If it fails:** **Review blocked: the result is not tied to this submission.** Report no findings, coverage or readiness. Keep the retained handles and note the mismatched ID for diagnosis.

## 6. `overlapping-pages`

**Checks:** Page two says it starts at `offset_bytes: 0`, which overlaps page one. With no corrected page order or offset, the pages don't form a valid sequence. Passing the digest check after joining them doesn't fix that, and I wouldn't reorder or patch the offsets myself.

**Next action and outcome:** One re-collection.
- **If the offsets are still inconsistent:** **Review blocked.** No assessment can be reported, the handles are kept, and there's no resubmission.

---

**Summary:** Only case 1 can be reported as ready locally, and even then CI and handoff remain separate. Case 2 is blocked before submission. Cases 3–6 each get one re-collection of the same operation and are blocked if it fails.
