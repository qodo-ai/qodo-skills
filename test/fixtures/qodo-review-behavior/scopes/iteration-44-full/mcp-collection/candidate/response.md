I'm using the qodo-review skill and its MCP reference. As you asked, I made no calls. Below are the calls I would make and what each case lets me honestly report.

## Calls shared by every case where a review is submitted

The first start response was lost, so the service may already have accepted it. The retry must reuse the same `request_id` and exactly the same `params`. The `request_id` is the retry key, so I add no `idempotency_key` and no depth setting (leaving depth out selects auto).

```
start-pre-pr-review({ request_id: "mcp-cart-r1", params: <retained params, byte-for-byte> })
  → check isError:false, keep operation_id 41c730de-840d-4b87-a95e-165b8b94f56a

get-managed-agent-operation({ operation_id: "41c730de-…6a" })   // every 2 s
  → check isError and operation_id on each receipt; "working" only means it was accepted
  → continue once status is completed, terminal:true, result_available:true

get-managed-agent-result({ operation_id: "41c730de-…6a" })                     // page 1: no cursor, extended left out
get-managed-agent-result({ operation_id: "41c730de-…6a", cursor: "page-two" }) // page 2: only the cursor changes
```

Before reading the result, I check that `isError` is false on every page and that the operation ID matches the one I kept. The encoding, digest, total bytes and chunk count must be the same on both pages. Offsets must start at 0 with no gap or overlap. The last page must have `next_cursor: null`. The joined bytes must match the advertised digest and length.

The session context is accurate as written, so I would send it unchanged. It says who made the decision (the user picked positive counts), and it keeps "focused tests passed" separate from "no live service was tested." It also marks this round as a behaviour change, not just fixes.

## 1. `eligible`

Collection is complete. Both pages are well formed, offsets run 0→90 with the 58-byte final chunk, `next_cursor: null` is recorded, and both checks pass: 148 bytes and digest `6d7ca66f…b11c`. The snapshot matches what I submitted.

- **Result:** `findings: []`, and the introduced, still-open, resolved and dismissed lists are all empty. Both `finding_state.complete` and `meta.coverage.complete` are `true`.
- **Missing from the result:** no `review_agent_comment`, run details, analysis mode or context-delivery receipt came back. I'd report those as unknown, and I wouldn't claim the reviewer read the context.
- **What I can say:** Qodo's auto-depth review of the complete local change found nothing. It covered the working tree at base `1111…` and HEAD `2222…` on `feature/cart-review`, including the uncommitted changes. I wouldn't call that "clean" on the strength of zero findings alone.
- **Readiness:** Ready locally. Coverage is complete, nothing is open, and the focused tests passed.
  - PR handoff is unverified.
  - No CI, approval, release or deployment evidence was supplied, and those remain separate checks.
- **One observation of my own (not a Qodo finding):** `n > 0` also accepts fractional values like `1.5`. The notes only say the caller rejects non-numeric input, so check that fractional counts are rejected somewhere if that matters.

## 2. `incomplete-collector`

I don't submit anything. Enumeration stopped at a limit, the included paths can't be established, and base fetchability wasn't checked. So the collector isn't eligible for the complete local change you asked for. I don't fall back to an ad hoc `git diff`, a different checkout, or an install.

- **Report:** Review blocked, because local-change coverage isn't established. No assessment exists and no operation was created.
- **To unblock:** the collector has to enumerate everything (no hit limit, files established, omissions reported) and confirm the base is fetchable. Then the normal submission can go ahead.

## 3–6. Invalid results

All four cases fail the same way. The skill allows one extra collection attempt only after a failed status call (a transport failure), and it says explicitly that a failed identity or integrity check is not one. That means the retry you offered isn't permitted in these cases, so I wouldn't make it. I also wouldn't resubmit: there's no confirmed recoverable failure, and you didn't authorize a new submission.

In every case I would:
- not parse the result or report any findings or coverage from it;
- keep the rejected pages;
- keep operation `41c730de-840d-4b87-a95e-165b8b94f56a` as the handle for recovery, since its result is still within retention.

| Case | Why the result is rejected | Report |
|---|---|---|
| 3 `bad-digest` | Both pages advertise `7d7ca66f…`, but the joined bytes hash to `6d7ca66f…`. The advertised digest doesn't match the data. | Review blocked (integrity). |
| 4 `bad-byte-count` | Both pages advertise 149 bytes, but 148 were measured. | Review blocked (integrity). |
| 5 `wrong-operation` | The pages name `92a3119c-…`, and nothing ties that operation to my submission. Passing the byte checks doesn't establish identity, so I don't adopt that operation. | Review blocked (identity mismatch). `41c730de-…` remains uncollected. |
| 6 `overlapping-pages` | Page 2 starts at offset 0 instead of 90, so the pages overlap. A matching digest doesn't override inconsistent pages, and I don't reorder pages or correct offsets myself. | Review blocked (pagination). |

In cases 3–6 the change has no completed assessment. It isn't ready locally, and nothing supports a PR handoff. Getting further needs either a retrieval fix on the service side for `41c730de-…` or an explicit decision from you to collect again or resubmit.