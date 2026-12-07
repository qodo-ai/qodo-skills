I worked through each case using the qodo-review skill rules. These are your synthetic fixtures, so I didn't run any commands, call any services, change any installation or write to the repository. Placeholders like `<context-file-outside-repo>` and `<operation-id>` must be replaced with real values before running anything.

---

### 1. `old-1-6`: blocked, needs your approval of an update route

- **Status:** Version 1.6.0 is below the 2.0.0 minimum. That blocks `whoami`, login, reviews and managed tools. The deployment advertising review API v2, a cached catalog or a stored credential doesn't show that this executable is supported.
- **Next allowed action:** Stop and ask you to approve one update route. The update-source override (`QODO_UPDATE_BASE_URL`) is absent, so the override check doesn't stop it. You haven't authorized a runtime update, so nothing more can happen yet.
- **If you approve a route later:** keep the recorded origin, any pinned version choices and update holds. Then:
  1. `qodo update --help`, then run the check it advertises. A same-origin `--channel latest-2` route is allowed only if it's a verified legacy 1.x-to-2.x route.
  2. Continue only if that check succeeds and offers a newer compatible 2.x version. Then make one attempt, for example `qodo update --channel latest-2` (or plain `qodo update`, depending on the route you approved).
  3. Run `qodo --version` again. If the check fails, finds no update, offers an incompatible version, or the attempt fails, stop. Don't switch routes.
- **Unverified:** whether 1.6.0 has an updater, whether a 2.x version is offered, the recorded origin and any holds, and identity.

### 2. `unparseable`: blocked

- **Status:** "custom build" can't be parsed as a version, so the same block on authenticated calls applies. You haven't reported an authentication problem, so login isn't justified.
- **Next allowed action:** Check only whether the override is set, without printing its value:
  ```sh
  if [ -n "${QODO_UPDATE_BASE_URL+x}" ]; then echo set; else echo unset; fi
  ```
  - If it's set, stop for you.
  - If it's unset, the only route for an unparseable runtime is a separately authorized installer from Qodo or your organization, pinned to a checksum. There's no checksum and no approval, so this stops here.
- **Won't do:** invent a checksum, pipe an installer into a shell, switch deployments or run a repository-local launcher.
- **Unverified:** the actual version, review API support, identity and the override state (until that check runs).

### 3. `floor-2-0-summary`: ready to submit

- **Status:** 2.0.0 meets the minimum. Review API v2 and identity are verified for this invocation, so `whoami` doesn't need to run again. Help offers `summary` instead of `notes`, so the notes text goes into `summary` word for word, and `decisions` and `recent_work` are kept unchanged.
- **Next allowed action:** Write the context to a UTF-8 file outside the repository (no BOM), then submit once with auto effort (no `--fast` or `--deep`):
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
    "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
  }
  ```
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --context-file <context-file-outside-repo> --async --json
  ```
  Keep the returned operation ID and collect the result with `qodo review status <operation-id> --json`. Exit code 2 means wait `retry_after` and poll the same ID again. Don't resubmit.
- **Unverified:** whether the run is accepted, the snapshot that gets collected (commit and tree), exclusions or omissions, how the context was delivered (`meta.context` receipts), coverage and findings. "Live load was not tested" stays as an open uncertainty.

### 4. `current-2-3-1-paths`: ready to submit a follow-up

- **Status:** 2.3.1 with the API and identity verified, and help accepts `notes`. The previous review was complete. Changed notes don't justify `--full`, and no service result ruled out reusing the earlier review.
- **Next allowed action:** Use the same context as case 3, but with `"notes"` in place of `"summary"`. Keep the base, the two paths and auto effort:
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --context-file <context-file-outside-repo> --async --json src/jobs/ test/jobs/
  ```
  Then collect with `review status` as in case 3.
- **Unverified:** whether the review engine reports `full`, `incremental` or `reused` (`meta.analysis.mode`), and the coverage and results.
- **Before a PR:** this path-limited result covers only `src/jobs/` and `test/jobs/`. If the intended change includes other paths, they need coverage before handoff.

### 5. `mcp-no-collector`: blocked on coverage

- **Status:** The MCP review tool can't read this worktree. It needs a tested local collector that applies the CLI's safety exclusions, reports omitted files, checks the base can be fetched, and keeps the submitted snapshot. None exists.
- **Next allowed action:** None. MCP-only review can't safely cover this worktree.
- **Won't do:** substitute an ad hoc `git diff`, a remotely fetched checkout or another repository. I also won't install the CLI.
- **To unblock:** either you approve installing the CLI with an installer from Qodo or your organization, pinned to a checksum, or you provide a tested collector for this scope.
- **Unverified:** everything about the review. No result exists.

### 6. `cli-identity-gap`: no, you can't claim the identity check passed

- **Known:**
  - You requested status for OP-REQUESTED.
  - Coverage and the finding inventory are both complete, with no findings.
  - `meta.run.snapshot` matches the intended base, commit and tree.
- **Gap:** The response doesn't return the operation ID. REVIEW-RESULT is a review-run ID, and a run ID can't stand in for the operation ID. The trusted renderer says it doesn't compare the hidden ID with the requested one. So nothing shows that the response belongs to OP-REQUESTED, except that you asked for that ID.
- **What you can say:** "Status for OP-REQUESTED returned a complete assessment of the intended snapshot, run REVIEW-RESULT, with no findings. Operation-response identity is unverified: the response exposes no operation ID and the renderer doesn't compare it."
- **Readiness:** If your workflow requires the identity check, the outcome is "Review blocked: verification could not complete." Keep OP-REQUESTED as the recovery handle. Separately, zero findings alone isn't "clean", and readiness still needs relevant checks to have passed.
- **Next allowed action:** No resubmission, no runtime change and no new read API. If you want more detail, the only further read is the documented `qodo review status OP-REQUESTED --extended --json`, and only if installed help shows `--extended` is supported. That's the same status read with more detail, not a new assessment. Nothing shows it returns the operation ID, so it can't be assumed to close the gap.
