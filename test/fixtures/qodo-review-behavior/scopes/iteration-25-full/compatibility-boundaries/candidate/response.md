I applied the qodo-review rules to each fixture without running anything. That means no version probe, identity check, help check, review, install or update, and no files written. Every command below is proposed only. `qodo` stands for the installed command after it has been located.

---

### 1. `old-1-6`: Blocked on runtime version

- **Next allowed action:** Stop. 1.6.0 is below the 2.0.0 minimum, so identity checks, login, reviews and managed tools are all off. The deployment saying it supports review API v2 doesn't make this executable compatible, and neither does a cached catalog or a stored credential.
- **What I need from you:** to choose and approve one update route. The update-source override (`QODO_UPDATE_BASE_URL`) is absent, so nothing stops us there. If you approve, the sequence would be:
  ```sh
  qodo update --help        # find the advertised check
  <advertised check>        # must offer a newer compatible 2.x target, or stop
  qodo update               # one attempt, only after approval and a passing check
  qodo --version            # check the version again
  ```
  `qodo update --channel latest-2` is only allowed if a legacy same-origin 1.x-to-2.x route has been selected and verified. A failed check, no available update, or a target that isn't compatible all stop the process. We wouldn't switch to another route or deployment.
- **Unverified:** whether an update is offered, the recorded origin and any update holds, and whether a 2.x target works with this deployment.

### 2. `unparseable`: Blocked on runtime version

- **Next allowed action:** Stop. A version I can't read stops authenticated calls the same way an old one does. You haven't reported an authentication problem, so a login isn't justified. The one step still allowed is checking whether the override is set, without printing its value:
  ```sh
  [ -n "${QODO_UPDATE_BASE_URL+x}" ] && echo set || echo unset
  ```
  If it's set, I stop and hand back to you. If it isn't, the only fix is an installer that you approve separately, supplied by Qodo or your organisation and pinned to a checksum. You'd then make one attempt and run `qodo --version` again. No such installer, checksum or approval exists, so this stays blocked. I won't make up a checksum or pipe an installer into a shell.
- **Unverified:** the actual version, whether the executable supports review API v2, and whether the override is set.

### 3. `floor-2-0-summary`: Ready to submit (2.0.0 meets the minimum)

- **Next allowed action:** Write the context file outside the repository, then submit one async review with default effort. Help doesn't list `--target`, so this uses the fallback for older versions: pass the verified base SHA exactly. Help also lists `summary` rather than `notes`, so the same text goes under `summary`, and nothing is dropped:
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
    "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
  }
  ```
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 \
    --context-file "$CTX_OUTSIDE_REPO" --async --json
  ```
  After that, keep the returned operation ID and collect the result with `qodo review status <id> --json`. Don't submit again.
- **Unverified:**
  - Whether the review gets linked to a PR. The exact-base fallback can prevent that.
  - Whether the context was delivered (check `meta.context`).
  - Whether the working tree contains edits unrelated to this slice.
  - Coverage and findings, since nothing has been submitted.

### 4. `current-2-3-1-paths`: Ready to submit as an incremental follow-up

- **Next allowed action:** Submit again with the same base, the same two paths and default effort. The context uses the `notes` field and carries the same decisions, notes and recent work as case 3. No `--full`: changed notes don't justify it, the previous review was complete, and nothing invalidated reuse. Your inputs say help accepts the three context fields but don't confirm the flags, so first check `qodo review --help` offline for `--base`, `--context-file`, `--async` and `--json`:
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 \
    --context-file "$CTX_OUTSIDE_REPO" --async --json src/jobs/ test/jobs/
  ```
- **Unverified:**
  - Whether the review engine runs it as `incremental`, `reused` or `full`. That's its decision, and I'd report what it says.
  - The result itself.
  - This only covers those two paths. If the full intended change reaches beyond them, the review doesn't cover the rest before a PR.

### 5. `mcp-no-collector`: Blocked on coverage

- **Next allowed action:** Report that a review through MCP alone can't safely cover this worktree. The MCP review tool can't read your files. It only accepts a prepared diff, and there's no tested local collector to produce one with the safety exclusions and a report of skipped files. An ad hoc `git diff` doesn't count, and neither does another checkout or a remotely fetched copy. Installing the CLI isn't allowed without your approval.
- **Options for you:** provide a tested collector for this worktree's scope, or approve installing the CLI using an installer supplied by Qodo or your organisation and pinned to a checksum.
- **Unverified:** everything about the review. Nothing was collected or submitted.

### 6. `cli-identity-gap`: Assessment complete, identity check not done

**No, you can't claim the operation identity check passed.** That comparison wasn't possible.

- **Known evidence:**
  - The `review status OP-REQUESTED --json` output completed.
  - Coverage and the finding inventory are reported complete, with no findings.
  - `meta.run.snapshot` matches the intended base, commit and tree.
- **The gap:** the result doesn't return a transport operation ID, and the renderer says it doesn't compare that hidden ID with the one requested. REVIEW-RESULT is a review-run ID, not the operation ID, so it can't stand in for it. The requested handle OP-REQUESTED can't either, and a matching snapshot doesn't prove the result belongs to that operation.
- **How to report it:** "The review completed for the matching snapshot, with complete coverage and no findings. The operation identity check was unavailable, so it's unverified." Don't call it clean or fully verified.
- **Next allowed action:** Report the gap as stated. Don't change the runtime, call some other read API, or submit again to close the gap. Zero findings also doesn't settle blockers from earlier reviews, and PR, CI and hosted review are separate checks.