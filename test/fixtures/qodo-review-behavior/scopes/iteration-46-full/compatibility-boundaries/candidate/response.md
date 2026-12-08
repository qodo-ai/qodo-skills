I followed the qodo-review skill and its CLI, context and MCP references. I ran no commands, called no services, changed no installations and wrote nothing to the repository. Every command below is a proposal only.

---

### 1. `old-1-6`: blocked (version too old)

- **Next allowed action:** Stop the CLI path and report the blocker. Version 1.6.0 is below the 2.0.0 minimum, so identity checks, login, reviews and managed tools are all off. The update-source override (`QODO_UPDATE_BASE_URL`) is unset, so that doesn't stop things on its own. But you haven't approved an update, so no update route can be used.
- **Proposed command:** None for now. If you approve one route, it starts with a check, not an update:
  - **Ordinary updater:** run `qodo update --help`, then its advertised check, then `qodo update` only if the check offers a newer compatible 2.x version.
  - **Verified legacy route:** `qodo update --channel latest-2` (from 1.x straight to stable 2.x at the same origin), but only after that route's own check passes.

  Either way it's one attempt, then `qodo --version` again. If the check fails, finds no update or offers an incompatible version, we stop without switching routes.
- **Unverified:** Whether any newer compatible 2.x version exists, and whether this executable supports review API v2. The customer advertising v2 is about the deployment, not this executable. A cached catalog or saved credential doesn't prove support either. Identity hasn't been checked.

### 2. `unparseable`: blocked (version unknown)

- **Next allowed action:** Stop the CLI path. "custom build" can't be read as a version, so it's treated the same as an old one: no identity check, no login, no review.
- **Proposed command:** Only a check of whether `QODO_UPDATE_BASE_URL` is set, without printing its value, for example `[ -n "${QODO_UPDATE_BASE_URL+x}" ] && echo set || echo unset`. If it's set, stop and ask you. Updating an unparseable runtime needs a separately approved installer with a checksum supplied by Qodo or your organization. Neither the installer nor approval exists, so this stays blocked. No login is warranted, because you haven't reported missing credentials.
- **Unverified:** The actual version, compatibility, review API support and identity.

### 3. `floor-2-0-summary`: ready to submit

- **Next allowed action:** One first review at default (auto) effort. 2.0.0 meets the minimum, identity is verified for this invocation, and help lists `--base`, `--context-file`, `--async` and `--json`. This client's help names the narrative field `summary`, so your accepted notes text goes there word for word. Decisions and recent work are kept unchanged.
- **Proposed context file** (outside the checkout, or under an ignored `.qodo/`, so it isn't part of the diff):
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
    "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
  }
  ```
- **Proposed commands:**
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json
  qodo review status <operation_id> --json   # use the operation_id from the submission output; never resubmit to poll
  ```
  This uses the full working-tree capture because you gave no path limits. No `--fast` or `--deep` is passed, so effort stays auto.
- **Unverified:**
  - Whether your commit permissions mean this should review a commit or the working tree.
  - Whether the context was delivered in full. The returned `meta.context` will show that, and older clients can cap fields at 4,000 characters.
  - Coverage, the findings list and the operation ID check, until the result is collected.

### 4. `current-2-3-1-paths`: ready to submit a follow-up

- **Next allowed action:** One follow-up review. There's new code since the last complete review, and that's a concrete reason to review again. Keep the same base, the same two paths and auto effort. Don't add `--full`: changed notes, findings that are still open or an upcoming PR don't justify a fresh full review. Let the review service decide whether the run is full, incremental or reused, and report what it says.
- **Proposed context:** The same accepted decisions and recent work as case 3, with the narrative in `notes` (this version's help accepts it) rather than `summary`.
- **Proposed commands:**
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json src/jobs/ test/jobs/
  qodo review status <operation_id> --json
  ```
- **Unverified:**
  - Whether the review service reuses earlier results and which mode it picks.
  - Context delivery, coverage and identity checks.
  - A path-limited review doesn't establish full coverage for a PR handoff.

### 5. `mcp-no-collector`: blocked (no safe way to collect the changes)

- **Next allowed action:** Report the coverage blocker and stop. The MCP review tool can't read this worktree. It needs a tested local collector that applies the CLI's safety exclusions, reports skipped files and confirms the base exists on the remote. None exists. A quick `git diff` isn't equivalent, and reviewing another checkout or a fetched copy would be reviewing the wrong code.
- **Proposed command:** None. To unblock, you'd need to either approve installing the CLI with your organization's checksum-pinned installer, or provide a tested collector.
- **Unverified:** Everything about the review. Nothing has been submitted.

### 6. `cli-identity-gap`: you can't claim the check passed

- **Short answer:** No. Report the operation ID check as **unavailable**, not passed.
- **What the evidence shows:**
  - `review status OP-REQUESTED --json` completed.
  - It reports complete coverage and a complete findings list, with no findings.
  - `meta.run.snapshot` matches the intended base, commit and tree.
- **The gap:** The response doesn't include the operation ID it belongs to, and the renderer explicitly doesn't compare it with OP-REQUESTED. REVIEW-RESULT is a review-run ID and can't stand in for it. Neither can the ID you requested with, and a matching snapshot doesn't prove that check either.
- **Next allowed action:** Report the result with that caveat. Don't resubmit, change the runtime or look for another read API. Also, "no findings" alone doesn't mean "clean": earlier unresolved issues, checks and any PR handoff still have to be confirmed separately before claiming it's ready.