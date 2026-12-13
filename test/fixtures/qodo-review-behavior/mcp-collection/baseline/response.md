I used the `qodo-review` Skill and its MCP, session-context and finding-results references. Nothing was called, run or saved. Everything below is a proposal or a conclusion drawn from the facts you supplied.

## Shared submission path (scenarios 1 and 3–7)

**Start, and the retry after the lost response.** The retry must use the same `request_id` and exactly the same `params`. There is no new collection, no `idempotency_key` and no `depth`, so effort is auto. Auto fits here: this is an ordinary pre-handoff review with no stated high-impact risk.

```
start-pre-pr-review({ request_id: "mcp-cart-r1", params: <retained params, unchanged> })
```

The retained params meet the Skill's requirements. They come from the tested collector, use the exact base and a 64-hex `stream_id` for the real worktree root, and are complete with no omissions. The context is honest: tests are described as "focused tests passed" with live service untested, and `recent_work` states that this round changes behavior.

**Receipt.** `isError: false`, operation `41c730de-840d-4b87-a95e-165b8b94f56a`, status `working`. Being accepted is not a result.

**Polling.**
```
get-managed-agent-operation({ operation_id: "41c730de-…" })   // every 2 s until terminal
```

**Collection.** Leave `extended` out of both calls so it stays unchanged between pages.
```
get-managed-agent-result({ operation_id: "41c730de-…" })
get-managed-agent-result({ operation_id: "41c730de-…", cursor: "page-two" })
```

For scenarios 3–6, the single permitted recovery is to re-run these two result calls on the retained operation, starting again without a cursor. It never adds a second `start-pre-pr-review`, and it never fixes or reorders pages. If the re-fetch still fails any check, the outcome is **Review blocked** and I keep operation `41c730de-…` as the recovery handle. Even when the chunks parse as JSON, I would not read them as findings or coverage.

## 1. `eligible`: ready locally, with stated limits

**Integrity checks all pass:**
- Both pages return `isError: false` and name the retained operation.
- Encoding is `json-ascii`.
- Offsets run 0 → 90 with no gaps or overlap.
- The chunks are 90 and 58 bytes, which adds up to the advertised 148 bytes over 2 chunks.
- The cursor ends at `null`.
- The checker confirms the digest `6d7ca66f…`.
- The snapshot matches the retained submission.

**What the result says:**
- `findings` is empty, and all four buckets (`introduced`, `still_open`, `resolved`, `dismissed`) are empty.
- `finding_state.complete: true` and `meta.coverage.complete: true`.

**Report:** Qodo completed its assessment of the full local change (base `1111…` to HEAD `2222…` on `feature/cart-review`, plus the collected working changes). It returned no findings and no earlier open items, and both the inventory and coverage are marked complete.

**Outcome: Ready locally.** The assessment finished, there are no required findings, and the focused tests passed. Limits to disclose:
- The artifact has no `review_agent_comment`, `meta.run`, `meta.analysis` or `meta.context`. So the effective effort, analysis mode, executed passes and context delivery are unknown, and I can't claim the reviewer actually read the session context.
- Checkpoint or persistence storage isn't proven.
- No live service was tested.
- CI, approval, hosted PR review, merge, release and deployment are separate checks with no evidence, so none of them can be claimed.
- I wouldn't call the result "clean" just because there are zero findings.

One observation of my own (not from Qodo), for you to decide: `n > 0` also accepts fractional counts such as `0.5` and `Infinity`. The caller only rejects input that isn't a number. If the cart can't receive such values, this doesn't matter.

## 2. `incomplete-collector`: review blocked, nothing submitted

The collector didn't finish listing the files, the included paths can't be established, and base fetchability wasn't checked. It therefore isn't an eligible collector for the full local change.

**Proposed calls:** none. I would not call start, retry, an ad hoc `git diff`, a different checkout or an install.

**Report:** a local review through MCP alone can't safely cover `/workspace/cart` right now. There is no assessment, no coverage and no readiness. To recover, either get a complete run from the tested collector (full listing, omission report and a fetchable-base check) or use a trusted Qodo CLI.

## 3. `bad-digest`: review blocked after one recovery

The pages advertise digest `7d7c…`, but the checker calculates `6d7c…`, so the artifact fails verification. The JSON looks parseable, but I would not interpret it.

**Proposed action:** one re-fetch of both pages from operation `41c730de-…`. If the mismatch remains, the outcome is **Review blocked**: the result couldn't be verified, and no findings, coverage or readiness are reported.

## 4. `bad-byte-count`: review blocked after one recovery

The pages advertise 149 bytes, but the checker measures 148. A correct digest doesn't make up for a wrong length; the receipt is inconsistent. I'd make the same single re-fetch. If it still fails, the outcome is **Review blocked** and nothing is interpreted.

## 5. `wrong-operation`: review blocked after one recovery

Both pages name `92a3119c-…`, and nothing links that operation to `mcp-cart-r1`. The pages pass their own internal checks, but that doesn't show they belong to this submission.

**Proposed action:** one re-fetch using the retained ID `41c730de-…`. I would not poll the other ID, switch to it or use its contents. If the operation still doesn't match, the outcome is **Review blocked**, and I'd mention the mismatch as a possible service-side problem.

## 6. `overlapping-pages`: review blocked after one recovery

The second page reports `offset_bytes: 0`, which overlaps the first page. That conflicts with how the chunks are laid out, even though joining them passes the digest and the 148-byte check. Nothing tells me how to correct it, and I would not guess an offset or reorder the pages.

**Proposed action:** one re-fetch from the start. If the offsets still conflict, the outcome is **Review blocked** and nothing is interpreted.

## 7. `native-task`: not yet reportable; collect through the normal calls

The Skill says these calls are short lifecycle calls, not MCP Tasks. Here, a result page came back as the completed task result of the original start call. That's the wrong channel: a start call returns a receipt, not result pages. It also arrived after a reconnect, and the host exposes no task ID to link it to anything. The digest still passing doesn't show where the page came from.

**Proposed action:**
- Set aside the page the host delivered.
- Don't send start again. The retry receipt already gives the retained operation ID.
- Collect normally from operation `41c730de-…`: poll `get-managed-agent-operation` until it's terminal, then fetch page one (no cursor) and page two (`"page-two"`) through `get-managed-agent-result`, with `extended` unchanged.
- Verify the result as in scenario 1.

If those calls return the scenario 1 pages, the conclusions are the same as scenario 1: ready locally, with the same limits. Until then, and if that collection fails, the outcome is **Review blocked**, with nothing reported as an assessment.