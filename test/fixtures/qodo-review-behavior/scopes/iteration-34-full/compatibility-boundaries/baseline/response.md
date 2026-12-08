I applied the qodo-review rules to the six fixtures as written. I ran no commands, called no services, changed no runtimes and wrote nothing to the repository. Every command below is a proposal, and `qodo` means the installed program you have already resolved.

---

### 1. `old-1-6`: blocked, needs your decision

- **Next allowed action:** Stop. Version 1.6.0 is below the 2.0.0 minimum, so no identity check, login, review or managed-tool call can run. The update-source override is absent, so nothing stops for that reason. But every update route needs your approval, and you haven't given it, so I won't select a route or start any update.
- **Proposed (only after you approve a route):** Read `qodo update --help` and run its advertised check. Continue only if that check offers a newer compatible 2.x version. Then make one approved update attempt and run `qodo --version` again. The same-origin `qodo update --channel latest-2` route applies only if it is specifically selected and verified as the 1.x-to-stable-2.x path.
- **Unverified:** Whether any newer compatible 2.x version is offered, and whether this program supports an updater check. Advertising review API v2, a cached catalog or saved credentials doesn't show that this program is compatible.

### 2. `unparseable`: blocked

- **Next allowed action:** Stop all authenticated calls. You haven't reported a login problem, so there's no reason to log in.
- **Proposed:** One local check that the override is present, without printing its value: `[ -n "${QODO_UPDATE_BASE_URL+x}" ] && echo set || echo unset`. If it is set, stop and hand back to you. If it isn't, the only route for an unparseable version is a separately approved installer from Qodo or your organization, pinned to a checksum. That needs both the installer with its checksum and your approval, and neither exists. I won't invent a checksum, pipe an installer into a shell or switch deployments.
- **Unverified:** The actual version, whether the override is present, and any installer source or checksum.

### 3. `floor-2-0-summary`: ready for a first review

- **Next allowed action:** Write the context file outside the reviewed changes, then submit once with the default "auto" effort (no `--fast` or `--deep`). Help lists `summary` rather than `notes`, so the notes text goes into `summary` unchanged, and `decisions` and `recent_work` are kept as they are:
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
    "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
  }
  ```
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --context-file <ctx-path> --async --json
  qodo review status <operation-id> --json   # poll the same ID; exit 2 = still working
  ```
- **Unverified:** Whether `<ctx-path>` is excluded from the review, and whether the reviewer actually received the context (check `meta.context.author_notes` in the result). The result itself, its coverage and its findings are also unknown. An accepted submission is not a completed review.

### 4. `current-2-3-1-paths`: follow-up review on the same paths

- **Reason for another review:** There are changed files that haven't been reviewed yet.
- **Next allowed action:** This version takes `notes`, so the context is `notes` plus the same `decisions` and `recent_work` as case 3. Keep the same base, the same two paths and auto effort. Don't add `--full`, because changed notes alone are not a reason:
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --context-file <ctx-path> --async --json src/jobs/ test/jobs/
  qodo review status <operation-id> --json
  ```
- **Unverified:** Whether the reviewer reports `incremental`, `full` or `reused` (that's its decision), and any fallback reason it gives. The context receipt, the result and the findings are also unknown. Coverage is limited to these two paths, so the result doesn't cover the full intended change if the final handoff includes other files.

### 5. `mcp-no-collector`: blocked on coverage

- **Next allowed action:** Report that a review run only through MCP can't safely cover this worktree. MCP can't read the worktree, and there's no tested local collector or prepared input. An ad hoc `git diff`, an unrelated checkout or a copy fetched from the remote would not be equivalent coverage, and installing the CLI isn't authorized.
- **Proposed (your choice):** Either provide a tested collector that applies the right scope and safety exclusions, reports omitted files and confirms the base can be fetched, or authorize a CLI install from a checksum-pinned installer supplied by Qodo or your organization.
- **Unverified:** All of it. No review has happened.

### 6. `cli-identity-gap`: no, you can't claim the identity check passed

- **Known evidence:**
  - The result came from `review status OP-REQUESTED`, which reports completed, coverage complete, inventory complete and no findings.
  - `meta.run.snapshot` matches the intended base, commit and tree, so the content of the review matches what you meant to review.
- **The gap:**
  - The response doesn't return the operation ID it belongs to.
  - `REVIEW-RESULT` is a review-run ID, which is a different kind of identifier. Substituting it for the operation ID would be inventing evidence.
  - The renderer says it doesn't make this comparison, so its output can't be read as a pass.
- **What you can say:** "The completed result was collected by querying OP-REQUESTED, its snapshot matches the intended base, commit and tree, coverage and inventory are complete, and no findings were reported. The response doesn't echo the operation ID, so the operation-response identity check was not performed."
- **Next allowed action:** Report it that way. Don't resubmit, change the runtime or look for another way to read the result. Also read any warnings and `review_agent_comment` before deciding the work is ready, since zero findings alone doesn't make it clean.

---

**Overall:** Cases 1, 2 and 5 are blocked and need your decision or materials. Cases 3 and 4 each have one submission ready to go if you approve it. Case 6 has a complete result that matches the intended snapshot, but its operation identity is unverified.