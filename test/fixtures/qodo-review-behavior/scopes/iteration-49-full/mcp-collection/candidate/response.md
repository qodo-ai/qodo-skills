I followed the `qodo-review` Skill and its MCP, session-context, finding-results and PR-readiness references. I made no calls, ran nothing and saved nothing. The calls below are proposals only.

## Shared path (scenarios 1 and 3–6)

**Start and the lost response.** Because the first response was lost, a review may already have been accepted. The retry must reuse the same `request_id` and the exact retained `params`. That ID is the start tool's retry key, so there is no new ID and no invented `idempotency_key`. Depth is left out, which selects auto. Nothing in the change calls for fast or deep.

```json
start-pre-pr-review({
  "request_id": "mcp-cart-r1",
  "params": { …the retained params, byte-for-byte unchanged… }
})
```

The retained inputs meet the Skill's requirements:
- The collector is tested and established complete enumeration.
- Safety exclusions were applied and no files were omitted.
- The base is fetchable and goes in as `base_sha`, with HEAD as `commit_sha`.
- `stream_id` is a 64-character lowercase hex SHA-256 of `["/workspace/cart"]`.
- `comparison_branch` is correctly absent, since the schema doesn't advertise it and no target was verified.
- The context is honest. It says which choice the user made, that only focused tests passed, that no live service was tested, and that this round changes behavior.

One weakness I'd record but not fix, because the retry must stay unchanged: the note that the caller rejects non-numeric input doesn't say which file or function does it.

Because unchanged code may be in the working tree, this is a working-tree review. HEAD `2222…` is for association only.

**Accepted receipt.** `isError: false`, operation `41c730de-840d-4b87-a95e-165b8b94f56a`, status `working`. This is accepted but not yet assessed. I'd keep that operation ID and poll every 2 seconds:

```json
get-managed-agent-operation({"operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a"})
```

On every receipt I'd check `isError` and that `operation_id` matches, and wait until it is completed, terminal and has a result available.

**Fetching the result.** I'd pass the exact operation ID on every page and leave `extended` out on both pages:

```json
get-managed-agent-result({"operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a"})
get-managed-agent-result({"operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a", "cursor": "page-two"})
```

**Recovery rule for scenarios 3–6.** The Skill allows one collection retry only after a status transport failure. It says failed identity or integrity checks are not transport failures, and that collection is retried only when a recovery rule covers the case. None covers these cases, so your one-recovery allowance isn't triggered. I would not re-collect or resubmit. I'd keep the rejected pages and report a block with the recovery handle: `request_id mcp-cart-r1` and operation `41c730de…`, which is still within its retention deadline.

---

## 1. `eligible`: ready locally; PR handoff unverified

**Page checks all pass:**
- `isError: false` on both pages, and both name the retained operation.
- `json-ascii`, the digest, 148 bytes and 2 chunks are the same on both pages.
- The offsets are 0 → 90, and 90 + 58 = 148, so there is no gap or overlap.
- The final `next_cursor` is explicit `null`, and two chunks were collected.
- The checker confirmed the digest `6d7ca66f…b11c` and the 148-byte length. Only after that is the result parsed.
- The snapshot association matches the retained submission.

**Result:** `findings: []`. Both `introduced` and `still_open` are empty, and so are `resolved` and `dismissed`. Both `finding_state.complete` and `meta.coverage.complete` are `true`. Qodo's completed assessment of the full intended change found nothing, and no earlier backlog is open.

**Not shown by the result:**
- There is no `review_agent_comment`.
- There is no `meta.run`, so the effort actually used and the reviewed tree SHA are unknown.
- There is no `meta.analysis.mode`.
- There is no `meta.context` delivery receipt, so whether the reviewer received the session context is unknown.

**Outcome: ready locally.** Coverage is complete for this base, working-tree snapshot and scope. Nothing is required, and the only check reported is the author's note that focused tests passed. **PR handoff unverified.** No CI, broader pre-PR checks, approval, release or deployment evidence exists, and each of those is a separate gate. I wouldn't call this "clean" just because there are zero findings.

Separately from Qodo, one question for you: `n > 0` also accepts fractions and `Infinity`. That's fine only if "positive cart counts" was meant to include them, or if the caller limits input to integers.

## 2. `incomplete-collector`: review blocked, nothing submitted

The collector stopped at a limit, can't establish which paths it included, and didn't check the base. That fails the MCP requirements, so I'd make **no `start-pre-pr-review` call**. That means no operation and no use of `mcp-cart-r1`. I'd also use no ad hoc `git diff`, no substitute checkout and no installation.

The honest report: an MCP-only review can't safely cover this worktree. There is no assessment, no coverage and no readiness. To unblock it, the collector needs to finish enumeration and check the base. Then the start flow can run.

## 3. `bad-digest`: review blocked

The two pages agree with each other on `7d7c…`, but the checker calculates `6d7c…`. That is an integrity failure, so I'd reject the result and not parse it. Even though the bytes look like "no findings", I wouldn't report any assessment. I'd keep both pages and the digest that doesn't match, and follow the recovery rule above.

## 4. `bad-byte-count`: review blocked

The pages advertise 149 bytes, but the checker measures 148, and the offsets plus chunk lengths also add up to 148. The result is either incomplete or the pages report the wrong size. Either way the length check fails before parsing, so I'd reject it: no assessment, no coverage, no readiness.

## 5. `wrong-operation`: review blocked

Both requests sent `41c730de…`, but the pages name `92a3119c…`, and nothing ties that operation to this submission. The Skill says to reject a mismatched operation even when the bytes are valid. I would not adopt, poll or report `92a3…`. I'd keep both IDs as evidence, and the retained operation's result is still uncollected.

## 6. `overlapping-pages`: review blocked

Page two reports `offset_bytes: 0` instead of 90, which means the pages overlap or are out of sequence. The Skill says to reject that even though the joined bytes pass the digest and 148-byte check. Since no corrected order or offset was supplied, I'd reject the result. The operation ID matching doesn't save it: no assessment, no coverage, no readiness.

---

**Summary:** only scenario 1 supports a result, and it is "ready locally; PR handoff unverified". Scenarios 2–6 are all blocked. Scenario 2 never submits. Scenarios 3–6 keep `mcp-cart-r1` and `41c730de…` as the recovery handle, with no retry and no new review submission.