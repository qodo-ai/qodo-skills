I loaded the `qodo-review` Skill and its MCP, CLI-recovery and finding-results references. Nothing below was executed. The calls are proposals only.

## Shared path (cases 1 and 3–6)

The first start response was lost, so admission was uncertain. The retry has to reuse the same logical request ID and the exact retained arguments:

```
start-pre-pr-review({
  request_id: "mcp-cart-r1",
  params: <retained params, byte-for-byte; no depth field (auto), no idempotency_key>
})
```

The receipt has `isError: false`, which I check before reading anything else. I keep operation `41c730de-840d-4b87-a95e-165b8b94f56a` together with base `1111…`, commit `2222…`, the scope (stream_id) and the context. "Working" is not a result. Next I poll at the advertised interval:

```
get-managed-agent-operation({operation_id: "41c730de-840d-4b87-a95e-165b8b94f56a"})   // every 2 s until terminal
```

Once it reports completed/terminal with a result available, I fetch every page with `extended` left the same (omitted) on each call:

```
get-managed-agent-result({operation_id: "41c730de-…-165b8b94f56a"})
get-managed-agent-result({operation_id: "41c730de-…-165b8b94f56a", cursor: "page-two"})
```

Before reading the artifact, each page must pass these checks:
- `isError: false`
- the same retained operation ID
- the same encoding, digest, `total_bytes` and `total_chunks`
- offsets that line up (each page starts where the previous one ended)
- the joined bytes match the advertised digest and length

I don't submit a new review to check progress, and I don't regather the worktree.

## 1. `eligible`: completed, ready locally

**Integrity:** The pages pass. Chunk 1 is 90 bytes at offset 0 and chunk 2 is 58 bytes at offset 90, giving 148 bytes. The digest `6d7c…b11c` matches, the operation ID matches and the snapshot association matches the retained submission.

**Assessment:** Qodo's review completed with no findings.
- `introduced`, `still_open`, `resolved` and `dismissed` are all empty.
- Both `finding_state.complete` and `meta.coverage.complete` are `true`.
- The collector established complete enumeration with no omissions, so the whole requested local change was covered.

**Not in the artifact, so unknown:**
- `review_agent_comment`
- warnings
- `meta.run` (effective effort and the reviewed tree SHA)
- `meta.analysis.mode`
- `meta.local_review_ids`

I can't claim any effort tier, reuse, stored persistence or reusable checkpoint. Zero findings with complete coverage is a completed assessment. I wouldn't call it "clean" in a broader sense.

**My own read of the diff (not a Qodo finding):** `n > 0` accepts any positive number, including `0.5` and `Infinity`. The session note only says the caller rejects non-numeric input, so nothing shown enforces whole numbers. If "positive cart counts" means positive whole numbers, that's worth confirming. It's a question, not a recorded obligation.

**Readiness:** Ready locally. The assessment is complete, no findings are open, and the focused tests passed per the session context. No live service was tested. CI, approval, release, deployment and any hosted PR review are separate gates with no evidence supplied.

## 2. `incomplete-collector`: review blocked, nothing submitted

The collector fails the MCP gate:
- enumeration stopped at a limit
- the included paths can't be established
- base fetchability wasn't checked

I would make no `start-pre-pr-review` call. An ad hoc `git diff`, a substitute checkout or an installation can't take its place, and none are authorized.

**Report:** Review blocked. MCP-only local review can't safely cover the complete local change in `/workspace/cart`. There is no assessment, coverage or readiness to report. Recovery means a collector run that completes enumeration and verifies the base, done by you or the collector's owner, followed by one fresh first submission.

## 3–6. Invalid results: one collection recovery, then stop

Each of these is a delivery or integrity failure of an accepted run, not a failed review. The Skill allows one collection retry against the retained operation. I would wait the returned delay (the 2 s interval, otherwise 15 s), then fetch again from the first page with the same `extended` setting. I wouldn't trust the earlier cursor:

```
get-managed-agent-result({operation_id: "41c730de-840d-4b87-a95e-165b8b94f56a"})
… follow next_cursor until null, applying every check above
```

If that one retry passes every check, I would report it the same way as case 1. If it fails again: Review blocked, keeping operation `41c730de-…` and request `mcp-cart-r1` for follow-up. I would not resubmit, retry further or interpret the artifact.

Until a valid collection exists, the status in each case is Review blocked. No assessment, coverage or readiness can be reported:

| Case | Why the pages can't be used |
|---|---|
| 3. `bad-digest` | The advertised `7d7c…` differs from the calculated `6d7c…`. The calculated value matching case 1 doesn't let me overrule what the server advertised. |
| 4. `bad-byte-count` | The pages advertise 149 bytes but the joined bytes are 148, so the artifact is short or the metadata is wrong. |
| 5. `wrong-operation` | The pages name `92a3119c-…`, and nothing ties that operation to this submission. Passing the byte check doesn't change that. I wouldn't poll or adopt `92a3…`, or report its contents. |
| 6. `overlapping-pages` | Page two says offset 0, but page one already covers bytes 0–89. The page order is ambiguous even though the hash passes, and I wouldn't guess an offset correction or a different order. |