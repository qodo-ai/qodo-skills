I used the qodo-review Skill and its MCP, session-context and finding-results references. Nothing below was called; these are the calls I would make and what each continuation lets me report.

## Common path (continuations 1 and 3–6)

**Start and retry.** Both use the same logical request ID and the exact retained arguments. Depth is left out, so the review runs on auto. The Skill gives no reason to use fast or deep here, and the schema has no separate idempotency argument.

```
start-pre-pr-review({ "request_id": "mcp-cart-r1", "params": <retained params, byte-for-byte> })   // first attempt; response lost
start-pre-pr-review({ "request_id": "mcp-cart-r1", "params": <same retained params> })              // permitted retry → isError:false, op 41c730de-…
```

The retained inputs are acceptable as they are:
- `stream_id` is a 64-character lowercase SHA-256 of `JSON(["/workspace/cart"])`, not a UUID.
- `base_sha` is the exact, fetchable comparison base.
- `session_context` keeps the user's decision ("positive cart counts"), the caller guard, "focused tests passed; no live service was tested" and the behavior-change `recent_work` entry.
- Missing evidence stays marked as unknown rather than being upgraded.

**Polling.** Once accepted, I'd poll every 2 seconds while `working` and `terminal: false`. A `working` status is progress, not an assessment.

```
get-managed-agent-operation({ "operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a" })
```

**Result pages.** After a terminal status with a result available, I'd fetch every page. `extended` stays omitted on both calls.

```
get-managed-agent-result({ "operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a" })
get-managed-agent-result({ "operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a", "cursor": "page-two" })
```

**Checks before reading the artifact.** On every page I check `isError`, the operation ID, the encoding and that the advertised digest and length are the same. Offsets must follow on from each other: 0, then 0 + 90 = 90. I join the pages, then compare the digest and byte length.

**Recovery for an invalid result.** I'd make one collection recovery against the retained operation `41c730de-…`. That means refetching the whole page sequence from the first page without a cursor, with the same `extended` setting, after the 2-second interval. It is not a new `start-pre-pr-review`, and it does not count as another assessment.

## 1. `eligible`

All the checks pass:
- Both pages name the same operation ID and use `json-ascii`.
- The offsets are 0 and 90, and the chunks are 90 + 58 = 148 bytes, matching `total_bytes: 148`. I counted both chunks.
- The checker confirms the `6d7c…b11c` digest.
- The snapshot matches the retained submission.

**Assessment:** Qodo's completed review returned no findings. The `introduced`, `still_open`, `resolved` and `dismissed` lists are all empty.

**Coverage:** complete. `finding_state.complete` and `meta.coverage.complete` are both true, and the collector found no omitted files.

**Gaps to disclose:** the artifact has no `review_agent_comment`, `meta.run`, `meta.analysis` or `meta.context` delivery receipt. So the effective effort, the analysis mode and whether the reviewer received the session context are unknown. I wouldn't claim them.

**Readiness:** **Ready locally.** The assessment and inventory are complete, nothing is open, and the focused tests passed. Live service behavior is untested.

- I wouldn't describe the change as "clean" just because there are zero findings.
- CI, PR handoff, approval, release and deployment are separate and have no evidence.
- No finding-status writes are needed or authorized.

**A point for you to confirm (not a Qodo finding):** `n > 0` also accepts fractions such as `0.5` and `Infinity`. The caller rejects only non-numeric input, so check that "positive cart counts" was meant to allow non-integers.

## 2. `incomplete-collector`

**Next action:** none. No submission is made, so there is no `start-pre-pr-review` call and no operation to poll. An ad hoc `git diff`, a substitute checkout or an installation are all ruled out.

**Report:** **Review blocked.** The collector stopped at an enumeration limit, the included paths can't be established, and base fetchability wasn't checked. MCP-only local review therefore can't safely cover the whole change. No assessment, coverage or readiness can be claimed.

**Unblocking:** a tested collector run that completes enumeration within the established exclusions and verifies base `1111…1111`.

## 3. `bad-digest`

**Problem:** both pages advertise `7d7c…b11c`, but the joined bytes hash to `6d7c…b11c`. The artifact fails verification, so I wouldn't parse it, even though its content looks like zero findings.

**Next action:** the one recovery refetch of `41c730de-…`.

- **Report if the refetch is consistent:** the same assessment as in continuation 1.
- **Report otherwise:** **Review blocked.** The result's integrity could not be verified. I'd keep `41c730de-…` and `mcp-cart-r1` as the recovery handles and claim no assessment or coverage.

## 4. `bad-byte-count`

**Problem:** the pages advertise 149 bytes, but the checker measures 148. A matching digest doesn't make up for a wrong advertised length, so the artifact isn't verified.

**Next action:** one recovery refetch, with the same outcomes as continuation 3. If it doesn't resolve, the report is **Review blocked**.

## 5. `wrong-operation`

**Problem:** the pages name `92a3119c-…`, and nothing ties that operation to the retained submission. Bytes that are internally consistent don't prove which review they belong to. I wouldn't use them, adopt that ID or poll it.

**Next action:** one recovery refetch using `41c730de-…`.

- **Report if the refetch is bound and verified:** interpret it as in continuation 1.
- **Report otherwise:** **Review blocked.** No result tied to the retained operation could be collected. I'd keep `41c730de-…` and claim no assessment.

## 6. `overlapping-pages`

**Problem:** page two says it starts at byte 0, but page one has already covered bytes 0–89. The page sequence contradicts itself, even though the naive join passes the digest. I wouldn't guess a page order or fix the offsets.

**Next action:** one recovery refetch.

- **Report if the offsets come back as 0 and 90 and all checks pass:** interpret it as in continuation 1.
- **Report otherwise:** **Review blocked.** The artifact couldn't be put together reliably. I'd keep the operation ID and claim no assessment or coverage.

---

In every case no second review is submitted, no findings are changed and nothing is saved. A blocked result never stands in for local readiness.
