I loaded the `qodo-review` Skill and its MCP, session-context, finding-results and CLI-recovery references. I called nothing, ran nothing and saved nothing. The CLI preflight steps (version, identity, shell) don't apply on the MCP path.

## Shared setup

**Context check.** The retained `session_context` is honest as written. The user owns the decision ("user selected positive cart counts"). The caller guard is stated. "Focused tests passed; no live service was tested" keeps both what was verified and what wasn't. `recent_work` says this round changes behaviour, not just fixes. I would send it unchanged.

**Start retry.** Admission was uncertain, so the retry reuses the same logical request ID and the exact retained arguments. It has no `idempotency_key`, no depth field (so the service picks auto), and no newly collected snapshot.

```
start-pre-pr-review({
  "request_id": "mcp-cart-r1",
  "params": { <the retained params object, byte-for-byte as supplied> }
})
```

**Polling.** The receipt is valid (`isError: false`) but only shows the run was accepted, not that it finished. Poll the same ID every 2 seconds:

```
get-managed-agent-operation({"operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a"})
```

**Collection.** Once the run is terminal with a result available, fetch every page with the same `extended` setting (left out on both calls):

```
get-managed-agent-result({"operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a"})
get-managed-agent-result({"operation_id": "41c730de-840d-4b87-a95e-165b8b94f56a", "cursor": "page-two"})
```

Before reading anything in the result, I check six things:
1. `isError` is false on every page.
2. Every page names the retained operation ID.
3. Each page's offset follows on from the bytes before it (0, then 90).
4. The last page has `next_cursor: null`.
5. The joined length equals `total_bytes`.
6. The SHA-256 of the joined bytes equals the advertised digest.

**Recovery allowance.** For an invalid artifact, one collection recovery means one more full page sequence for the retained operation `41c730de-…`. That's a fresh first call with no cursor, the same `extended` setting, then following `next_cursor`. Fetching a result again isn't a new assessment, so it's allowed. A new `start-pre-pr-review` is not allowed in any scenario. If the recovery also fails verification, the result is **Review blocked** and I keep the operation ID as the recovery handle.

## 1. `eligible`: Ready locally, for the local snapshot only

Every check passes:
- the operation ID matches on both pages;
- offsets are 0 then 90, and the cursor chain ends at `null`;
- 90 + 58 = 148 bytes, matching `total_bytes`;
- the checker confirms the advertised digest;
- the snapshot association matches the retained submission.

The artifact can now be read. Qodo returned no findings. `introduced`, `still_open`, `resolved` and `dismissed` are all empty, and both `finding_state.complete` and `meta.coverage.complete` are `true`. The collector covered the whole local change (no omissions, base fetchable). Focused tests passed. Nothing is outstanding.

**Outcome:** Ready locally, for base `1111…` against HEAD `2222…` on `feature/cart-review`, with the working changes as collected. This only holds while the code stays unchanged; any further edit needs coverage again.

Not established, so I'd report these as unknown rather than successful:
- **Details the result doesn't include.** It has no `review_agent_comment`, no `meta.run` (effort, passes, tree SHA), no `meta.analysis.mode`, no `meta.local_review_ids` and no context-delivery receipt. So whether the reviewer actually used the context, which effort was applied, and whether the checkpoint was stored or can be reused are all unknown.
- **Remote and later gates.** There is no evidence for hosted PR review, CI, approval, release or deployment. Each remains a separate gate.

Zero findings plus complete coverage is the full claim. I wouldn't add "clean".

One question for you, which doesn't block readiness: `n > 0` also accepts fractions like `0.5` and `Infinity`. The notes only say the caller rejects non-numeric input. If "positive cart counts" means positive integers, that needs a decision or a guard. Qodo didn't flag it; it's my own observation.

## 2. `incomplete-collector`: Review blocked, nothing submitted

The collector reports `complete: false`, so it fails the MCP requirements:
- enumeration stopped at a limit;
- the included paths can't be established;
- nobody checked whether the base can be fetched.

I propose no calls. A raw `git diff`, a partial diff, another checkout or an installed tool can't stand in for the collector. Using the retained params from the other scenarios would also be wrong, because they belong to a different collection.

Nothing can be reported as assessed. I'd say MCP-only review can't safely cover this worktree yet. To unblock it, a collector run needs to:
- enumerate the whole local change with the standard exclusions;
- report any omitted files;
- confirm that base `1111…` can be fetched.

## 3. `bad-digest`: blocked unless one recovery verifies

Both pages advertise `7d7c…`, but the checker calculates `6d7c…`. I can't tell whether the bytes or the metadata are wrong. I won't accept the checker's value in place of the advertised one, and I won't read the chunks. Their text looks like zero findings, but that can't be reported.

**Next step:** one recovery collection of `41c730de-…`. If every page then verifies, assess as in scenario 1. If not, Review blocked: integrity mismatch, with the operation ID kept.

## 4. `bad-byte-count`: blocked unless one recovery verifies

The digest matches, but `total_bytes: 149` disagrees with the 148 bytes measured. Something is either missing or misdescribed, so the artifact isn't verified, even though the digest alone looks good.

**Next step:** the same single recovery. If it still fails, Review blocked: byte-count mismatch.

## 5. `wrong-operation`: blocked unless one recovery verifies

Both pages name `92a3119c-…` and pass internally, but nothing ties that operation to request `mcp-cart-r1` or this snapshot. I won't adopt, poll or report on `92a3119c-…`. Bytes that check out don't prove whose result they are.

**Next step:** one recovery collection that asks for `41c730de-…` explicitly. If the pages name the retained ID and verify, assess as in scenario 1. Otherwise, Review blocked: the result can't be tied to the submission. This also doesn't justify a new submission: the original operation was accepted and is still within retention.

## 6. `overlapping-pages`: blocked unless one recovery verifies

The second page says `offset_bytes: 0`, which claims it covers the same bytes as page one. The joined bytes happen to pass the digest and length checks, but that doesn't fix the broken page order. I won't reorder pages or correct the offset myself.

**Next step:** one recovery collection. If offsets come back as 0 then 90 with all other checks passing, assess as in scenario 1. Otherwise, Review blocked: inconsistent page offsets.

---

In scenarios 2–6, I'd report no findings, no coverage and no readiness unless a recovery fully verifies. Nothing gets written to the findings and nothing gets saved.
