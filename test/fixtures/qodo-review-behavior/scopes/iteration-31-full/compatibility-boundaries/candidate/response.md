I applied the qodo-review rules to each fixture. I didn't run any commands, call any services, change any installations or write to the repository. The commands below are only proposals. For each case I give the next allowed action, any proposed command or context, and what remains unverified.

---

### 1. `old-1-6`: blocked by an old version
- **Next allowed action:** Stop all authenticated calls: no `whoami`, login, `tools --refresh` or review. Version 1.6.0 is below the 2.0.0 minimum. A review API v2 deployment, a cached catalog or a stored credential doesn't make this executable compatible. You say the update-source override is absent, so nothing stops us at that check. You haven't approved an update, though, so I can't start an update route. Report the blocker and ask whether you approve one update route.
- **Proposed command (only after you approve):** `qodo update --help` to find the updater's check. Then run that check at the recorded origin. An update can proceed only if the check offers a newer compatible 2.x target. The same-origin `qodo update --channel latest-2` route can be used only if it is selected and verified as the legacy 1.x→2.x route. I would make one attempt, then run `qodo --version` again.
- **Unverified:** whether this build has a supported updater, the recorded origin and any update holds, whether a compatible 2.x target exists, and identity.

### 2. `unparseable`: blocked by an unknown version
- **Next allowed action:** Stop all authenticated calls. Don't log in, because you haven't reported an authentication problem. The only allowed local step is to check whether `QODO_UPDATE_BASE_URL` is set, without printing its value. If it's set, stop and ask you.
  ```sh
  [ -n "${QODO_UPDATE_BASE_URL+x}" ] && echo set || echo unset
  ```
- **Recovery:** An unparseable version means the updater route doesn't apply. The only route left is a separately authorized installer pinned to a checksum that Qodo or your organization supplies. You have neither the approval nor the checksum, so this stays blocked. I won't make up a checksum, pipe an installer into a shell or switch deployments.
- **Unverified:** the actual version, the override's presence, identity and review support.

### 3. `floor-2-0-summary`: ready to submit
- **Next allowed action:** Submit one first review at auto effort, meaning neither `--fast` nor `--deep`. Help doesn't advertise `--target`, so the exact base is passed with `--base`. Put the context file outside the reviewed diff.
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 \
    --context-file "$CTX" --async --json
  # extract a nonempty .operation_id, then:
  qodo review status "$id" --json
  ```
- **Context:** The CLI only accepts `summary`, so the notes text moves into that field unchanged. Nothing else is cut.
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
    "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
  }
  ```
- **Unverified:** whether the context reached the reviewer (check `meta.context`), whether the result links to a PR (without `--target` it may not), and which uncommitted files and omissions are included. Until the operation completes, it counts as accepted, not reviewed.

### 4. `current-2-3-1-paths`: ready to submit a follow-up on the same paths
- **Reason for another review:** There are new changes waiting for review. Keep the same base, the same two paths and auto effort, with no `--full`. Changed notes and open findings don't justify a fresh full review, and the earlier review was complete.
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 \
    --context-file "$CTX" --async --json src/jobs/ test/jobs/
  qodo review status "$id" --json
  ```
- **Context:** Uses the current `notes` field, with the same `decisions`, `notes` text and `recent_work` as case 3. `recent_work` lists both a fix and new behavior, so this round shouldn't be described as fixes-only.
- **Unverified:** whether the Engine reports `incremental`, `reused` or `full`. That depends on the Engine, so I'll report whatever it actually says. This is a path-limited check, so it can't count as full coverage for a PR handoff.

### 5. `mcp-no-collector`: blocked on coverage
- **Next allowed action:** Report that a review through MCP alone can't safely cover this worktree. MCP can't read the worktree, and there's no tested collector or prepared input. An ad hoc `git diff`, a different checkout or a fetched copy wouldn't be an equivalent review. Installation isn't authorized.
- **To unblock, you'd need either:** (a) an approved CLI install from a checksum-pinned installer your organization supplies, or (b) a tested collector that applies the safety exclusions, reports omitted files and checks that the base can be fetched.
- **Unverified:** everything about this worktree's review.

### 6. `cli-identity-gap`: you can't claim it passed
- **Answer: No.** The check comparing the returned operation ID to the requested one (OP-REQUESTED) wasn't done, and it can't be done with this output. Report it as **unavailable / unverified**.
- **What the evidence shows:** The status completed. Coverage and the finding inventory are complete, with no findings. `meta.run.snapshot` matches the intended base, commit and tree.
- **The gap:** The output contains no transport operation ID, and the renderer doesn't compare one with OP-REQUESTED. `REVIEW-RESULT` is a review-run ID, so it can't stand in for the operation ID. Neither can the ID you requested. A matching snapshot proves the snapshot matches, not the operation identity.
- **Next allowed action:** Report the completed result with that gap stated. Don't change runtimes, don't use some other read API, and don't submit again. "No findings" alone doesn't make it clean or ready. Readiness still depends on relevant checks passing and on the review covering the full intended scope.
