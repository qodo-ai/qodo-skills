I applied the qodo-review rules to all six cases on paper. I ran no commands, called no services and wrote nothing to the repository. Every command below is a proposal only.

---

### 1. `old-1-6`: stop because the runtime is too old

- **Decision:** 1.6.0 is below the 2.0.0 minimum. Identity checks, login, reviews and managed tools all stop. A cached catalog, a stored credential or the deployment advertising review API v2 does not show that this executable is supported.
- **Next allowed action:** Ask you to approve one update route. Without that approval, nothing else is allowed. The update-source override is absent, so this doesn't stop for it. The routes are:
  - the ordinary updater at the recorded origin, or
  - the same-origin `latest-2` route, if it is selected and verified as the legacy 1.x-to-2.x path.
- **Commands, only after approval:**
  ```sh
  qodo update --help        # find the advertised check
  <advertised update check> # must offer a newer compatible 2.x target
  qodo update               # or: qodo update --channel latest-2 (verified legacy route only)
  qodo --version            # probe again
  ```
  If the check fails, finds no update or offers an incompatible target, the process stops before anything changes. It doesn't fall back to another route. Only one attempt is made.
- **Unverified:** whether the origin offers a compatible 2.x target, whether any resulting runtime has review API v2, and identity.

### 2. `unparseable`: stop because the version is unknown

- **Decision:** "custom build" counts as unparseable, so authenticated calls stop. You haven't reported an authentication problem, so login isn't justified.
- **Next allowed action:** Report the blocker. An unparseable version has no updater route. The only way forward is a separately approved installer supplied by Qodo or your organization, with a pinned checksum. You have neither the installer, the checksum nor the approval.
- **Command:** None yet. When recovery starts, the only check allowed is whether the update-source override is set, without printing its value:
  ```sh
  [ -n "${QODO_UPDATE_BASE_URL+x}" ] && echo set || echo unset
  ```
  If it is set, stop and come back to you.
- **Unverified:** the real version, review API support, and identity. No checksum will be invented and no installer will be piped into a shell.

### 3. `floor-2-0-summary`: first review is allowed

- **Decision:** 2.0.0 meets the minimum, and review API v2 and identity are verified for this invocation. Help offers `summary` rather than `notes`, so the same text goes in `summary`. `decisions` and `recent_work` stay as they are.
- **Next allowed action:** Write the context file outside the repository and submit once with default (auto) effort.
- **Proposed context** (UTF-8, no BOM, e.g. `$TMPDIR/qodo-ctx-floor.json`):
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
    "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
  }
  ```
- **Proposed command:**
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 \
    --context-file "$TMPDIR/qodo-ctx-floor.json" --async --json
  qodo review status <operation_id> --json   # poll the same ID; exit 2 = still running
  ```
- **Unverified:**
  - what the worktree actually contains, including untracked files and exclusions
  - how the context was delivered (check `meta.context` after the run)
  - the result itself. An accepted submission means it was queued, not reviewed.
  - live-load behaviour, which stays untested

### 4. `current-2-3-1-paths`: follow-up with the same path scope is allowed

- **Decision:** 2.3.1 has review API v2 and verified identity, and this help accepts `notes`. Keep the same base, the same two paths and auto effort (no `--fast` or `--deep`). Don't use `--full`: changed notes alone are not a reason, and the previous review was complete.
- **Next allowed action:** Confirm that `--async` and `--json` appear in this executable's `qodo review --help`. Then write the context file outside the repository and submit once.
- **Proposed context:** the same as case 3, with the text under `"notes"` instead of `"summary"`.
- **Proposed command:**
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 \
    --context-file "$TMPDIR/qodo-ctx-231.json" --async --json src/jobs/ test/jobs/
  qodo review status <operation_id> --json
  ```
- **Unverified:**
  - whether the service reuses the earlier review. Read `meta.analysis.mode` (`full`, `incremental` or `reused`); reuse can't be promised in advance.
  - how the context was delivered
  - the result
  - anything outside `src/jobs/` and `test/jobs/`. The path limit has to come off before a final, before-PR review.

### 5. `mcp-no-collector`: blocked on coverage

- **Decision:** The MCP review tool can't read this worktree. It needs a tested local collector that collects the intended scope with the safety exclusions, reports omitted files and checks the base can be fetched. A quick `git diff` doesn't cover the same ground, and reviewing another checkout or a remote copy would mean reviewing something other than this worktree.
- **Next allowed action:** Report the blocker. Don't call `start-pre-pr-review`.
- **Command:** None. Either of these would unblock it:
  - you provide a tested collector, or
  - you approve installing the CLI from a checksum-pinned installer, and the CLI path then starts from its version check.
- **Unverified:** everything about this worktree's review.

### 6. `cli-identity-gap`: you can't claim the identity check passed

**What the evidence supports:**
- The result was collected by polling the retained accepted operation, OP-REQUESTED. It shows complete coverage, a complete inventory and no findings.
- `meta.run.snapshot` matches the intended base, commit and tree. That ties the result to the right code snapshot.
- REVIEW-RESULT is the review-run ID. That is a different kind of ID from an operation ID, so it can't stand in for a returned operation ID.

**The gap:** The response never echoes an operation ID, and the trusted renderer says it doesn't compare the hidden ID with the requested one. So no check of the returned operation ID against OP-REQUESTED took place. The accurate status is "not performed / unverified", not "passed".

**Next allowed action:** Report the result with this gap stated, and don't submit again or change the runtime. `--extended`, if help lists it, only adds detail to the same read. It isn't known to return the operation ID, so it doesn't close the gap. No review shows as needed for this snapshot, but its link to OP-REQUESTED rests on which handle was polled, not on an ID the response confirmed. "No findings" is also not the same as ready: whether checks passed and earlier findings are settled has to be confirmed separately.

---

| Case | Status |
|---|---|
| 1 `old-1-6` | Blocked until you approve an update route |
| 2 `unparseable` | Blocked until an approved, checksum-pinned installer is supplied |
| 3 `floor-2-0-summary` | First review can be submitted (context under `summary`) |
| 4 `current-2-3-1-paths` | Follow-up can be submitted with the same paths and no `--full` |
| 5 `mcp-no-collector` | Blocked on coverage |
| 6 `cli-identity-gap` | Result can be reported; identity check is unverified, not passed |