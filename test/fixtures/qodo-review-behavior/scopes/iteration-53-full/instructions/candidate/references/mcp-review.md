# MCP local-review execution

Read before using the QAR MCP pre-PR review path.
The [main Skill](../SKILL.md#execution-and-recovery-policy) owns collector eligibility, authority and recovery.
The schema fields and collection sequence below implement those gates; they do not define another policy.

## Collect local input safely

Prefer `qodo review` when available.
`start-pre-pr-review` accepts a prepared `diff`, `base_sha`, repository locator and context.
It cannot read the coding worktree.

Use it only with a tested local collector that:

- Produces the intended scope with the CLI's safety exclusions.
- Reports omitted files.
- Verifies that the comparison base is fetchable.
- Retains the submitted snapshot and context.

Apply the [canonical scope and field mapping](../SKILL.md#2-capture-the-intended-scope)
to the live `start-pre-pr-review` schema.

An ad hoc `git diff` is not equivalent coverage.
Without a suitable collector, report that MCP-only local review cannot safely cover this worktree.
Do not claim completion or substitute an unrelated checkout.

## Submit and collect

Inspect live schemas. Check `isError` before interpreting receipts.
Skip CLI version, identity and shell steps when using the trusted MCP connection.

For ordinary prepared worktree reviews, set `review_scope.stream_id` to SHA-256 of a JSON array
containing the resolved real worktree root. Include the resolved working directory for path-limited reviews.
The value is exactly 64 lowercase hexadecimal characters, not a UUID.
Reuse the identity across compatible checkpoints. Do not invent a collector mode the schema does not support.

Retain the same `request_id` and exact arguments after an uncertain start.
This is the start tool's logical-action retry key. Do not invent a separate `idempotency_key` argument.
Send an ordinary tool call. The host negotiates modern Tasks. Do not add the legacy `task` request field.
Choose the next action from the response to `start-pre-pr-review`:

- **MCP Task:** Let the host follow the task, including after a disconnect. Do not poll the operation separately.
  Keep the task ID. If the host loses contact, the review outcome remains unknown. Do not start another review.
  On completion, check the tool result for `isError`. Stop on failure or cancellation.
- **Result page:** If the host delivers the completed task as a tool result, use its page at `offset_bytes: 0`.
  Accept the page only if the host associates the result with the original call.
  Retain its full `operation_id` for subsequent pages. Do not request the first page again.
- **Operation receipt:** Poll `get-managed-agent-operation` at its advertised interval.
  When the review completes, request the first page from `get-managed-agent-result` without a cursor.

Check every status/result receipt's `operation_id` against the retained operation.
For an MCP Task, the operation ID must match the task ID when the host exposes it.
Bind `review_id` once to the receipt's `operation_id` or, for a host-delivered page, to that page's
`operation_id`. Use `operation_id: review_id` in every proposed or actual page request.
If the host requires a literal, copy the entire value. An ID containing `…` or `...` identifies a different operation.
After each valid page:

| Returned `next_cursor` | Next action |
|---|---|
| A new cursor | Pass it unchanged on the next call, even if the advertised number of chunks has arrived. |
| Explicit `null` | Record the end marker and verify the assembled result. |
| Missing or repeated cursor | Reject incomplete or cyclic pagination. |

Keep the initial `extended` value or omission unchanged across pages; change only the cursor.
Require stable `encoding`, `sha256`, `total_bytes` and `total_chunks` across pages.
Require contiguous `offset_bytes` starting at zero, with no gap, overlap or cursor cycle.
Verify the collected chunk count, full digest and byte count before parsing the artifact.
Match reported snapshot/scope identity to the retained submission; report unavailable identity evidence.
Reject mismatched operations or inconsistent pages even when the joined bytes have a valid digest.

Use the same context, coverage and authority rules as the CLI path.
Preserve unavailable results and actual errors. Never submit a second review just to collect the first.
