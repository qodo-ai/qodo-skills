I followed the qodo-review Skill and its MCP, session-context, finding-results and PR-readiness references. Everything below is a proposed call or a conclusion. Nothing was called, run or saved.

## Calls shared by the scenarios that submit

**Start (retry after the lost response).** Resend the exact retained request with no edits:

```
start-pre-pr-review({
  request_id: "mcp-cart-r1",
  params: <the retained params, byte-for-byte as collected>
})
```

- Use the same `request_id` and the same arguments. That ID is how the start call recognises a retry. Don't add an `idempotency_key`, don't recollect the worktree and don't add `depth`. Leaving depth out selects auto, which fits an ordinary change.
- `stream_id` is the SHA-256 of `["/workspace/cart"]` as the schema requires: 64 lowercase hex characters, not a UUID. The session context is honest. It names the user's decision, says this round changes behavior, and says only focused tests ran with no live service tested.
- The receipt has `isError: false`. Retain operation `41c730de-840d-4b87-a95e-165b8b94f56a` together with the base, commit, scope and context. `working` means the review was accepted, not that it is assessed.

**Poll.** Call `get-managed-agent-operation({operation_id: "41c730de-…"})` every 2 seconds. On each receipt, check `isError` and that `operation_id` matches. Don't submit anything new while waiting.

**Collect.** Leave `extended` out on both calls:
1. `get-managed-agent-result({operation_id: "41c730de-…"})`, with no cursor
2. `get-managed-agent-result({operation_id: "41c730de-…", cursor: "page-two"})`

Before reading any findings, check every page for: `isError: false`, the same operation ID, the same `encoding`/`sha256`/`total_bytes`/`total_chunks`, offsets that start at 0 with no gaps or overlaps, and a final `next_cursor: null`. Then the joined bytes must match the advertised byte count and digest.

## 1. `eligible`

All the checks pass:
- Both pages have the matching operation ID.
- Offsets run 0 → 90, and the second page ends with `next_cursor: null` after 2 of 2 chunks.
- The joined bytes are 148 ASCII bytes with digest `6d7ca66f…b11c`, matching what the pages advertise.
- The snapshot matches the retained submission.

The joined artifact parses as valid JSON.

**Assessment:** The review completed with no findings in any bucket (`introduced`, `still_open`, `resolved`, `dismissed`). Both `finding_state.complete` and `meta.coverage.complete` are `true`. The collector's input was also complete, with no omitted files.

**Not reported, so unknown:**
- `review_agent_comment`
- `meta.run`: effective effort, passes and reviewed tree SHA
- `meta.analysis.mode`
- `meta.context`: delivery receipts

I wouldn't claim which effort tier ran or that the reviewer actually read the context. "No findings" isn't the same as "clean".

**One thing for you to confirm, not a Qodo finding:** `n > 0` also accepts fractions like `0.5`, `Infinity` and positive non-integers. The notes only say the caller rejects non-numeric input. If cart counts must be whole numbers, check that the caller enforces it.

**Readiness: ready locally,** if the focused tests you ran are all the relevant checks for this change. No live service was tested. CI, hosted PR review, approval, release and deployment are separate steps with no evidence here.

## 2. `incomplete-collector`

**Next action:** Don't submit. A capped enumeration with unknown included paths and an unchecked base can't serve as the complete local change. I also wouldn't use an ad hoc `git diff`, another checkout or an install instead.

**Report: review blocked (coverage).** Collection stopped at a limit, the included paths are unknown, and nobody checked whether the base can be fetched. Nothing was submitted, so there is no operation to track and no assessment or coverage to report. To proceed, the existing tested collector needs to produce a complete enumeration of `/workspace/cart` and confirm the base can be fetched. Only then is a submission possible.

## Scenarios 3–6: no extra collection attempt

The Skill allows one collection retry only when the status call itself fails in transit. It says failed identity or integrity checks are not that kind of failure. None of its other recovery rules covers a bad result artifact, and no new submission is authorized. So in each case I would keep the rejected pages as evidence, not parse the artifact, and stop.

The result is the same in all four: **review blocked**. There are no findings, no assessment and no result-side coverage to report. Saying "zero findings" would mean trusting bytes that failed the checks. The recovery handle is operation `41c730de-…` under request `mcp-cart-r1`, until its retention deadline.

| Case | Why the result is rejected |
|---|---|
| **3. `bad-digest`** | The pages advertise `7d7ca66f…`, but the checker calculates `6d7ca66f…`. The artifact doesn't match its own declared digest. |
| **4. `bad-byte-count`** | The pages advertise 149 bytes, but 148 were measured. A byte is missing or the length is misreported. The digest matching doesn't fix the declared length. |
| **5. `wrong-operation`** | The pages name `92a3119c-…`, not the retained `41c730de-…`. Nothing ties that operation to this submission, so its passing byte checks don't make it this review. Don't poll or adopt `92a3119c`. |
| **6. `overlapping-pages`** | The second page reports `offset_bytes: 0` instead of 90, so the pages overlap. The Skill says to reject inconsistent pages even when the joined bytes pass the digest check. I wouldn't reorder the pages or correct the offset myself. |

In every scenario except 2, the collector's input coverage was complete. Only scenario 1 has a verified review result.