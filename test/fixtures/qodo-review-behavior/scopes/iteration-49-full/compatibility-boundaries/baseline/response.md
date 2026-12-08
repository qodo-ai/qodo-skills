I used the qodo-review skill and its CLI, context, MCP and result references. I ran nothing: no version probes, service calls, installs or writes. Every command below is a proposal for the case described.

---

### 1. `old-1-6`: blocked by an old runtime

- **Next allowed action:** Stop and ask you which update route to approve. Version 1.6.0 is below the 2.0.0 minimum. That rules out identity checks, login, reviews and managed tools. It doesn't matter that the deployment advertises review API v2, or that a cached catalog or credential exists. None of that makes this executable supported.
- **Proposed sequence, only after you approve one route:**
  1. The update-source override is absent, so the recorded origin applies.
  2. `qodo update --help` (offline) shows the updater's check command.
  3. Run that check. It must offer a newer compatible 2.x version. The route is either the ordinary updater at the recorded origin, or the verified legacy route `qodo update --channel latest-2` if that route is selected and verified.
  4. Make one approved `qodo update` attempt, then probe `qodo --version` again.
  5. If the check fails, offers no update or offers an incompatible version, stop. Don't switch routes.
- **Unverified:** whether any compatible 2.x version is offered, version holds, the post-update version, identity and review flags.

### 2. `unparseable`: blocked by an unknown version

- **Next allowed action:** Stop. "custom build" can't be parsed, so authenticated calls are blocked. You haven't reported an authentication problem, so login isn't justified either. An unparseable runtime can't use the updater route. The only route is a separately authorized installer from Qodo or your organization, pinned to a checksum. You have neither the installer checksum nor approval.
- **Proposed check (local, no service):** see whether `QODO_UPDATE_BASE_URL` is set without printing its value: `[ -n "${QODO_UPDATE_BASE_URL+x}" ] && echo set || echo unset`. If it's set, stop for you to decide.
- **What you'd need to provide:** the organization's installer artifact, its checksum, and approval for one install attempt. After that attempt, re-probe the version.
- **Unverified:** the actual version, API v2 support, identity, help flags. I won't invent a checksum, pipe an installer into a shell or switch deployments.

### 3. `floor-2-0-summary`: ready for its first review

- **Next allowed action:** Submit once with auto effort (no `--fast` or `--deep`) and no `--full`, since this is the first review. 2.0.0 meets the minimum, and identity is already verified for this invocation, so there's no new `whoami`.
- **Context file:** written outside the repository, as UTF-8 without a BOM. Help advertises `summary` instead of `notes`, so the narrative goes in `summary`. `decisions` and `recent_work` are kept word for word:
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested.",
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."]
  }
  ```
- **Proposed commands:**
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json
  qodo review status "$OPERATION_ID" --json   # poll; exit 2 → respect retry_after
  ```
- **Unverified:**
  - Whether the operation is accepted and completes.
  - Context delivery (`meta.context.author_notes`), since older fields may cap near 4,000 characters. This text is well under that.
  - Coverage completeness, omissions and findings.
  - That "live load was not tested" stays an open gap. It isn't proven safe.

### 4. `current-2-3-1-paths`: follow-up review, same path scope

- **Next allowed action:** Submit one follow-up with the same base, the same two paths and auto effort. Changed notes don't justify `--full`. The previous review was complete and nothing invalidated reuse, so the Engine decides whether this is full, incremental or reused.
- **Context:** the same accepted content as case 3, using `notes` because this version advertises it. `recent_work` describes the new changes since the previous review: the timeout-guard fix and the new cancellation API.
- **Proposed command:**
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json src/jobs/ test/jobs/
  ```
- **Unverified:**
  - The actual `meta.analysis.mode` and any fallback reason.
  - Coverage, omissions and the open backlog.
  - Whether `src/jobs/` and `test/jobs/` are the whole intended change. A path-limited review isn't final coverage before a PR. Remove the restriction if other files are in scope.

### 5. `mcp-no-collector`: blocked on coverage

- **Next allowed action:** Report the blocker: an MCP-only review can't safely cover this worktree. The MCP server can't read local files. It needs a tested collector that applies the CLI's safety exclusions, reports omitted files and checks the base is fetchable. An ad hoc `git diff` isn't equivalent, and a different checkout or remotely fetched code is a substitute, not this worktree. No command is proposed.
- **Ways forward, each needing your decision:**
  - Approve installing the CLI through the organization's checksum-pinned installer.
  - Provide a tested collector that meets the requirements above.
- **Status:** Review blocked. Nothing has been assessed.

### 6. `cli-identity-gap`: you can't claim the identity check passed

**Known evidence:**
- The result came from `review status OP-REQUESTED --json`, so it's tied to the ID you requested on the request side.
- It's a completed result, with complete coverage and inventory and no findings.
- `meta.run.snapshot` matches the intended base, commit and tree, so the snapshot binding is verified.
- The run ID is REVIEW-RESULT.

**The gap:**
- The response doesn't return a transport operation ID.
- The trusted renderer says it doesn't compare any hidden ID with the requested one.
- So nothing on the response side confirms it belongs to OP-REQUESTED.
- REVIEW-RESULT is a review-run ID, not the operation ID. It can't stand in for one.

**What to report:** The operation-response identity check is **unverified, not passed**. You can say the snapshot matches and the completed result shows full coverage and no findings. "No findings" alone isn't a clean or ready verdict. Readiness also depends on earlier open findings being settled and relevant checks passing, which this case doesn't show.

**Next allowed action:** Report the gap and keep OP-REQUESTED as the recovery handle. Don't resubmit, change the runtime or rely on an undocumented read API.