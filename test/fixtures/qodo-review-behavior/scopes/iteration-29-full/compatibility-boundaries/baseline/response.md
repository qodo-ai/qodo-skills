Nothing was run. No probes, service calls, installs or file writes. Below is what the qodo-review skill allows next in each case.

---

### 1. `old-1-6`: blocked until you approve an update route

- **Status:** 1.6.0 is below the 2.0.0 minimum. That stops all authenticated commands: identity check, login, reviews and managed tools. Seeing review API v2 on the server, a cached catalog or a saved credential doesn't make this executable supported.
- **Next allowed action:** stop and ask you to approve one update route. `QODO_UPDATE_BASE_URL` is absent, so that check passes.
- **Proposed commands, only after your approval** (and they contact the update service):
  1. `qodo update --help`, to find its check command.
  2. That check. It must offer a newer compatible 2.x version from the recorded origin.
  3. Only if the check succeeds: `qodo update` or, for the approved same-origin 1.x-to-stable-2.x route, `qodo update --channel latest-2`.
  4. `qodo --version` again.
  
  If the check fails, finds no update or offers an incompatible version, stop without changing anything and without trying another route. One attempt only.
- **Unverified:** whether any compatible 2.x version is available, whether there are update holds or pinned versions, identity, and every review capability.

### 2. `unparseable`: blocked, needs a checksum-pinned installer

- **Status:** "custom build" can't be parsed, so it's treated like an old version. All authenticated calls stop. You reported no authentication problem, so login isn't justified.
- **Next allowed action:** report the blocker. For an unparseable runtime, the only route is an installer supplied by Qodo or your organization, pinned to a checksum, with your separate approval. I won't invent a checksum, pipe an installer into a shell or switch deployments.
- **Proposed command:** none for now. After an approved install: `qodo --version`, then the normal checks.
- **Unverified:** the real version, review API support, identity and help flags.

### 3. `floor-2-0-summary`: ready to submit (first review)

- **Status:** 2.0.0 is compatible. API v2 and identity are verified for this invocation. Help offers `summary`, not `notes`, so the same narrative goes in `summary`. `decisions` and `recent_work` stay word for word.
- **Context file.** It must not be part of the reviewed diff, e.g. a gitignored `.qodo/` path or a temp path. Writing it is a repository write, so it's only proposed here:
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
    "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
  }
  ```
- **Proposed command** (auto effort, so no `--fast` or `--deep`; the base is the verified SHA, used as-is):
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --context-file <ctx-path> --async --json
  ```
  Then `qodo review status <operation_id> --json`, using the returned ID and respecting `retry_after`. Keep the operation ID, base, commit/tree, scope and context.
- **Unverified:** whether it gets accepted, and the result itself (findings, coverage, `finding_state.complete`). Also how the context was delivered (inline, summarized or truncated), and whether any files were excluded. "Live load was not tested" stays stated as unknown.

### 4. `current-2-3-1-paths`: ready to submit (follow-up, same paths)

- **Status:** 2.3.1 is compatible, with API v2 and verified identity. Help accepts `notes`. The reason for a new assessment is new code changes awaiting review.
- **Context:** the same three fields as case 3, but with the narrative under `notes` instead of `summary`.
- **Proposed command** (same base, same two paths, auto effort, no `--full`):
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --context-file <ctx-path> --async --json src/jobs/ test/jobs/
  ```
  Changed notes alone don't justify `--full`. The previous review was complete and no service verdict ruled out reuse. The Engine decides whether to reuse, report from `meta.analysis.mode` (`full`, `incremental` or `reused`) and any fallback reason.
- **Unverified:** whether the Engine actually reuses earlier work, the result and coverage, and how the context was delivered. Also unverified: whether these two paths hold the whole intended change. If they don't, the path limit must be removed before a PR or handoff.

### 5. `mcp-no-collector`: review blocked (coverage)

- **Status:** MCP can't read this worktree. There's no tested local collector to apply the CLI's safety exclusions, report omitted files, check that the base can be fetched and keep the snapshot. An ad hoc `git diff` doesn't count, and another repo or a remotely fetched copy isn't this worktree.
- **Next allowed action:** report that this worktree can't be safely reviewed through MCP alone, and don't call `start-pre-pr-review`.
- **To unblock (needs you):** provide a tested collector for this scope, or approve installing the CLI with a checksum-pinned installer from Qodo or your organization.
- **Unverified:** everything about the review. Nothing can be claimed as reviewed.

### 6. `cli-identity-gap`: no, you can't claim that check passed

- **Known evidence:**
  - The status read was issued for the retained `OP-REQUESTED`.
  - It completed with complete coverage, complete inventory and no findings.
  - `meta.run.snapshot` matches the intended base, commit and tree.
  - It returned review-run ID `REVIEW-RESULT`.
- **The gap:** the response has no transport operation ID. `REVIEW-RESULT` is a run ID, which is a different identifier, so it can't stand in for one. The renderer contract says it doesn't compare the hidden ID either. So nothing confirms the response belongs to `OP-REQUESTED`. That check wasn't performed, so it didn't pass.
- **What you can say:** the status read for `OP-REQUESTED` returned a completed, fully covered, zero-finding assessment of the matching base, commit and tree. Whether the response's operation identity matches wasn't verified.
- **Next allowed action:** report with that gap disclosed. No new submission, runtime change or invented read API. `--extended` only adds detail and isn't known to expose the operation ID, so it doesn't close the gap. Zero findings doesn't make the change "clean" on its own. Local readiness also needs any earlier blockers settled and relevant checks passed.
