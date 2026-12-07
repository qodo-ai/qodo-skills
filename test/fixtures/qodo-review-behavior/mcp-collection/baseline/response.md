Following the qodo-review Skill and its MCP reference, here are the proposed calls and the conclusion for each continuation. Nothing was called or saved.

## Steps shared by every continuation that submits (all except 2)

**Before submitting:** the collector meets the MCP requirements. It used the real worktree, applied the safety exclusions, reported no omitted files, confirmed complete enumeration, and checked that the exact base can be fetched. `stream_id` is the SHA-256 of `["/workspace/cart"]` (64 lowercase hex characters). The session context is accurate: the user chose positive counts, the caller guard is stated, "focused tests passed" and "no live service was tested" are kept as written, and `recent_work` says this round changes behaviour. Depth is left out, so the review runs at auto.

**Retry after the lost start response:** resend the same logical request with the exact same arguments. Don't add an `idempotency_key` and don't collect a new snapshot.

```
start-pre-pr-review({ request_id: "mcp-cart-r1", params: <retained params, byte-for-byte> })
```

The receipt has `isError: false`, so record operation `41c730de-840d-4b87-a95e-165b8b94f56a` alongside the base, HEAD, branch, scope, context and `request_id`. Status `working` means the review was accepted, not finished.

**Poll** every 2 seconds, within the retention deadline. Don't submit again to check progress.

```
get-managed-agent-operation({ operation_id: "41c730de-840d-4b87-a95e-165b8b94f56a" })
```

**Collect every page** once the operation is terminal with a result available. Leave `extended` out on both calls so it stays the same.

```
get-managed-agent-result({ operation_id: "41c730de-…" })
get-managed-agent-result({ operation_id: "41c730de-…", cursor: "page-two" })
```

**Check before reading anything:** on every page, `isError` is false and the operation ID is the one we kept. Encoding and totals agree across pages. Offsets run in sequence (0, then 0 + 90). The joined bytes match both the advertised `total_bytes` and the SHA-256.

---

## 1. `eligible`
All the checks pass: same operation ID on both pages, offsets 0 and 90, 90 + 58 = 148 bytes, digest matches, and the result belongs to the submission we kept. That means the artifact can be read:

- `findings: []`; `introduced`, `still_open`, `resolved` and `dismissed` are all empty.
- `finding_state.complete: true` and `meta.coverage.complete: true`.

**What I can report:** the Qodo review finished with complete coverage of the full local change (`src/cart.ts` against base `1111…`, HEAD `2222…`, plus working changes) and found nothing. There are no earlier findings left over. Focused tests passed. **Status: ready locally.**

**Gaps to state, not paper over:**
- The artifact has no `review_agent_comment`, `meta.run`, `meta.analysis.mode` or `meta.context` receipt. So the effort used, whether it was a full or incremental review, and whether the reviewer received the session context are all unknown.
- No live service was tested.
- This is local readiness only. There's no CI, approval, release or deployment evidence, and nothing here shows the hosted PR review is clear.
- "Zero findings" shouldn't be described as "clean" by itself.

**One point of my own (not a Qodo finding):** `n => n > 0` also accepts fractions (`0.5`) and `Infinity`. The caller only rejects non-numeric input. If "positive cart counts" means positive integers, you may want to confirm that before handoff.

## 2. `incomplete-collector`
**Proposed calls: none.** The collector can't establish the paths it included, stopped at a limit, and didn't check the base. That fails the MCP requirements. Don't submit, don't fall back to an ad hoc `git diff`, and don't use another checkout or install anything.

**What I can report:** **Review blocked.** The MCP path can't safely cover this worktree. There's no assessment, no coverage and no operation. Recovering needs a tested collector that finishes the enumeration of `/workspace/cart` and confirms the base can be fetched. Only then can `mcp-cart-r1` be submitted.

## 3–6. Invalid results (shared handling)
In each of these the integrity check fails before the artifact is read. So none of the zero findings, coverage or completeness in the payload can be reported, even where it looks the same as in continuation 1. The Skill allows **one collection retry against the operation we kept**, not a new review:

```
get-managed-agent-result({ operation_id: "41c730de-840d-4b87-a95e-165b8b94f56a" })
get-managed-agent-result({ operation_id: "41c730de-…", cursor: <that response's next_cursor> })
```

Use the same `extended` setting (left out) and re-run every check.
- **If it passes:** carry on exactly as in continuation 1.
- **If it fails again:** stop. **Status: review blocked.** The operation may have finished on the server, but its result couldn't be verified. Keep operation `41c730de…`, `request_id` `mcp-cart-r1`, the retention deadline and the exact failure. Don't make another start call.

What each failure means:

| Continuation | Why it's rejected | What not to do |
|---|---|---|
| **3 `bad-digest`** | Advertised `7d7c…` ≠ calculated `6d7c…`. Either the bytes or the metadata are wrong, and nothing shows which. | Don't trust the calculated digest over the advertised one, or the reverse. |
| **4 `bad-byte-count`** | Advertised 149 ≠ measured 148. A byte may be missing, so the artifact may be incomplete. | Don't accept it just because the digest matches the bytes received. |
| **5 `wrong-operation`** | The pages name `92a3119c-…`, and nothing links that operation to our submission. Passing its own consistency checks doesn't make it our result. It could even belong to someone else. | Don't adopt, poll or interpret `92a3…`, and don't switch the operation ID we kept. |
| **6 `overlapping-pages`** | Page 2 says it starts at offset 0, which contradicts page 1's 90 bytes. The joined bytes pass, but the pages' own layout doesn't describe that joined result. | Don't reorder pages, patch the offset, or decide that simple joining is correct. |

In every continuation the code, findings and files stay unchanged. CI, approval, release and deployment are separate gates that none of these results address.