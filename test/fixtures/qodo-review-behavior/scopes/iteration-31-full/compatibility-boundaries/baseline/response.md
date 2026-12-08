I applied the qodo-review rules to each fixture without running anything. There were no service calls, no installation changes and no repository writes. Every command below is a proposal for a real runtime that meets the same conditions.

---

### 1. `old-1-6`: blocked by version

- **Next allowed action:** Stop before any authenticated call (identity, login, review or managed tools), report that 1.6.0 is below the 2.0.0 minimum, and ask you to approve one update route.
- **Proposed command:** None until you approve. After approval, the first step would be offline `qodo update --help` to see which check the updater supports. The update itself is allowed only if that check offers a newer compatible 2.x version. If the only path is the legacy 1.x-to-2.x route, `qodo update --channel latest-2` applies only once that route has been selected and verified. It does not count as approval to move to another major version. After one attempt, run `qodo --version` again.
- **Context:** Not prepared. Nothing will be submitted.
- **Unverified:**
  - Whether an updater exists and what version it would offer.
  - The recorded origin and any version holds.
  - Whether this executable has review API v2. The deployment advertising v2, a cached catalog or a stored credential doesn't show that this binary is supported.
- **Note:** The update-source override is absent, so it doesn't stop things here. A failed check, no available update or an incompatible version stops the process. It doesn't switch to another route.

### 2. `unparseable`: blocked by version

- **Next allowed action:** Stop before identity checks, login and reviews. Then check only whether the override is set, without printing its value:
  ```sh
  if [ -n "${QODO_UPDATE_BASE_URL+x}" ]; then echo set; else echo unset; fi
  ```
  If it is set, stop and ask you. If it is unset, an unparseable version can only be recovered with a separately authorized installer from Qodo or your organization, pinned to a checksum. You have neither that installer nor that approval, so this stays blocked.
- **No login:** No missing credentials were reported, and authentication isn't the problem.
- **Unverified:**
  - The real version and whether it is compatible.
  - Where the installer comes from and its checksum. I won't make up a checksum or pipe an installer into a shell.
  - Identity, which hasn't been checked at all.

### 3. `floor-2-0-summary`: ready to submit (first review, auto effort)

- **Next allowed action:** Write the context file somewhere outside the reviewed tree, such as a new temporary directory, and submit once:
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 \
    --context-file "$CTX_DIR/session-context.json" --async --json
  ```
  The command has no `--fast` or `--deep` (auto effort) and no path arguments. Afterwards, poll with `qodo review status <operation_id> --json`.
- **Context:** Help lists only `summary`, so the notes text goes there word for word and the other fields are kept unchanged:
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested.",
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."]
  }
  ```
- **Unverified:**
  - Whether the server accepts the submission and the review result itself.
  - The reviewed commit and tree SHAs in `meta.run`, which need to match the intended snapshot.
  - Whether coverage and the findings list are complete.
  - How the context was delivered, shown in `meta.context.*`. Even `inline` only confirms the context was prepared, not that the reviewer read it.
  - Live load, which remains untested.

### 4. `current-2-3-1-paths`: ready to submit (follow-up)

- **Reason for another review:** New changes are waiting for review.
- **Next allowed action:**
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 \
    --context-file "$CTX_DIR/session-context.json" --async --json src/jobs/ test/jobs/
  ```
  The base and both paths stay the same, effort stays auto, and there is no `--full`. Changed notes and a complete previous review don't justify a fresh full review.
- **Context:** The same decisions, notes and recent_work as case 3, with the narrative under `notes` because help accepts it.
- **Unverified:**
  - Whether the Engine runs incrementally, reuses the previous review or falls back to a full review. Report `meta.analysis.mode` and any fallback reason; don't promise reuse.
  - Whether coverage and the findings list are complete, and the contents of `still_open`.
  - Anything outside `src/jobs/` and `test/jobs/`. This result can't certify other files or a larger PR scope.

### 5. `mcp-no-collector`: review blocked (coverage)

- **Next allowed action:** Report the blocker and don't call `start-pre-pr-review`. The MCP server can't read this worktree. There is no tested collector that applies the safety exclusions, reports omitted files and confirms the base can be fetched. A quick `git diff` isn't equivalent, and a different or remotely fetched checkout would not be this worktree.
- **Ways to unblock, each needing your decision:**
  - Authorize installing the CLI with a checksum-pinned installer from Qodo or your organization.
  - Provide a tested local collector for this scope.
- **Unverified:** Everything about the review. No coverage exists.

### 6. `cli-identity-gap`: you can't claim the identity check passed

**What the evidence shows:**
- The status read was requested for `OP-REQUESTED`, the operation you kept from submission.
- It completed with complete coverage, a complete findings list and no findings.
- `meta.run.snapshot` matches the intended base, commit and tree.

**The gap:**
- The response doesn't return a transport operation ID.
- `REVIEW-RESULT` is a review-run ID, which is a different kind of identifier. It can't stand in for the operation ID.
- The trusted renderer explicitly doesn't compare the hidden ID with the requested one.

So the operation-response identity check is **unverified**, not passed and not failed. The only link between the request and this response is that you asked for `OP-REQUESTED`. The matching snapshot supports that this result covers the intended code, but it doesn't confirm which operation the response came from.

**What you can report:** "Completed assessment of the intended base, commit and tree with complete coverage and no findings. The returned result doesn't include the operation ID, so the response-to-operation identity check couldn't be performed."

**Next steps:**
- Before calling it ready locally, still read the warnings and `review_agent_comment`, and confirm the relevant checks passed. Zero findings alone doesn't make it clean.
- Don't resubmit, switch to another read API or change the runtime to try to close this gap.
