I followed the qodo-review skill for all six cases. I ran no commands, called no services and wrote nothing. Every command below is only a proposal.

---

### 1. `old-1-6`: blocked at the version check

- **Next allowed action:** Stop and ask you which update route you approve. Version 1.6.0 is below the 2.0.0 minimum, so no identity check, login, review or managed-tool call can run. The update-source override is absent, so there's no reason to stop on that, but you haven't approved an update. The deployment advertising review API v2 says nothing about this executable. A cached catalog or credential doesn't prove support either.
- **Proposed commands (only after you approve one route):**
  - Ordinary update from the recorded origin: `qodo --help`'s advertised check via `qodo update --help`, then `qodo update` only if that check offers a newer compatible 2.x version.
  - The verified legacy route from 1.x to stable 2.x at the same origin: its supported check, then `qodo update --channel latest-2`.
  - Either way: one attempt, then `qodo --version` again. If the check fails, offers no update or offers an incompatible version, the process stops before anything changes, and it doesn't switch to the other route.
- **Unverified:** the recorded origin and any update holds; whether an update check would offer a compatible 2.x version; the version after any update; identity; review flags.

### 2. `unparseable`: blocked at the version check

- **Next allowed action:** A version of "custom build" can't be parsed, so it gets the same block as an old version. The only check allowed now is whether `QODO_UPDATE_BASE_URL` is set, without printing its value:
  ```sh
  [ -n "${QODO_UPDATE_BASE_URL+x}" ] && echo set || echo unset
  ```
  If it's set, stop for you. If it isn't, stop anyway: an unparseable runtime needs the separately authorized installer route. That route needs your approval plus an installer and checksum supplied by Qodo or your organization. Neither exists here, and I won't make up a checksum or pipe an installer into a shell.
- **Not allowed:** `qodo login`. You haven't reported a missing credential, and an unparseable version blocks login anyway.
- **Unverified:** the actual version, whether the override is set, the installer and its checksum, identity, and everything after that.

### 3. `floor-2-0-summary`: ready to submit

- **Next allowed action:** Write the context file outside the repository, then submit once in auto mode (neither `--fast` nor `--deep`). Help doesn't list `--target`, so the verified base is passed literally. Help names the narrative field `summary`, so the accepted notes text moves there unchanged. `decisions` and `recent_work` stay as you gave them.
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
    "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
  }
  ```
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX_DIR/ctx.json" --async --json
  ```
  Then collect with `qodo review status <operation_id> --json`, using the `.operation_id` from the submission receipt. Don't resubmit to check progress.
- **Unverified:** the commit and tree for the snapshot, and whether this is a commit review or a working-tree review; omitted files; how the context was delivered (`meta.context`), and whether the reviewer actually read it; coverage, findings and returned identities, since none exist yet. Whether the result can be linked to a PR is also unknown, because no `--target` was used.

### 4. `current-2-3-1-paths`: ready to submit a follow-up

- **Reason to review again:** changed code is waiting for review.
- **Next allowed action:** Submit once with the same paths, the same base and auto effort, and no `--full`. Changed notes don't justify `--full`, and the previous review was complete. The Engine decides whether the result is `full`, `incremental` or `reused`; I'll report what it actually did. This client accepts `notes`, so the narrative stays in `notes`.
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "notes": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested.",
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."]
  }
  ```
  ```sh
  qodo review src/jobs/ test/jobs/ --base 1111111111111111111111111111111111111111 --context-file "$CTX_DIR/ctx.json" --async --json
  ```
  Collect it the same way as case 3.
- **Unverified:** whether the Engine reuses earlier evidence or falls back to a full review; the snapshot's commit and tree; context delivery; findings. A review limited to these paths is also not enough coverage for a PR handoff.

### 5. `mcp-no-collector`: review blocked

- **Next allowed action:** Report that the MCP-only path can't safely cover this worktree. The MCP server can't read the worktree, and there's no tested local collector. A collector would need to apply the safety exclusions, report omitted files, check that the base is fetchable and keep the submitted snapshot. An ad hoc `git diff` doesn't do that. A remotely fetched or unrelated checkout isn't this worktree. Installing the CLI needs your approval and an installer with a pinned checksum.
- **Proposed command:** none. You can unblock it by supplying a tested collector, or by approving a CLI install from a Qodo- or organization-supplied installer with a pinned checksum.
- **Unverified:** everything, since nothing was collected or submitted.

### 6. `cli-identity-gap`: no, you can't claim that check passed

- **What's established:** `OP-REQUESTED` finished. Coverage and the finding inventory are both reported complete, with no findings. The returned `meta.run.snapshot` matches the intended base, commit and tree.
- **The gap:** The response has no transport operation ID, and the renderer says it doesn't compare one against the requested handle. So the check that the response belongs to `OP-REQUESTED` is **unavailable, not passed**. `REVIEW-RESULT` is a review-run ID, not a stand-in for that operation ID. The requested handle can't fill the gap either. A matching snapshot confirms the snapshot, not the operation link.
- **Next allowed action:** Report the result exactly that way: complete, no findings, snapshot verified, operation identity unverified. Call it "no findings", not "clean", and check that no earlier blockers are still open. A missing ID isn't a status transport failure, so it doesn't allow a collection retry. It also doesn't justify resubmitting, changing the runtime or using another read API.
- **Unverified:** whether the result belongs to the `OP-REQUESTED` operation; whether earlier findings are settled; whether the work is ready for a PR handoff.