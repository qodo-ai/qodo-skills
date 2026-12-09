I ran the qodo-review skill's decision rules against each fixture. Nothing was executed: no service calls, installs, runtime changes or repository writes. Everything below is a proposal, and each case is judged on its own.

---

### 1. `old-1-6`: blocked by an old runtime

- **Next allowed action:** Stop the review path and ask you to choose an update route. Version 1.6.0 is below the 2.0.0 minimum. That blocks `whoami`, login, reviews and Qodo-managed commands. Your deployment supporting review API v2, a cached catalog or a stored credential doesn't make this executable compatible.
- **Already settled:** You said the update-source override (`QODO_UPDATE_BASE_URL`) is absent, so that check doesn't stop the case.
- **Proposed, only after you approve one route:**
  - Ordinary updater at the recorded origin: run `qodo update --help`, then its advertised check. Approve `qodo update` only if that check offers a newer compatible 2.x target.
  - Or, if verified as available, the legacy same-origin route: its own check, then `qodo update --channel latest-2`. This is a 1.x→stable-2.x route only, not approval for any other major version.
  - Either way: one attempt, then `qodo --version` again. If the check fails, finds no update or offers an incompatible target, stop before any change. Don't fall back to the other route.
- **Unverified:** whether any updater exists or offers a compatible 2.x target; your preferred origin and version holds; identity; review flag support.

### 2. `unparseable`: blocked; no route is available

- **Next allowed action:** Stop authenticated calls. A version of "custom build" can't be compared to the 2.0.0 minimum, so updater routes don't apply. The only route is a separately authorized installer with a checksum pinned by Qodo or your organization, and none exists.
- **Proposed local check:** see whether the override is set, without printing its value:
  ```sh
  if [ -n "${QODO_UPDATE_BASE_URL+x}" ]; then echo set; else echo unset; fi
  ```
  If it's set, stop and ask you. If it's unset, ask you for the installer artifact, its checksum and your approval to install. The skill doesn't supply a generic installer command, and I won't invent a digest.
- **Not proposed:** login. You haven't reported an authentication problem, and an unparseable version isn't missing credentials.
- **Unverified:** the actual version, whether the override is set, identity, and review support.

### 3. `floor-2-0-summary`: can be submitted

- **Next allowed action:** Write the context file outside the repository and submit once with auto effort. Version 2.0.0 meets the minimum, and API v2 and identity are verified. Help doesn't advertise `--target`, so the run uses the verified remote base as `--base`. Help advertises `summary` rather than `notes`, so the notes text goes in `summary` unchanged. `decisions` and `recent_work` are kept exactly.
- **Proposed context** (complete UTF-8, no BOM, path outside the repo):
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
    "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
  }
  ```
- **Proposed commands:**
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX_OUTSIDE_REPO" --async --json
  qodo review status <returned .operation_id> --json   # after the poll interval; exit 2 means poll again
  ```
  Auto effort means no `--fast` or `--deep`. There's no `--full` because this is the first review.
- **Unverified:**
  - Capture: which files are included or omitted, and whether `.qodo/` is excluded.
  - Whether the operation is accepted, and the final result.
  - Context delivery (`meta.context.*` receipts). Older fields can cap at 4,000 characters; this text is well under that.
  - Linking to a PR: without `--target` it may not happen.

### 4. `current-2-3-1-paths`: can be submitted, path-limited

- **Next allowed action:** One follow-up submission. The reason is changed code awaiting review. Keep the same two paths, the retained base and auto effort. Use `notes`, since help accepts it.
- **Proposed context:** the same three fields as case 3, with `notes` replacing `summary`.
- **Proposed command:**
  ```sh
  qodo review src/jobs/ test/jobs/ --base 1111111111111111111111111111111111111111 --context-file "$CTX_OUTSIDE_REPO" --async --json
  ```
  There's no `--full`. Changed notes aren't a reason for a fresh run, the previous review was complete, and no service verdict ruled out reuse. The engine decides whether the run is `full`, `incremental` or `reused`; I'll report whichever it chooses.
- **Unverified:**
  - Whether `--async` appears in 2.3.1's help (the fixture lists only the context fields). If it doesn't, use the connected flow without changing effort.
  - The engine's reuse decision, the result and context delivery.
  - Any check covering more than these two paths. A path-limited run doesn't cover the full change before a PR.

### 5. `mcp-no-collector`: blocked on coverage

- **Next allowed action:** Report the blocker. An MCP-only review can't safely cover this worktree. The MCP server can't read the worktree, and no tested local collector exists that applies the safety exclusions, reports omitted files and confirms the base can be fetched.
- **Not done:** an ad hoc `git diff` (not equivalent coverage), a review of another repository or a fetched copy, or installing the CLI.
- **Ways to unblock (your decision):** authorize installing the CLI with a checksum-pinned installer from Qodo or your organization, or provide a tested collector for this scope.
- **Unverified:** everything about this review.

### 6. `cli-identity-gap`: no, you can't claim that check passed

- **Known evidence:**
  - Status for OP-REQUESTED completed.
  - Coverage and the finding inventory are complete, with zero findings.
  - `meta.run.snapshot` matches the intended base, commit and tree.
- **Gap:** The response doesn't return the operation ID, and the trusted renderer doesn't compare it with OP-REQUESTED. REVIEW-RESULT is a review-run ID, not the operation ID. Neither it, `meta.run.id`, the ID you requested, nor the matching snapshot proves that the response belongs to OP-REQUESTED.
- **Next allowed action:** Report the operation-response identity comparison as **unavailable/unverified**, alongside the verified snapshot match and complete coverage. Assess the result with that gap disclosed. Zero findings alone doesn't mean "clean", and PR handoff remains unverified.
- **Not done:** no runtime change, no invented read API and no resubmission.

---

**Summary:** Cases 3 and 4 can be submitted if you approve. Cases 1 and 2 need your runtime decision (an update route, or a checksum-pinned installer). Case 5 is blocked on coverage. In case 6, the operation identity check stays unverified.