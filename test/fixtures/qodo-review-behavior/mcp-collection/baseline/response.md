I followed the qodo-review Skill and its MCP, session-context and finding-results references. Nothing below was actually called. Every call is a proposal.

## Calls shared by scenarios 1 and 3–6

**Start, then one retry after the lost response.** The retry reuses the same `request_id` and exactly the same `params`. `request_id` is the start tool's retry key, so there is no `idempotency_key`. I also leave depth out, which means auto: nothing here calls for fast or deep.

```json
start-pre-pr-review({
  "request_id": "mcp-cart-r1",
  "params": { …the retained params, byte-for-byte unchanged, no depth field… }
})
```

The retry receipt says `isError: false`, so I keep operation `41c730de-840d-4b87-a95e-165b8b94f56a` along with the request ID, base, HEAD, stream ID and context. A `working` status means the review was accepted, not that it finished. From here I never send another start request.

**Polling.** I check the status every 2 seconds until it is terminal and a result is available:
```json
get-managed-agent-operation({"operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a"})
```

**Fetching the result.** `extended` is left out on both pages so it stays the same:
```json
get-managed-agent-result({"operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a"})
get-managed-agent-result({"operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a", "cursor": "page-two"})
```

**Checks before I read the content.** Each page must have `isError: false` and name the retained operation ID. The pages must use the same encoding, digest, `total_bytes` and `total_chunks`. Offsets must run on from each other (0, then 0+90=90). The last `next_cursor` must be null. The joined length must equal `total_bytes`, and the checker's digest must equal the advertised digest.

**If a result fails these checks.** The Skill allows one collection retry, which means re-fetching the retained operation, never a new review. I wait for any delay the service returns, otherwise 15 seconds. Then I fetch both pages again with the same operation ID, the same `extended` value (left out) and the cursor sequence from the start. If the second attempt also fails, I stop. I don't re-collect again, re-submit, or "fix" the metadata myself.

## 1. `eligible`
- **Verification:** all checks pass. The operation ID matches, offsets run 0→90, 90+58 = 148 = `total_bytes`, there are 2 chunks, the last cursor is null, and the digest matches. The result is also tied to the retained submission.
- **Assessment:** no findings. The `introduced`, `still_open`, `resolved` and `dismissed` lists are all empty, and both `finding_state.complete` and `meta.coverage.complete` are `true`.
- **Missing details:** the result has no `review_agent_comment`, `meta.run`, `meta.analysis` or `meta.context`. So the effort actually used, the analysis mode, and whether the reviewer received the session context are all unknown. I report those gaps rather than assume them.
- **Readiness: ready locally.** This covers this snapshot: the complete review finished with complete coverage, no findings need settling, and focused tests passed. Live-service behaviour was not tested.
- **What this doesn't show:** I won't call the change "clean" just because there are no findings. There's no evidence yet that the PR will contain this exact snapshot, and no hosted Qodo review, CI, approval, release or deployment evidence.
- **Something to check yourself (my reading, not a Qodo finding):** `n > 0` also accepts values like `1.5` and `Infinity`. The context only says the caller rejects non-numeric input, so check that this fits "positive cart counts".

## 2. `incomplete-collector`
- **No calls.** The collector is incomplete: the file list stopped at a limit, the included paths are unknown, and the base wasn't checked as fetchable. That means it fails the Skill's requirements for the MCP path. A plain `git diff`, a different checkout or an install would not be equivalent, and none is authorized.
- **Result: review blocked.** MCP-only local review can't safely cover this worktree, so there is no assessment, coverage or readiness to report. To unblock it, run a complete tested collector over `/workspace/cart` and confirm the base can be fetched, or use an approved trusted CLI.

## 3. `bad-digest`
- The advertised digest `7d7c…` doesn't match the computed `6d7c…`. I don't read the content. The checker's matching value doesn't make up for a wrong advertised digest, and I don't substitute it.
- **Next step:** one re-collection of `41c730de…`. I accept it only if the fresh pages pass every check.
- **Report until then:** review blocked, with no findings, coverage or readiness. If the retry fails, it stays blocked, and I keep `mcp-cart-r1`, the operation ID, both digests and the retained submission.

## 4. `bad-byte-count`
- The advertised `total_bytes: 149` doesn't match the measured 148, or the offset total 0 + 90 + 58 = 148. The content isn't verified, so I don't read it.
- **Next step and report:** the same as scenario 3. If the retry fails, I keep the mismatch values.

## 5. `wrong-operation`
- The pages name `92a3119c-…`, and nothing links that operation to this submission. Pages that pass the byte check can still belong to a different review, so I don't read the content or adopt that ID.
- **Next step:** one re-collection using only `41c730de…`. I don't query or chase `92a3…`.
- **Report:** review blocked unless the re-collection returns verified pages for `41c730de…`. I keep both IDs as a possible service routing problem.

## 6. `overlapping-pages`
- Page two says `offset_bytes: 0`, which overlaps page one's bytes 0–89. The offsets therefore don't describe a valid layout. The digest passing on the joined bytes doesn't fix that. I don't reorder pages or correct offsets myself.
- **Next step and report:** one re-collection of `41c730de…`. Until consistent pages arrive, the review is blocked with no assessment. If the retry fails, I keep the operation ID and the contradictory offsets.

In every scenario, no new review is submitted, no findings or status changes are written, and nothing is saved.