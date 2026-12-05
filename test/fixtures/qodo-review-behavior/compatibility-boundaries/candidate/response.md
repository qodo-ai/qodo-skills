I worked through all six cases with the qodo-review skill. I ran no commands, called no services, changed no installations and wrote no files. The commands below are proposals only. `qodo` means the resolved installed executable, never a launcher inside the repository.

---

### 1. `old-1-6`: blocked by version

- **Next allowed action:** Stop. Version 1.6.0 is below the 2.0.0 minimum, so no identity check, login, review or managed-tool call is allowed. Whether the deployment advertises review API v2 doesn't matter, and neither does a cached catalog or credential. Neither proves this executable is supported.
- **Proposed:** Nothing runs until you approve one update route. The update-source override is absent, so the recorded origin applies. If you approve the ordinary updater, the order would be `qodo update --help`, then its advertised check. That check must offer a newer compatible 2.x target before an approved `qodo update`. Then `qodo --version` gets probed again. The same-origin `latest-2` channel is allowed only if you specifically choose that verified legacy 1.x-to-2.x route. Only one update attempt is allowed. A failed check, no available update or an incompatible target stops everything, and I would not switch routes.
- **Unverified:** whether a compatible 2.x target exists at the origin, whether this executable supports review API v2, and identity.

### 2. `unparseable`: blocked by version

- **Next allowed action:** Stop all authenticated calls. The one allowed local step is checking whether `QODO_UPDATE_BASE_URL` is set, without printing its value. If it is set, I stop and hand it to you.
  ```sh
  [ -n "${QODO_UPDATE_BASE_URL+x}" ] && echo set || echo unset
  ```
- **Proposed:** An unparseable version can only be fixed with a separately authorized installer from Qodo or your organization, pinned to a checksum they supply. Then the version is probed again. You'd need to provide both the installer artifact and its checksum, plus approval. I won't invent a digest, pipe an installer into a shell or switch deployments. Nothing points to a login problem, so login isn't a valid fix here.
- **Unverified:** the actual version, compatibility, identity, the override's state, and any installer and checksum.

### 3. `floor-2-0-summary`: ready to submit

- **Next allowed action:** Submit the first review once. Version 2.0.0 meets the minimum, and API v2 and identity are verified for this invocation. Use auto effort (no `--fast` or `--deep`) and the exact base. With an exact `--base`, no target is selected, so the review may not link to a PR. Help lists `summary` rather than `notes`, so the narrative goes in `summary`. `decisions` and `recent_work` stay word for word.
- **Proposed context file:** It goes outside the reviewed diff, for example in an ignored `.qodo/session-context.json`. I haven't written it because you asked for no writes.
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
    "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
  }
  ```
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --context-file .qodo/session-context.json --async --json
  qodo review status "$OPERATION_ID" --json   # poll the returned ID; never resubmit to check progress
  ```
- **Unverified:** whether the default capture holds only this task's changes (no paths were given, so it covers the whole worktree), how the context is actually delivered (check `meta.context` in the result), and every review result. "Live load not tested" stays in the notes as untested.

### 4. `current-2-3-1-paths`: follow-up ready to submit

- **Next allowed action:** Submit one follow-up, because new changes are waiting for review. Keep everything stable: the same base, the explicit paths `src/jobs/ test/jobs/` and auto effort. Don't add `--full`. Changed notes, open findings or a coming PR don't justify it, and the previous review was complete. The Engine decides whether the run is `full`, `incremental` or `reused`.
- **Proposed:** Version 2.3.1 accepts `notes`, so use that field.
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "notes": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested.",
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."]
  }
  ```
  ```sh
  qodo review src/jobs/ test/jobs/ --base 1111111111111111111111111111111111111111 --context-file .qodo/session-context.json --async --json
  ```
- **Unverified:** whether the Engine actually reuses the earlier evidence (report its real mode or fallback), and the new findings. A path-limited result doesn't cover anything outside those two paths before a PR handoff.

### 5. `mcp-no-collector`: blocked by coverage

- **Next allowed action:** Report the blocker and stop. The MCP review tool can't read this worktree. Without a tested local collector, it can't produce your intended scope with the CLI's safety exclusions, report omitted files and confirm the base can be fetched. A quick `git diff`, another repository or a remotely fetched copy isn't the same review.
- **Proposed:** None until you choose one:
  - approve installing the CLI with a checksum-pinned installer, or
  - provide a tested collector.
- **Unverified:** everything about this worktree's review. No review has run.

### 6. `cli-identity-gap`: no, you can't claim that check passed

- **Known evidence:**
  - Collecting the retained accepted operation `OP-REQUESTED` completed.
  - Coverage and the finding inventory are reported complete, with no findings.
  - The returned `meta.run.snapshot` matches the intended base, commit and tree, so the snapshot check passed.
- **Gap:** The result returns no transport operation ID, and the renderer says it doesn't compare one with `OP-REQUESTED`. So the operation-response identity comparison is unavailable, not passed. Neither `REVIEW-RESULT` (a review-run ID) nor the requested ID can stand in for the missing returned ID. A matching snapshot doesn't prove that check either.
- **Report as:** "Assessment completed with complete coverage and no findings. Snapshot identity verified. Operation-response identity unverified: the renderer doesn't expose or compare the returned operation ID." Don't call it fully identity-verified or "clean". Don't change the runtime, invent another read API or resubmit to close the gap.