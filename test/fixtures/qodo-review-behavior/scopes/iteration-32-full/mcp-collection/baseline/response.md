I loaded the qodo-review Skill and read its MCP execution, session-context, finding-results and recovery references. I made no MCP calls, ran no shell, changed no findings and wrote no files. Everything below is a proposal.

## Shared path (cases 1 and 3–6)

The collector meets the Skill's requirements for an MCP review. It used the real worktree, applied the safety exclusions, reported no omitted files, completed enumeration and confirmed the exact base is fetchable. The `stream_id` is a 64-character lowercase hex SHA-256 of `["/workspace/cart"]`, as the reference specifies. The context is accurate: `recent_work` says this round changes behavior, and the notes say only focused tests passed and no live service was tested.

**Start, after the lost first response.** Retry once with the same `request_id` and the exact retained `params`. Don't add a `depth` (leaving it out selects auto, the Skill's default), don't add an `idempotency_key`, and don't collect a new snapshot:

```
start-pre-pr-review({ request_id: "mcp-cart-r1", params: <retained params, byte-for-byte> })
```

The receipt has `isError: false`, so I keep operation `41c730de-840d-4b87-a95e-165b8b94f56a` with the submitted base, commit, scope and context. "Working" means the review was accepted, not that it finished. I would not submit again to check on it.

**Poll every 2 seconds, within the retention deadline:**

```
get-managed-agent-operation({ operation_id: "41c730de-840d-4b87-a95e-165b8b94f56a" })
```

**Once it's terminal with a result available, fetch every page.** `extended` stays omitted on both calls:

```
get-managed-agent-result({ operation_id: "41c730de-…-165b8b94f56a" })
get-managed-agent-result({ operation_id: "41c730de-…-165b8b94f56a", cursor: "page-two" })
```

Before reading the content, I check that each page:
* has `isError: false`
* names the retained operation
* uses a consistent encoding, digest, total size and chunk count
* starts where the previous page ended, with no gaps or overlaps

The final offset plus chunk length must equal `total_bytes`, and the joined bytes must match the advertised digest and length.

**Recovery rule for invalid results.** I'd allow one recovery: fetch the retained operation again from the first page, with no cursor and `extended` unchanged, and never mix pages from different fetches. Fetching a result isn't a new review. No new submission is authorized. If the recovery also fails, I'd keep the operation ID and report the review as blocked.

## 1. `eligible`

Every check passes: same operation, offsets 0+90 and 90+58 add up to 148 = `total_bytes`, the digest matches, there are two chunks, and the result belongs to the retained submission. The joined artifact is valid JSON:

```json
{"findings":[],"finding_state":{"complete":true,"introduced":[],"still_open":[],"resolved":[],"dismissed":[]},"meta":{"coverage":{"complete":true}}}
```

**What I can report:** Qodo completed its assessment of the full change against base `1111…` at HEAD `2222…`. It found nothing new, nothing still open, and nothing resolved or dismissed. Both the finding inventory and the coverage are marked complete. Focused tests passed.

**Status: ready locally.** Some things are still unknown or need to be said plainly:
* The artifact has no `meta.context` receipt, so I can't confirm the reviewer received the session context.
* `meta.run` is missing, so the actual effort (auto was requested), the passes run and the tree SHA are unknown.
* `meta.analysis.mode` and `review_agent_comment` are missing.
* Zero findings alone doesn't make the change "clean." No live service was tested.
* This is not a hosted Qodo result. CI, approval, release and deployment are separate checks with no evidence supplied.

**One observation of my own, not a Qodo finding:** `n > 0` also accepts `1.5` and `Infinity`. The notes only say the caller rejects non-numeric input, so whole-number counts aren't enforced anywhere we've seen. Since you chose "positive cart counts," you may want to confirm that fractional values can't reach this function.

## 2. `incomplete-collector`

**Proposed calls: none.** I would not call `start-pre-pr-review`. Enumeration stopped at a limit, the included paths are unknown and the base wasn't checked, so the collector fails the requirements. I wouldn't send a partial diff, use an ad hoc `git diff`, switch to a different checkout or install anything.

**Status: review blocked.** No review has been done and coverage is zero. The fix is a collector run that completes. The recovery rule doesn't apply because there's no operation to recover.

## 3. `bad-digest`

The advertised digest (`7d7c…`) doesn't match the bytes (`6d7c…`). I would not interpret the artifact, even though it looks like zero findings. Proposed step: one full re-fetch of `41c730de…`.
* **If the re-fetch checks out:** report as in case 1.
* **If it doesn't, or isn't done:** review blocked by a failed integrity check. Keep the operation ID, make no assessment, claim no coverage and don't resubmit.

## 4. `bad-byte-count`

The pages advertise 149 bytes, but the offsets and the checker give 148. The artifact contradicts itself: a byte may be missing, or the metadata is wrong. A matching digest doesn't settle that. Proposed step: one full re-fetch.
* **If it doesn't verify:** review blocked, same reporting as case 3.

## 5. `wrong-operation`

The pages are internally consistent, but they belong to `92a3119c…`, and nothing links that operation to `mcp-cart-r1`. Passing the integrity check doesn't prove the result is ours. I would not adopt it, poll it or report its findings as this review. Proposed step: one re-fetch naming `41c730de…`.
* **If it still returns another operation:** review blocked. Keep both IDs and report the mismatch.

## 6. `overlapping-pages`

Page 2 says it starts at byte 0, which overlaps page 1's bytes 0–89. The pages don't form one continuous artifact. A digest match on the simple concatenation doesn't resolve this, and I wouldn't reorder pages or correct the offsets myself. Proposed step: one full re-fetch.
* **If the offsets still overlap:** review blocked. No assessment can be reported, and I keep the operation ID.

In cases 3–6, if the single recovery fails, no findings or coverage can be reported.
