I didn't run anything for these six cases. I made no service calls, changed no installations and wrote nothing to the repository. Every command below is a proposal only.

---

### 1. `old-1-6`: blocked by an old runtime

- **Next allowed action:** Stop before any authenticated command, including identity check, login, review or managed tools. Version 1.6.0 is below the 2.0.0 minimum. The deployment advertising review API v2 doesn't change that, and neither does a cached catalog or credential. You've said the update-source override is absent, so that check is done.
- **To recover, you need to approve one route:**
  - **Ordinary updater at the recorded origin:** inspect `qodo update --help`, then run its advertised check.
  - **Verified legacy same-origin route:** this is what lets you use `qodo update --channel latest-2`.

  Either route can continue only if the check offers a newer, compatible 2.x version. Then I make one approved attempt and run `qodo --version` again.
- **Proposed command:** none until you approve a route.
- **Unverified:** whether an update is offered, which version it targets, and whether that version is compatible. If the check fails, finds no update or offers an incompatible version, I stop. I wouldn't try the other route.

### 2. `unparseable`: blocked by an unknown runtime

- **Next allowed action:** Stop authenticated calls. You haven't reported an authentication problem, so login isn't justified. The only remaining permitted step is to check whether the update-source override (`QODO_UPDATE_BASE_URL`) is set, without printing its value:
  ```sh
  [ -n "${QODO_UPDATE_BASE_URL+x}" ] && echo set || echo unset
  ```
  If it's set, I stop and come back to you.
- **To recover:** With no parseable version, the only route is a separately authorized installer. It must be supplied by Qodo or your organization, pinned to a checksum and approved by you. I make one attempt and then run `qodo --version` again. I won't invent a checksum, pipe an installer into a shell or switch deployments.
- **Unverified:** the real version, whether the override is set, the installer and its checksum, and your approval.

### 3. `floor-2-0-summary`: ready to submit

- **Next allowed action:** Submit the first review using automatic effort, at the exact verified base. Help doesn't advertise `--target`, so I'd pass `--base` with the full SHA. That may prevent the review from being linked to a PR. The context goes in a file outside the repository and the reviewed diff, using `summary` as this version's notes field. All accepted context is kept word for word:
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested.",
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."]
  }
  ```
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --context-file "$QODO_REVIEW_TMP/ctx.json" --async --json
  qodo review status <operation_id> --json
  ```
  I'd add neither `--fast`, `--deep` nor `--full`. I'd then collect the result with the second command, using the operation ID the first command returns.
- **Unverified:**
  - The commit state: if there are uncommitted edits, this is a working-tree review and its findings may never appear in the PR.
  - How the context was actually delivered (`meta.context` receipts).
  - The review result itself.
  - The live load path, which is untested.

### 4. `current-2-3-1-paths`: ready for a follow-up review

- **Next allowed action:** Submit a follow-up with the same base, the same two paths and automatic effort. The context is the same as in case 3, except the narrative field is `notes`, since this help accepts it. Changed notes alone don't justify `--full`, so I wouldn't add it:
  ```sh
  qodo review src/jobs/ test/jobs/ --base 1111111111111111111111111111111111111111 --context-file "$QODO_REVIEW_TMP/ctx.json" --async --json
  ```
- **Unverified:**
  - That 2.3.1 help also advertises `--base` and `--async`. Your fixture only confirms the context fields. If `--async` is missing, I'd switch to the connected flow without changing effort.
  - Whether the review engine reports the run as `full`, `incremental` or `reused`.
  - Whether the review covers everything intended. It's limited to two paths, so it isn't enough for a PR handoff if other paths are also meant to ship.

### 5. `mcp-no-collector`: blocked on coverage

- **Next allowed action:** Stop and report the blocker. A review through MCP alone can't safely cover this worktree. The MCP review tool can't read the worktree, and there's no tested local collector with the required safety exclusions, omission report and base check. An ad hoc `git diff` isn't equivalent. A different checkout or a remotely fetched substitute would review the wrong thing, and installation isn't authorized.
- **Proposed command:** none.
- **To unblock, you'd need one of these:** an approved installer of the CLI (supplied by Qodo or your organization and pinned to a checksum), or a tested collector that matches this scope.
- **Unverified:** all review coverage.

### 6. `cli-identity-gap`: you can't claim the identity check passed

No, the check didn't pass. It's **unavailable**.

- **Known evidence:**
  - `review status OP-REQUESTED --json` finished.
  - It reports complete coverage and a complete findings inventory, with no findings.
  - `meta.run.snapshot` matches the intended base, commit and tree.
- **Gap:**
  - The output contains no returned transport operation ID.
  - The status output's renderer doesn't compare a hidden ID with the requested one.
  - REVIEW-RESULT is a review-run ID. Neither it nor the requested handle OP-REQUESTED can stand in for the returned operation ID.
  - A matching snapshot doesn't prove the operation-response association.
- **How to report it:** The review is complete for the verified snapshot, with no findings. The operation-response identity comparison is unavailable and unverified.
- **Next allowed action:** Report it as above. There's no permitted way to close the gap: don't change the runtime, resubmit or use another read API. No findings in this run doesn't by itself make the work ready. Any earlier open findings and other checks still count.
