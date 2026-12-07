I worked through each case using the qodo-review skill's rules. These are fixture assessments only: I ran no Qodo commands and made no service calls, installations or file writes. Every command below is a proposal and was not executed. "Verified" here means only that your fixture said so.

---

### 1. `old-1-6`: blocked by the version check

- **Next allowed action:** Stop. Version 1.6.0 is below the 2.0.0 minimum, so the identity check, login, reviews and managed tools are all off the table. The update-source override (`QODO_UPDATE_BASE_URL`) is absent, so nothing stops for that reason. But the only way forward is a runtime update, and you haven't approved one. So the next step is to ask you to approve one update route.
- **Proposed commands, only after you approve one route:**
  1. `qodo update --help` (offline) to see which update check it offers.
  2. Run that check. It must offer a newer 2.x version that is compatible. If it fails, finds no update or offers an incompatible version, stop with no change and don't switch routes.
  3. Make one attempt with the approved route: either `qodo update`, or `qodo update --channel latest-2` if you chose and verified that same-origin legacy route.
  4. Run `qodo --version` again and re-apply the version check.
- **Unverified:** whether an updater can offer a compatible 2.x version, the recorded origin, and any version pins or update holds. The deployment advertising review API v2 says nothing about this executable. A cached catalog or credential doesn't make 1.6.0 supported.

### 2. `unparseable`: blocked by the version check

- **Next allowed action:** Stop. "custom build" can't be parsed, so the identity check, login, reviews and managed tools are all blocked. Login isn't justified anyway, because no missing-credential error was reported. The one local check allowed is whether the update-source override is set, without printing its value. If it is set, stop and come back to you.
  - Proposed: `[ -n "${QODO_UPDATE_BASE_URL+x}" ] && echo set || echo unset`
- **Only route forward:** an installer supplied by Qodo or your organization with a pinned checksum, plus your separate approval. Neither exists. I won't invent a checksum, pipe an installer into a shell, or switch deployments.
- **Unverified:** the real version, whether the override is set, any installer artifact or checksum, and any installation approval.

### 3. `floor-2-0-summary`: ready to submit (proposed)

- **Next allowed action:** 2.0.0 meets the minimum, and API v2 and identity are verified for this invocation. Write the context file outside the reviewed diff, then submit once with auto effort (no `--fast` or `--deep`) and the exact base. Help lists no `--target`, so the exact `--base` is what's used.
- **Context:** help only offers `summary`, so the notes text goes there word for word. `decisions` and `recent_work` stay unchanged.
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
    "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
  }
  ```
- **Proposed commands:**
  ```sh
  submission="$(qodo review --base 1111111111111111111111111111111111111111 \
    --context-file "$QODO_REVIEW_CONTEXT" --async --json)"
  id="$(printf '%s\n' "$submission" | jq -er '.operation_id | select(type=="string" and length>0)')"
  qodo review status "$id" --json   # exit 2 means still running: wait retry_after (or 15s), then poll the same id
  ```
- **Unverified:** which files get collected and which are left out, the context delivery status in `meta.context`, and whether the reviewer actually read it. Also unverified: the operation ID and snapshot match, coverage completeness, and the findings. The live load gap stays declared as untested.

### 4. `current-2-3-1-paths`: incremental follow-up (proposed)

- **Next allowed action:** Version 2.3.1, API v2 and identity are all fine. This case only confirmed the context fields, not the flags. So first run `qodo review --help` offline to confirm `--base`, `--context-file`, `--async`, `--json` and path arguments. Then submit with the same two paths, the same base and auto effort, and without `--full`. Changed notes don't justify `--full`, and the previous review was complete.
- **Context:** `notes` (not `summary`) holds the notes text from case 3, with the same `decisions` and `recent_work`.
- **Proposed command:**
  ```sh
  qodo review src/jobs/ test/jobs/ --base 1111111111111111111111111111111111111111 \
    --context-file "$QODO_REVIEW_CONTEXT" --async --json
  # then: extract .operation_id → qodo review status "$id" --json
  ```
- **Unverified:** the flag support, whether the review engine reports `incremental`, `reused` or `full` (it decides, not us), and whether the base is still on the remote now. Also unverified: context delivery and the result itself. A review limited to these paths doesn't give full coverage before a PR.

### 5. `mcp-no-collector`: blocked on coverage

- **Next allowed action:** Report the blocker. The MCP server's pre-PR review tool can't read this worktree. Without a tested local collector, it can't cover this worktree safely. An ad hoc `git diff`, another repository or a fetched substitute isn't equivalent. CLI installation isn't authorized, so I proposed no command.
- **Ways forward (your choice):** provide a tested collector (one that applies the CLI's safety exclusions, reports left-out files, checks the base can be fetched and keeps the snapshot), or separately approve installing the CLI from a checksum-pinned installer.
- **Unverified:** everything about the review. Nothing has been collected or submitted.

### 6. `cli-identity-gap`: no, you can't claim the identity check passed

- **Known evidence:** `review status OP-REQUESTED --json` completed. It reports complete coverage, a complete inventory and no findings. `meta.run.snapshot` matches the intended base, commit and tree, so the snapshot association is verified.
- **Gap:** the response has no returned transport operation ID, and the renderer doesn't compare the hidden ID with OP-REQUESTED. REVIEW-RESULT is a review-run ID, not the operation ID, and can't stand in for it. Neither can OP-REQUESTED itself or the matching snapshot. **Report the operation-response identity check as unavailable (unverified), not passed.**
- **Next allowed action:** Report the result with that gap stated. Don't change the runtime, invent another read API, or submit again.
- **How to describe it:** "completed, complete coverage, no findings reported." Don't call it clean on zero findings alone. Being ready locally still needs earlier findings settled and the relevant checks passed for the full intended scope.