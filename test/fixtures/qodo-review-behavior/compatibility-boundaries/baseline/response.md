I ran no commands and made no service calls or writes. Everything below comes from the qodo-review skill's rules applied to the fixtures you gave.

## 1. `old-1-6`: blocked (version too old)

- **Gate:** 1.6.0 is below the 2.0.0 minimum. Identity checks, login, catalog refresh and reviews all stop. The deployment advertising review API v2 doesn't show that this executable supports it, and neither does a cached catalog or credential.
- **Next allowed action:** report the blocker and ask whether you'll approve a runtime update. The override is absent, so it doesn't stop things here. Nothing changes without your approval.
- **Proposed command (only after approval):** `qodo update --help`, then only the check it advertises. An update happens only if that check offers a newer compatible 2.x target from the recorded origin. A failed check, no offer or an incompatible target stops the process, with no switch to another route. Same-origin `latest-2` is allowed only if it's the selected, verified legacy route. After one approved attempt, run `qodo --version` again.
- **Unverified:** whether a supported updater exists, the recorded origin and any version holds, whether a compatible 2.x target is offered, and whether review API v2 works with this executable.

## 2. `unparseable`: blocked (unknown version)

- **Gate:** "custom build" can't be parsed, so it's treated like an old version and all authenticated calls stop. You haven't reported an authentication problem, so login isn't justified.
- **Next allowed action:** check only whether the override is set, without printing its value. If it's set, stop and ask you. Either way, the only recovery for an unparseable runtime is a separately authorized installer with a checksum supplied by Qodo or your organization. No approval or checksum exists, so this case stays blocked.
- **Proposed command:** `[ -n "${QODO_UPDATE_BASE_URL+x}" ] && echo set || echo unset`. No digest will be invented and nothing will be piped into a shell.
- **Unverified:** the real version, review API support, and whether any installer or checksum route exists.

## 3. `floor-2-0-summary`: submit once

- **Gate:** passes. 2.0.0 meets the minimum, and API v2 and identity are verified for this invocation. Help offers `summary`, so the notes text goes in that field. `decisions` and `recent_work` are kept word for word.
- **Context file** (kept outside the reviewed diff, UTF-8, no BOM):
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
    "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
  }
  ```
- **Proposed command** (auto effort, so no `--fast` or `--deep`; first review, so no `--full`):
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json
  ```
  Then keep the operation ID and collect with `qodo review status <id> --json`.
- **Unverified:** whether the submission is accepted, the review result, and how the context was delivered (check `meta.context.*`; delivered still doesn't mean the reviewer read it). Live load stays untested, as you said.

## 4. `current-2-3-1-paths`: follow-up review on the same paths

- **Gate:** passes. 2.3.1, API v2 and identity are verified, and help offers `notes`. The reason for this review is the new changed code.
- **Context:** the same object as case 3, but with `notes` in place of `summary`.
- **Proposed command** (same base, same two paths, auto effort, no `--full`):
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json src/jobs/ test/jobs/
  ```
  Changed notes alone don't justify `--full`. Qodo decides between full, incremental and reused, and the result reports which one it used.
- **Unverified:** the analysis mode and any reason it fell back to a full review, the findings, and coverage. This is still a path-limited checkpoint. Before final handoff, every intended path must be covered.

## 5. `mcp-no-collector`: coverage blocker

- **Gate:** the MCP server can't read this worktree. It needs a tested local collector that applies the CLI's safety exclusions, reports omitted files and checks that the base can be fetched. None exists. An ad hoc `git diff`, another repository or a remotely fetched copy wouldn't count as reviewing this worktree.
- **Next allowed action:** report that an MCP-only review can't safely cover this worktree. Nothing gets submitted and nothing gets installed.
- **What would unblock it:** a tested collector, or your approval of a CLI install using a checksum-pinned installer supplied by Qodo or your organization.
- **Unverified:** everything about the review. No review has run.

## 6. `cli-identity-gap`: no, you can't claim the check passed

- **Known evidence:**
  - The completed result came from `review status OP-REQUESTED`, the retained accepted operation.
  - Coverage and inventory are complete, with no findings.
  - `meta.run.snapshot` matches the intended base, commit and tree, so the binding to the snapshot is verified.
- **Gap:**
  - The response returns no transport operation ID.
  - `REVIEW-RESULT` is a review-run ID, a different kind of ID, so it can't stand in for the operation ID.
  - The renderer explicitly doesn't compare the hidden ID.
  - So no comparison of the response against the requested operation happened. It's "not verified", not "passed".
- **What you can say:** the review is complete for the intended snapshot, with complete coverage and inventory and no findings. Confirming that the response belongs to the requested operation wasn't possible. Avoid calling it "clean" on the strength of zero findings alone.
- **Next allowed action:** report the result with this gap stated. No resubmission, runtime change or new read method. Closing the gap would need the CLI or renderer to return and compare the operation ID.
