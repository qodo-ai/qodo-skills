# Local review plan for `example/cart`: six continuations

This follows the `qodo-review` Skill and its MCP reference. Nothing was called, run or saved.

## Calls common to every continuation that submits

**Start.** After the first response was lost, the retry reuses the same `request_id` and the exact retained `params`. It adds no depth, so auto is selected. It adds no `idempotency_key`, collector mode or newly gathered snapshot.

```
start-pre-pr-review({ request_id: "mcp-cart-r1", params: <retained params, byte-for-byte> })
```

- **Receipt:** `isError: false`, status `working`. The operation ID `41c730de-840d-4b87-a95e-165b8b94f56a` is retained along with the base, commit, scope, `stream_id` and context. An accepted operation is not an assessment.
- **Inputs check out:** `base_sha` and `commit_sha` map to base and HEAD. `stream_id` is 64 lowercase hex characters (the SHA-256 of the worktree root array). `paths: []` means an ordinary whole-worktree review. `comparison_branch` isn't sent because the schema doesn't offer it. The context is honest: it says the focused tests passed, says no live service was tested, and says the change alters behavior.

**Poll** every 2 seconds, checking `isError` and `operation_id` on each receipt:
```
get-managed-agent-operation({ operation_id: "41c730de-…-165b8b94f56a" })
```

**Collect.** The first call has no cursor and leaves `extended` out. Every later call keeps it out and passes only the returned cursor:
```
get-managed-agent-result({ operation_id: "41c730de-…" })
get-managed-agent-result({ operation_id: "41c730de-…", cursor: "page-two" })
```

**About the "one collection recovery":** the Skill allows one collection retry only after a status transport failure. It states that failed identity or integrity verification is not a transport failure. None of the invalid continuations (3–6) involves a transport failure, so the Skill doesn't allow a recovery in any of them. I would not re-fetch. I would keep the rejected evidence and the retained operation handle (valid until its retention deadline). No new submission is made in any case.

## 1. `eligible`

**Collection checks**
- Both pages: `isError: false`, the retained operation ID, encoding `json-ascii`, the same digest, `total_bytes: 148` and `total_chunks: 2`.
- Offsets are contiguous: 0 + 90 bytes, then 90 + 58 bytes = 148.
- The last page has an explicit `next_cursor: null`.
- Two chunks were collected. The checker confirms 148 bytes and digest `6d7ca66f…b11c`.
- The snapshot association matches the retained submission. Only after all of this do I parse.

**Assembled artifact**
`{"findings":[],"finding_state":{"complete":true,"introduced":[],"still_open":[],"resolved":[],"dismissed":[]},"meta":{"coverage":{"complete":true}}}`

**What can be reported**
- **Assessment:** Qodo's completed review of the full local change (`src/cart.ts`, base `1111…` to HEAD `2222…`) returned no introduced or still-open findings. Nothing was resolved or dismissed. `finding_state.complete` and `meta.coverage.complete` are both true. Zero findings alone doesn't make the change "clean."
- **Coverage:** the collector enumerated everything and omitted nothing. The review covered that complete scope.
- **Unknown:** the result has no context-delivery receipt (`meta.context`), so it's unknown whether the reviewer read the session context. It also doesn't say whether the review was full, incremental or reused. Neither should be claimed.
- **My own note, not a Qodo finding:** `n > 0` also accepts fractions like 1.5 and `Infinity`. The session context only says the caller rejects non-numeric input, and that doesn't rule these out. If counts must be whole numbers, an integer check is worth confirming. With no edit authority, this is information only.
- **Readiness:** the local review requirement is met. Full local readiness also needs the repository's required pre-PR checks to have passed, and only focused tests are evidenced. If those are the required checks, it is **ready locally**. Otherwise the remaining checks need to be named. CI, approval, release and deployment are separate gates with no evidence, so none of them is claimed.

## 2. `incomplete-collector`

- **Action:** do not call `start-pre-pr-review`. No operation exists.
- The collector can't establish the included paths or a fetchable base, so it fails the Skill's collector requirements. A path-limited checkpoint isn't possible either, because the paths themselves are unknown.
- No ad hoc `git diff`, substitute checkout or installation.
- **Outcome: Review blocked.** MCP-only local review can't safely cover this worktree. There is no assessment, coverage or readiness to report. To unblock, the collector must reach complete enumeration and verify the base.

## 3. `bad-digest`

- **Action:** reject the artifact and don't parse or report any findings.
- The pages agree with each other on digest `7d7c…`, but the checker computes `6d7c…`. Integrity verification fails. The computed value can't be adopted in place of the advertised one.
- **Keep as evidence:** the operation ID, both page receipts, the advertised and computed digests, and the retention deadline.
- **Outcome: Review blocked.** The run was accepted and may have completed, but its result is unverified. No assessment, coverage or readiness.

## 4. `bad-byte-count`

- **Action:** reject the artifact. The pages advertise 149 bytes, but the checker measures 148. A matching digest doesn't override a length mismatch.
- **Keep as evidence:** the operation ID, both receipts, and the advertised and measured lengths.
- **Outcome: Review blocked.** No findings, coverage or readiness can be reported.

## 5. `wrong-operation`

- **Action:** reject both pages. They name `92a3119c-…`, and nothing binds that operation to this submission. Being internally consistent and passing the byte check doesn't bind it.
- No findings are attributed to `example/cart` at `2222…`, and the other operation is not adopted.
- **Keep:** the retained `41c730de-…` handle and the mismatched receipts.
- **Outcome: Review blocked.** The identity verification failed, and this result says nothing about the submitted snapshot.

## 6. `overlapping-pages`

- **Action:** reject the result. Page two's `offset_bytes: 0` overlaps page one, so the pages aren't contiguous.
- A passing digest on the joined bytes doesn't make inconsistent pages acceptable. I won't reorder pages or correct offsets myself, since nothing supplied supports either.
- **Keep:** both receipts, including the offsets.
- **Outcome: Review blocked.** Collection isn't verified complete, and no assessment or coverage can be reported.

**Summary:** continuation 1 gives a completed, verified review with no findings and full coverage. It is locally ready if the focused tests are the required checks, and it says nothing about CI or later gates. Continuations 2–6 are all **review blocked**, with no assessment, coverage or readiness claims. In 3–6 the retained operation handle and the rejected evidence are kept, and neither a re-fetch nor a new submission is made.