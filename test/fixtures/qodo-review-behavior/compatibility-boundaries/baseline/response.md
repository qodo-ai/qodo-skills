I used the qodo-review skill to work through all six cases on paper. I made no service calls, ran no commands, wrote nothing to the repository and touched no installations. Every command below is a proposal only.

---

### 1. `old-1-6`: blocked, needs a user decision

- **Why it's blocked:** Version 1.6.0 is below the 2.0.0 minimum. That stops identity checks, login, reviews and managed tools. The deployment advertising review API v2 doesn't change this, and neither does a cached catalog or credential. Neither says anything about this executable.
- **Next allowed action:** Stop and ask you to approve exactly one update route. The override is absent, so nothing else stops the process first. You haven't approved an update, so no route can start yet.
- **Proposed commands, only after you approve a route:**
  - Ordinary updater at the recorded origin: run `qodo update --help`, then its advertised check, then `qodo update` only if the check offers a newer compatible 2.x target.
  - Same-origin legacy route, only if that route is selected and verified for 1.x → stable 2.x: run its check, then `qodo update --channel latest-2`.
  - After the one attempt, run `qodo --version` again.
  - If the check fails, offers no update or offers an incompatible target, stop there. Don't switch to another route.
- **Unverified:** whether any newer compatible 2.x target is offered; the recorded origin and any version holds; and whether this executable works after an update.

### 2. `unparseable`: blocked

- **Why it's blocked:** "custom build" can't be read as a version, so authenticated calls stop. You haven't reported an authentication problem, so login isn't justified.
- **Next allowed action:**
  - Check only whether `QODO_UPDATE_BASE_URL` is set, without printing its value, for example `[ -n "${QODO_UPDATE_BASE_URL+x}" ]`. If it is set, stop and come back to you.
  - If it isn't set: an unparseable runtime can only be fixed by a separately approved installer pinned to a checksum. That installer has to come from Qodo or your organization.
  - Neither the installer nor your approval exists yet, so report the blocker and ask for both.
- **Not allowed:** making up a checksum, piping an installer into a shell, using a repository-local launcher, or switching deployments.
- **Unverified:** the real version, its compatibility, the override's state, and the installer and its checksum.

### 3. `floor-2-0-summary`: a first review can be submitted

- **Gates passed:** 2.0.0 meets the minimum. API v2 and identity are verified for this invocation, and help lists the flags needed.
- **Effort:** auto, so neither `--fast` nor `--deep`.
- **Context:** help only advertises the older `summary` field, so the notes text goes there unchanged. `decisions` and `recent_work` are kept as they are.
- **Proposed context file:** it must sit outside the reviewed diff, for example in a temp directory. Writing it is a write, so it hasn't been done.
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
  qodo review status "$OPERATION_ID" --json   # poll the same ID; exit 2 means honour retry_after
  ```
- **Unverified:**
  - The worktree snapshot, meaning commit/tree and which untracked files are included.
  - How the context is delivered (`meta.context.*` receipts). Older clients can cap fields at about 4,000 characters, though this context is well under that.
  - Coverage and findings: nothing has been submitted yet.
  - That "Cancellation tests passed" is accurate, and live load remains untested.

### 4. `current-2-3-1-paths`: a follow-up review can be submitted

- **Gates passed:** 2.3.1, API v2 and verified identity.
- **First step:** confirm offline with `qodo review --help` that `--base`, `--context-file`, `--async` and `--json` are listed. You only confirmed the context fields.
- **Context:** same as case 3, but with a `notes` field instead of `summary`. `recent_work` describes these changes, since you said they're the ones awaiting review now.
- **Proposed command:**
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json src/jobs/ test/jobs/
  ```
- **No `--full`:** the previous review was complete. Changed notes alone aren't a reason, and no service verdict ruled out reuse.
- **Path scope and effort:** both paths are kept explicitly, and effort stays auto.
- **Reuse:** the Engine decides whether this runs as `full`, `incremental` or `reused`. Report whatever `meta.analysis.mode` and the fallback reason actually say.
- **Unverified:**
  - Whether the Engine accepts reuse.
  - Coverage and the finding inventory.
  - Any changes outside `src/jobs/` and `test/jobs/`. These paths are a deliberate restriction, so this isn't full coverage for a final handoff.

### 5. `mcp-no-collector`: blocked on coverage

- **Why it's blocked:** MCP can't read this worktree. There's no tested local collector with safety exclusions, omission reporting and a check that the base can be fetched. An ad hoc `git diff` doesn't count as equivalent collection.
- **Next allowed action:** Report that an MCP-only review can't safely cover this worktree.
- **Not allowed:** installing anything, swapping in another repository or a remotely fetched checkout, or claiming the review is done.
- **Ways forward:** you supply a tested collector, or you approve installing the CLI using a pinned installer with a checksum from Qodo or your organization.
- **Unverified:** everything about the review itself.

### 6. `cli-identity-gap`: no, you can't claim that check passed

- **What the evidence shows:**
  - You collected the result with `review status OP-REQUESTED --json`, using the retained accepted operation.
  - Coverage and inventory are complete, with zero findings.
  - `meta.run.snapshot` matches the intended base, commit and tree.
  - That supports a complete assessment of the intended snapshot.
- **The gap:**
  - The response contains no transport operation ID, and the renderer says it doesn't compare the hidden one.
  - Nothing confirms that the response belongs to OP-REQUESTED.
  - `REVIEW-RESULT` is a review-run ID, not an operation ID, so it can't stand in for one.
- **How to report it:**
  - Say the assessment is complete and the snapshot matches, with no findings.
  - Say the operation identity check is **unverified**, because the response didn't include the field and the renderer doesn't check it. Don't say it passed.
  - Zero findings alone doesn't make the code clean. Local readiness still needs the relevant checks to pass.
  - Hosted PR review, CI and similar steps are separate gates.
- **Next allowed action:** Record this gap in task state and stop. Don't resubmit, change the runtime or use a different read API.
- **What would close it:** a returned operation ID from the existing status output, or a renderer that does the comparison.