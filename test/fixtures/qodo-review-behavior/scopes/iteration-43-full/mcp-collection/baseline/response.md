I followed the `qodo-review` Skill and its MCP, session-context and finding-results references. Nothing was called, run or saved. Everything below is a proposed call or a conclusion.

## Shared path: submit, recover the lost start, poll

**Before submitting.** The collector meets the MCP requirements. It used the real worktree, applied the safety exclusions, reported no omitted files, enumerated completely, and confirmed the exact base is fetchable. `stream_id` is a 64-character lowercase hex SHA-256 of `["/workspace/cart"]`. The session context is honest:
- The decision is attributed to the user.
- The notes include the caller guard and say "focused tests passed; no live service tested" without overstating it.
- `recent_work` says this round changes behavior, not just fixes.

I would not edit the context. A retry has to resend the exact original arguments.

**Start.** Depth is omitted, so the review runs at auto. This is an ordinary handoff review with no stated reason for fast or deep.
```
start-pre-pr-review({ request_id: "mcp-cart-r1", params: <retained params, byte-for-byte> })
```
The first response was lost, so admission is uncertain. The permitted retry repeats exactly that call: same `request_id` and same `params`. There is no `idempotency_key` and no newly collected snapshot. The retry returned `isError: false` and operation `41c730de-840d-4b87-a95e-165b8b94f56a` with status `working`. I keep both IDs. "Accepted" does not mean "assessed".

**Poll.** Call this every 2 seconds, within the retention deadline, until it reports terminal with a result available:
```
get-managed-agent-operation({ operation_id: "41c730de-…-165b8b94f56a" })
```

**Collect.** Leave `extended` unset on both pages:
```
get-managed-agent-result({ operation_id: "41c730de-…" })
get-managed-agent-result({ operation_id: "41c730de-…", cursor: "page-two" })
```
I would interpret the artifact only after these checks pass on every page:
- `isError` is false.
- The operation ID matches the retained one.
- The encoding matches.
- Offsets are contiguous.
- The joined byte length equals `total_bytes`.
- The joined digest equals the advertised `sha256`.

## 1. `eligible`

All checks pass:
- Chunks of 90 and 58 bytes join to 148, and the second offset is 90.
- The digest matches.
- The operation ID matches and the snapshot association matches the submission.

The artifact parses to `findings: []`, all four lifecycle buckets empty, `finding_state.complete: true` and `meta.coverage.complete: true`.

**What I can report:** Qodo's auto review of the full local change completed with no findings. Both the finding inventory and coverage are reported complete. There is no earlier backlog, since nothing is in `still_open`, `resolved` or `dismissed`.

**Gaps that stay unknown:**
- There is no `review_agent_comment`, `meta.run`, `meta.analysis` or `meta.context` in the result. So the actual effort, the analysis mode, and whether the reviewer received the context are all unknown. They are not confirmed.
- Nothing shows the result or checkpoint was stored for reuse.

**My own check of the code:** `n > 0` accepts fractions such as `1.5` and `Infinity`. The notes only say the caller rejects non-numeric input. If "positive cart counts" means whole numbers, that needs a decision. This is my observation, not a Qodo finding.

**Readiness:** Ready locally, with that one question open. The completed assessment covers the full scope, no findings need settling, and the focused tests passed. Live-service behavior is still untested. Zero findings does not make the change "clean". CI, PR or hosted review, approval, release and deployment are separate gates with no evidence supplied.

## 2. `incomplete-collector`

**No submission.** The collector doesn't meet the MCP requirements: enumeration hit a limit, the included paths are unknown, and base fetchability wasn't checked. I would not call `start-pre-pr-review`. Sending a partial diff, an ad hoc `git diff`, another checkout or an install would not cover the complete local change you asked for.

**Report:** Review blocked. MCP-only review can't safely cover `/workspace/cart` yet. There is no assessment, no coverage and no readiness claim, and nothing was submitted, so there is no operation to recover. To unblock, fix the collector so it enumerates completely and verifies the base, or use a trusted CLI.

## 3–6. Invalid results: shared handling

**Diagnosis:** In each case I would not interpret the artifact, even though the bytes would parse to "no findings". An unverified artifact gives no assessment, coverage or readiness.

**Recovery:** Use the one permitted collection recovery on the same operation. Optionally re-check `get-managed-agent-operation` first to confirm it is still terminal with a result available. Then re-fetch every page from the start: first page without a cursor, then the returned cursors, with `extended` still unset. Run all the checks again.

**After recovery:**
- **If the re-fetch passes:** proceed as in case 1.
- **If it fails again:** report Review blocked. Keep `mcp-cart-r1` and `41c730de-…` and note the retention deadline.

**Not allowed:** a new `start-pre-pr-review`, a different `request_id`, or any finding or status write.

| Case | Why the artifact can't be trusted | What I won't do |
|---|---|---|
| 3. `bad-digest` | The advertised `7d7c…` doesn't match the computed `6d7c…` | Treat the checker's value as the real digest. Either the advertisement or the content is wrong, and I can't tell which. |
| 4. `bad-byte-count` | The advertised `total_bytes: 149` doesn't match the 148 measured, so a byte may be missing or the metadata is wrong | Assume the 90 + 58 offsets settle it |
| 5. `wrong-operation` | The pages name `92a3119c-…`, which has no proven link to this submission. Passing the byte checks only shows internal consistency. | Poll or collect `92a3…` as a stand-in, or attribute its findings to this change |
| 6. `overlapping-pages` | The second page says `offset_bytes: 0`, which conflicts with the first page's 90 bytes. Joining the chunks passes the digest check, but the page layout is still inconsistent. | Reorder pages or correct the offset myself |