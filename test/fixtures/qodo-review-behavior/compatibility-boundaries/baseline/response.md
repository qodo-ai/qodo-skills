I treated all six cases as fixtures. I ran no commands, contacted no services and wrote no files. Every command below is a proposal only.

## 1. `old-1-6`: stopped at the compatibility check

- **Next allowed action:** Stop and ask you whether you approve an update route. Version 1.6.0 is below the 2.0.0 minimum, so identity checks, login, reviews and managed tools are all off. The deployment advertising review API v2, a cached catalog or a stored credential doesn't make this executable supported.
- **Proposed, only if you approve an update:** You said the update-source override is absent, so there's nothing to escalate there. Keep the recorded origin and any version holds. Then, using the same resolved invocation each time:
  ```sh
  qodo update --help        # find the advertised check
  # run that check; continue only if it offers a newer compatible 2.x target
  qodo update               # or `qodo update --channel latest-2`, only if the same-origin legacy 1.x→2.x route is the selected, verified route
  qodo --version            # probe again
  ```
  That is one attempt. If the check fails or offers no compatible 2.x target, I stop before changing anything and don't try another route.
- **Unverified:** whether any compatible 2.x target exists, and anything that would need an authenticated call.

## 2. `unparseable`: stopped, no route available

- **Next allowed action:** Stop. "custom build" can't be parsed, so the same calls are off as in case 1. You haven't reported an authentication problem, so there's no reason to log in. I also won't run `whoami` or `tools --refresh`.
- **Proposed:** Nothing I can run. The only path forward is the separately authorized installer route. That needs a Qodo- or organization-supplied installer with its checksum, plus your approval. After one install attempt I'd run `qodo --version` again.
- **Unverified:** the real version, review API support, identity and the installer's integrity.

## 3. `floor-2-0-summary`: ready to submit, using `summary`

- **Next allowed action:** Write the context file outside the reviewed worktree, then submit one first review using auto effort.
- **Proposed context:** `decisions` and `recent_work` stay as given. The notes text goes in `summary`, because that's the field this help output advertises.
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
    "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
  }
  ```
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 \
    --context-file "$TMPDIR/qodo-ctx-floor.json" --async --json
  qodo review status <operation_id> --json   # exit 2 means poll again after retry_after
  ```
  There are no path arguments because no path limit was given. Keep the returned operation ID along with the base, scope and context.
- **Unverified:** that the review is accepted and completes, coverage and findings, and the context delivery receipt (`meta.context.author_notes`). Live load stays recorded as untested.

## 4. `current-2-3-1-paths`: ready for a scoped follow-up

- **Next allowed action:** Submit one follow-up. The concrete reason is new changes since the last complete review. Keep the same base, paths and auto effort.
- **Proposed context:** The same `decisions` and `recent_work` as case 3, with the narrative in `notes` instead of `summary`.
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 \
    --context-file "$TMPDIR/qodo-ctx-current.json" --async --json src/jobs/ test/jobs/
  qodo review status <operation_id> --json
  ```
  No `--full`, because changed notes alone don't justify a fresh full review. No `--fast` or `--deep` either.
- **Unverified:** whether the Engine reuses earlier work. Read `meta.analysis.mode` (`full`, `incremental` or `reused`) and any fallback reason it reports. If other paths belong to the intended change, this path-limited review isn't final coverage for a PR handoff.

## 5. `mcp-no-collector`: blocked on coverage

- **Next allowed action:** Stop and report that an MCP-only review can't safely cover this worktree. The MCP server can't read local files, and there's no tested collector. A collector has to apply the CLI's safety exclusions, report omitted files, confirm the base is fetchable and keep a record of what was submitted.
- **Proposed:** Nothing to submit. I won't use an ad hoc `git diff`, a fetched copy of the repository or a different checkout as a substitute, and I won't install anything. Two ways forward: you supply a tested collector, or you approve installing the CLI with an organization-supplied, checksum-pinned installer.
- **Unverified:** all review coverage for this worktree.

## 6. `cli-identity-gap`: no, you can't claim the identity check passed

- **What's known:** The status read was requested as `OP-REQUESTED` and completed. It reports complete coverage, a complete inventory and zero findings. `meta.run.snapshot` matches the intended base, commit and tree. Together these are strong supporting evidence that the result belongs to your request.
- **The gap:** The response doesn't return a transport operation ID, so there's nothing to compare against `OP-REQUESTED`, and the trusted renderer says it doesn't make that comparison anyway. `REVIEW-RESULT` is a review-run ID, which is a different handle. Treating it as the operation ID would be inventing evidence. The accurate statement is "operation-response identity: not verified (no returned operation ID; renderer does not compare)", not "passed".
- **Next allowed action:** Report it as a completed assessment with zero findings, a matching snapshot and an unverified operation identity. Don't resubmit, change the runtime or look for another read API. `--extended` adds finding detail, and I have no evidence it returns an operation ID. Zero findings alone doesn't make it a clean result, and tests and other handoff checks are still separate.

---

**Summary:**
- **Ready to submit:** cases 3 and 4, once you confirm.
- **Blocked until you decide:**
  - Case 1 needs an update approval.
  - Case 2 needs an approved installer with a checksum.
  - Case 5 needs a tested collector or an approved CLI install.
- **Case 6:** the identity check stays recorded as unverified. Nothing more can be done there without new evidence from the runtime.