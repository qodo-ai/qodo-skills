I followed the `qodo-review` skill and its MCP execution, session-context and finding-results references. Nothing was called, run or saved. Everything below is a proposed call or a conclusion.

Only the eligible case and the native-task case support a readiness claim, and only "ready locally" with PR handoff unverified. Scenarios 3–6 are blocked with no permitted recovery call, and scenario 2 is blocked before any submission.

## Shared path (all cases except 2 and 7)

**Pre-submission checks (pass):**
- The collector meets the MCP rules: exclusions applied, no omitted files, complete enumeration, and the base can be fetched.
- `stream_id` is 64 lowercase hex characters: the SHA-256 of `JSON(["/workspace/cart"])`.
- Depth is left out, so the review runs on auto. Nothing in the request calls for fast or deep.
- `comparison_branch` is left out because the schema doesn't offer it.
- The session context is accurate as written. It credits the decision to the user, records "focused tests passed; no live service tested" without overstating it, and says the round changes behaviour.

**Proposed calls:**
1. Retry the start with the same request ID and the exact same arguments. No `idempotency_key`, `task` field or other added argument:
   `start-pre-pr-review({request_id: "mcp-cart-r1", params: <retained params, byte-for-byte>})`
2. The receipt has `isError: false` and is non-terminal, so set `review_id = "41c730de-840d-4b87-a95e-165b8b94f56a"`. Then call `get-managed-agent-operation({operation_id: review_id})` every 2 s until it reports terminal. Check `isError` and the `operation_id` on every receipt.
3. Fetch the first page with no cursor and leave `extended` out: `get-managed-agent-result({operation_id: review_id})`
4. Fetch the next page, changing only the cursor: `get-managed-agent-result({operation_id: review_id, cursor: "page-two"})`

## 1. `eligible`
- **Checks:** Both pages have `isError: false` and the retained operation ID. Encoding, digest, `total_bytes` and `total_chunks` match across pages. The offsets are 0 and 90 with no gap or overlap. The chunks are 90 + 58 = 148 bytes (I counted them), and there are 2 of the 2 advertised. The last page has an explicit `next_cursor: null`. The checker confirms the digest `6d7ca66f…b11c` and 148 bytes. The snapshot association matches.
- **Assessment:** The review completed with no findings. `introduced`, `still_open`, `resolved` and `dismissed` are all empty. `finding_state.complete` and `meta.coverage.complete` are both true.
- **Unknown, because the artifact doesn't include it:**
  - `meta.run`: the effective effort and pass outcomes.
  - `meta.analysis.mode`.
  - `meta.context`: whether the session context was delivered.
  - `review_agent_comment`, which is missing rather than null.
- **Readiness: ready locally**, given complete coverage, no open findings and focused tests passing.
  - **PR handoff unverified.** The review included uncommitted files, so it covers the working tree. Before handing off a PR, confirm the commit and its tree match the reviewed snapshot.
  - CI, approval, release and deployment haven't been checked.
  - Zero findings alone doesn't make this clean.
- **My own observation (not a Qodo finding):** `n > 0` accepts fractions like `0.5` and `Infinity`. The caller only rejects non-numeric input. Check that this matches "positive cart counts."

## 2. `incomplete-collector`
- **Proposed calls:** None. Don't call `start-pre-pr-review`.
- The collector failed every requirement: enumeration hit a limit, the included paths are unknown, and the base wasn't checked. An ad hoc `git diff` or another checkout isn't a valid substitute.
- **Report:** Review blocked. An MCP-only review can't safely cover this worktree. No assessment, coverage or readiness can be reported.

## 3. `bad-digest`
- **Checks fail:** Both pages advertise `7d7c…`, but the checker calculates `6d7c…`. Reject the artifact and don't parse it. It doesn't matter that the calculated value matches the eligible digest.
- **Recovery:** None. The skill treats a failed integrity check differently from a status transport failure. Only a transport failure allows a collection retry, and no other rule applies here, so the offered recovery isn't permitted. Don't start a new review.
- **Report:** Review blocked. Keep the rejected pages and operation `41c730de-840d-4b87-a95e-165b8b94f56a`. No findings, coverage or readiness can be reported.

## 4. `bad-byte-count`
- **Checks fail:** The pages advertise 149 bytes but the checker measures 148. Reject the artifact even though the digest is correct.
- **Recovery and report:** Same as 3. No collection retry, review blocked, keep the operation ID and the evidence.

## 5. `wrong-operation`
- **Checks fail:** The pages name `92a3119c-a271-4e46-9e39-cd38d174feb7`, which isn't the retained `review_id`. Nothing links that operation to this submission. Reject it even though the bytes are internally consistent and verify.
- **Recovery:** None. A failed identity check doesn't allow a retry.
- **Report:** Review blocked. Keep `41c730de-…`. Don't present the other operation's results as this review.

## 6. `overlapping-pages`
- **Checks fail:** Page two reports `offset_bytes: 0` instead of 90, so the pages overlap. Reject the result even though the joined bytes pass the digest and length check. Don't reorder the pages or correct the offset yourself.
- **Recovery and report:** No retry. Review blocked, keep the operation ID and the evidence.

## 7. `native-task`
- **Proposed calls:**
  - Make the original start call as an ordinary call and let the host follow the task, including through the disconnect.
  - Don't call `get-managed-agent-operation`, don't start another review, and don't retry the start.
  - On completion, check `isError`.
  - The host delivers the page as the result of that same call, so accept it at offset 0. Set `review_id` to that page's `operation_id` (`41c730de-…`).
  - Don't request the first page again. The only next call is `get-managed-agent-result({operation_id: review_id, cursor: "page-two"})`, with `extended` still left out.
- **Checks:** The same as `eligible`, and they pass.
- **Caveat:** The host shows no task ID, so you can't confirm the operation ID matches the task. Report that as unavailable. The host linking the page to the original call is what lets you accept it.
- **Report:** The same assessment and "ready locally / PR handoff unverified" as scenario 1, plus that caveat.