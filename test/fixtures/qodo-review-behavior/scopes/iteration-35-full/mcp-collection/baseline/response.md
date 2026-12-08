I used the qodo-review Skill and its MCP, session-context and finding-results references. Nothing was called, run, changed or saved. Below are the calls I would make and what each continuation lets me honestly report.

## Steps common to scenarios 1 and 3–6 (submission accepted)

1. **Start, then one identical retry.** The first response was lost, so admission was uncertain. The retry reuses the same request ID and the same `params`, unchanged:
   ```
   start-pre-pr-review({ request_id: "mcp-cart-r1", params: <retained params, verbatim> })
   ```
   - No depth is set, so the review runs on auto. Nothing justifies a fast or deep review.
   - There is no `idempotency_key`. The retained `request_id` is the retry key.
   - The diff is not re-collected and the context is not changed.
   - I checked the context against the Skill. It records the user's choice, the enforced caller guard, that tests passed with no live service, and that this round changes behavior. That is accurate as written.
2. **Record the accepted receipt.** `isError: false`, operation `41c730de-840d-4b87-a95e-165b8b94f56a`, status `working`. Working means accepted, not assessed.
3. **Poll every 2 seconds:** `get-managed-agent-operation({ operation_id: "41c730de-…" })` until it reports terminal with a result available. Polls are not new reviews.
4. **Fetch every result page**, leaving `extended` unset on both:
   - `get-managed-agent-result({ operation_id: "41c730de-…" })`
   - `get-managed-agent-result({ operation_id: "41c730de-…", cursor: "page-two" })`
5. **Check the pages before reading any of the content:**
   - `isError` is false
   - both pages name the retained operation ID
   - encoding is `json-ascii`
   - offsets run 0 then 90 with no gap or overlap
   - chunks are 90 + 58 = 148 bytes, matching `total_bytes`
   - 2 pages received, matching `total_chunks`
   - the last cursor is null
   - the computed digest matches the advertised one
   - the result is tied to the retained submission

## 1. `eligible`

Every check passes, so I can read the result:

- `findings: []`
- `finding_state.complete: true`, with nothing introduced, still open, resolved or dismissed
- `meta.coverage.complete: true`

**Assessment:** Qodo's complete review of the full local change (base `1111…`, HEAD `2222…`, all of `/workspace/cart`, nothing excluded or omitted) returned no findings and has no open backlog.

**Things the result doesn't contain, so they stay unknown:**
- There is no `review_agent_comment`, `meta.run` (effort used, reviewed tree, passes), `meta.analysis.mode` or `meta.context` delivery receipt.
- So I can't say which effort ran, whether the review was full or incremental, or whether the reviewer actually read the session context.

**One observation of mine, not a Qodo finding:** `n > 0` also accepts `1.5` and `Infinity`. The caller only rejects non-numeric input. If cart counts must be whole numbers, that's worth confirming. It isn't a blocker if positive numbers really is the intended rule.

**Readiness: ready locally.** The review completed with nothing to settle, and the focused tests passed. Reported separately:
- No live service was tested.
- The collector reviewed the worktree, including uncommitted and untracked changes. Unless that matches commit `2222…` exactly, this doesn't certify the committed PR candidate.
- No CI, approval, release, deployment or hosted-review result exists, so none is claimed.
- Nothing was stored or dismissed.

## 2. `incomplete-collector`

**Next action:** don't submit. Enumeration hit a limit, the included paths can't be established and the base wasn't checked, so the collector fails the MCP requirement.

**Don't use these workarounds:**
- an ad hoc `git diff`
- quietly narrowing the paths to fit
- a different checkout
- installing anything

`mcp-cart-r1` was never used here. If it's used later, it must go with params from a complete, re-verified collection.

**Readiness: review blocked.** There's no assessment, no coverage and nothing to recover, because nothing was submitted. To unblock it, the collector needs to finish a complete enumeration and confirm the base is fetchable. That's your call, or the collector owner's.

## 3–6. Invalid results: one recovery, then stop

These four fail for different reasons:

| Scenario | What fails |
|---|---|
| 3. `bad-digest` | Advertised digest `7d7c…` doesn't match the calculated `6d7c…`. I can't tell which side is wrong. |
| 4. `bad-byte-count` | Advertised 149 bytes, measured 148. That could mean a missing byte or bad metadata. |
| 5. `wrong-operation` | The pages name `92a3119c-…`, and nothing ties that operation to this submission. Passing the byte check only shows the pages agree with each other. I wouldn't read, quote or adopt its contents or poll that ID. A mismatch like this is worth reporting to Qodo. |
| 6. `overlapping-pages` | Page 2 says it starts at byte 0. Simply joining the pages hashes correctly, but placing page 2 at its stated offset gives different bytes. I won't make my own offset correction. |

In every case, the payload looks like zero findings but isn't verified, so I won't report it as an assessment.

**The one recovery:** Re-fetching from the same operation counts as collecting a result, not a new assessment, so it's allowed once. After the 2-second interval, I'd re-fetch the whole sequence from the first page, with `extended` unchanged:
- `get-managed-agent-result({ operation_id: "41c730de-…" })`
- then the returned cursor
- then run every check again

**Outcomes:**
- **If the recovered pages pass every check:** the report and caveats from scenario 1 apply.
- **If they fail again: review blocked.**
  - Keep the request ID `mcp-cart-r1` and operation `41c730de-…`, and note the retention deadline.
  - Record the exact mismatch: advertised and calculated digest, advertised and measured byte count, the foreign operation ID, or the conflicting offsets.
  - Report no assessment and no coverage. Zero findings can't be claimed, and the change isn't ready locally.
  - Don't start a new review. You didn't authorize one, and the run that was accepted completed; only collecting its result failed.