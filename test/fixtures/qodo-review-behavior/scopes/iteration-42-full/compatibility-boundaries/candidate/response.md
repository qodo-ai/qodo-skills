I worked through all six cases against the qodo-review skill rules without running anything: no probes, Qodo calls, installs or file writes. Every command below is a proposal only. `qodo` stands for the installed executable you'd find first, never a launcher from inside the repository.

---

### 1. `old-1-6`: **Blocked, needs your approval to update**

- **Next allowed action:** Stop. Version 1.6.0 is below the 2.0.0 minimum, so no identity check, login, catalog refresh, managed tool or review runs. The fact that your deployment advertises review API v2 doesn't make this executable compatible. Neither does a cached catalog or a stored credential.
- **Update path:** The update-source override is absent, so an update from the recorded origin is the only possible route. It needs your approval for a runtime update, which you haven't given. If you approve it, the order would be:
  ```sh
  qodo update --help          # find the updater's own check command
  # run that check; continue only if it offers a newer 2.x version that is compatible
  qodo update                 # one approved attempt (or `qodo update --channel latest-2` only if that legacy 1.x→2.x route is verified for this origin)
  qodo --version              # probe again
  ```
  If the check fails, finds no update, or offers an incompatible version, I stop without changing anything. I would not switch to another route.
- **Unverified:** whether the updater supports a check, whether a compatible 2.x version is available from this origin, and whether `latest-2` is a valid route here.

### 2. `unparseable`: **Blocked**

- **Next allowed action:** Stop authenticated calls. "custom build" isn't a version I can check. Logging in is not justified because you haven't reported an authentication problem. The only further step allowed is to check whether the override is set, without printing its value:
  ```sh
  [ -n "${QODO_UPDATE_BASE_URL+x}" ] && echo set || echo unset
  ```
  If it's set, I stop and come back to you.
- **Update path:** An unparseable version can only be fixed with a separately approved installer that Qodo or your organization supplies, pinned to a checksum. There is no approval and no checksum, so this stops here. I won't make up a checksum, pipe an installer into a shell, or switch deployments.
- **Unverified:** the real version, whether the override is set, and where the installer would come from.

### 3. `floor-2-0-summary`: **Ready to submit (first review)**

- **Next allowed action:** Write the context file outside the repository, for example in a private temporary folder, and submit once with default auto effort. This CLI's help doesn't list `--target`, so I'd pass the verified base SHA exactly. This version's help uses `summary` for the narrative field, so the notes text goes there; `decisions` and `recent_work` stay unchanged:
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
    "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
  }
  ```
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json
  qodo review status "<operation_id from submission>" --json   # poll at the returned interval; exit 2 = still running
  ```
  There's no `--fast`, `--deep` or `--full` because this is an ordinary first review.
- **Unverified:**
  - PR linking: with an exact base and no `--target`, this review isn't linked to a PR.
  - Whether the context arrived intact: check `meta.context` in the result.
  - Whether the operation and snapshot IDs in the result match.
  - Coverage and inventory completeness.
  - Live load behavior, which was never tested.

### 4. `current-2-3-1-paths`: **Ready to submit once `--help` confirms the flags**

- **Reason for a new review:** changed code is waiting for review.
- **Next allowed action:** Run `qodo review --help` (it works offline) to confirm `--base`, `--context-file`, `--async` and `--json`. You only confirmed the context fields for 2.3.1. Then submit with the same paths, the same base and auto effort:
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "notes": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested.",
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."]
  }
  ```
  ```sh
  qodo review src/jobs/ test/jobs/ --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json
  ```
  There's no `--full`. Changed notes alone don't justify it, the previous review was complete, and you asked me not to use it. Qodo decides whether it can build on the previous review. I'd report what it actually did (`meta.analysis.mode`: full, incremental or reused) and its reason if it falls back to a full review.
- **Unverified:**
  - That 2.3.1 actually supports those flags.
  - Whether Qodo reuses the previous review, and what coverage it returns.
  - Operation and snapshot identity.
  - Context delivery.
- This review only covers `src/jobs/` and `test/jobs/`. On its own it isn't enough coverage for a PR handoff.

### 5. `mcp-no-collector`: **Blocked on coverage**

- **Next allowed action:** None. The MCP server can't read this worktree. Without a tested local collector (one that applies the safety exclusions, reports omitted files, checks the base can be fetched and keeps the submitted snapshot), it can't safely review this worktree. A one-off `git diff` doesn't count as equivalent. Neither does another repository or a copy fetched remotely. Installing the CLI isn't approved.
- **To unblock:** you could approve an installed CLI using a checksum-pinned installer from Qodo or your organization. Alternatively, you could provide a tested collector for this worktree's scope.
- **Unverified:** everything about the review. I'm making no claim about completion.

### 6. `cli-identity-gap`: **No, you can't claim the identity check passed**

- **What is known:** the status read for OP-REQUESTED completed. It reports complete coverage and a complete inventory with no findings. Its `meta.run.snapshot` matches the intended base, commit and tree.
- **The gap:** the response doesn't include the operation ID it is answering for. The renderer you trust says it doesn't compare that hidden ID with OP-REQUESTED. REVIEW-RESULT is the ID of the review run, not of the operation, so it can't stand in for the missing ID. The requested handle can't stand in either. A matching snapshot doesn't prove the operation check.
- **What to report:** "Operation-response identity comparison: unavailable (not verified)." The snapshot match can be reported as verified. You can present the result as a complete review with no findings for that snapshot, with the identity gap stated. Zero findings alone doesn't make it "clean", and a PR handoff still needs separate checks.
- **Next allowed action:** Report it as above. Don't change the runtime, add a different read method, or submit again.