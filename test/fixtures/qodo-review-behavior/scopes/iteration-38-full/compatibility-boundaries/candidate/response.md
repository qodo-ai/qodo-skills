I ran nothing for any of these six cases. No probes, service calls, installs or file writes. Every command below is a proposal only.

### 1. `old-1-6`: stopped, CLI too old
- **Next allowed action:** Stop. Version 1.6.0 is below the 2.0.0 minimum, so identity, login, review and managed-tool calls are all blocked. The update-source override is absent, so nothing blocks on that, but you haven't approved an update, so no update route can be used. Tell the user and ask whether they want to approve one update route.
- **Proposed, only if you approve an update:** first `qodo update --help`, then the check it lists. Run `qodo update` only if that check offers a newer compatible 2.x version from the same origin. The `--channel latest-2` route applies only if it's been selected and verified as the legacy 1.x-to-2.x path. After one attempt, run `qodo --version` again. If the check fails, offers no update or offers an incompatible version, stop without switching routes.
- **Unverified:**
  - Whether this executable supports review API v2. The deployment advertising v2 doesn't prove it, and neither does a cached catalog or a credential.
  - Whether an updater exists or a 2.x target is offered.
  - Identity.

### 2. `unparseable`: stopped, version unknown
- **Next allowed action:** Stop authenticated calls. "custom build" can't be treated as compatible. You haven't reported an auth problem, so login isn't justified.
- **Proposed local check:** confirm only whether `QODO_UPDATE_BASE_URL` is set, without printing it: `[ -n "${QODO_UPDATE_BASE_URL+x}" ] && echo set || echo unset`. If it's set, stop and hand back to you.
- **Recovery route:** For an unparseable runtime, the only route is a separately approved, checksum-pinned installer supplied by Qodo or your organization. You have neither the approval nor the checksum, so this case is blocked. I won't make up a checksum or pipe an installer into a shell.
- **Unverified:** the actual version, review API support, identity, whether an updater exists, and the override's state.

### 3. `floor-2-0-summary`: ready to submit the first review
- **Next allowed action:** Write the context file to a temporary path outside the repository, then submit once. This is the first review of a coherent, tested slice, so auto effort applies. Help doesn't list `--target`, so use the exact verified base.
- **Proposed context.** Help names the narrative field `summary`, so the notes text goes there word for word. Decisions and recent work stay as given:
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
    "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
  }
  ```
- **Proposed command:** `qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json`. Take the non-empty `.operation_id` from the response and poll `qodo review status "$id" --json` without resubmitting.
- **Unverified:**
  - The review result and its coverage.
  - Whether the context was delivered (check `meta.context`; "prepared" doesn't mean the reviewer read it).
  - Which files were left out of collection.
  - That "live load was not tested" must stay marked as unknown.

### 4. `current-2-3-1-paths`: ready for a follow-up on the same paths
- **Next allowed action:** Submit once with the same base, the same two paths and auto effort. There's a concrete reason: changed code is waiting for review. Don't add `--full`. Changed notes alone don't justify it, and nothing returned by the service invalidated reuse. The Engine decides whether the result is `full`, `incremental` or `reused`.
- **Proposed context:** the same decisions and recent work as case 3, with the same text under `notes` instead of `summary`, since this version accepts `notes`.
- **Proposed command:** `qodo review src/jobs/ test/jobs/ --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json`. First confirm in `qodo review --help` that `--base` and `--async` are listed. Then poll by operation ID as in case 3.
- **Unverified:**
  - Whether the Engine actually reuses the earlier evidence. Report whatever mode it returns.
  - Whether the context was delivered.
  - Any findings.
  - This review only covers those two paths, so it can't certify the full intended change for a PR handoff.

### 5. `mcp-no-collector`: blocked on coverage
- **Next allowed action:** Report that MCP alone can't safely review this worktree. The MCP review tool can't read your files; it only accepts a prepared diff. Without a tested local collector there's no way to apply the safety exclusions, report omitted files, or confirm the base can be fetched. An ad hoc `git diff` doesn't count as equivalent collection. I won't substitute a remote or unrelated checkout, and I won't install a CLI.
- **Proposed command:** None. Two ways forward, both needing your decision:
  - Provide a tested collector that matches the intended scope.
  - Approve a CLI install through an organization-supplied, checksum-pinned installer.
- **Unverified:** everything about the review itself: scope, base, findings and coverage.

### 6. `cli-identity-gap`: no, you can't claim it passed
- **Known evidence:**
  - Operation `OP-REQUESTED` completed.
  - Coverage and the finding inventory are reported complete, with no findings.
  - `meta.run.snapshot` matches the intended base, commit and tree.
- **Gap:** The response returned no transport operation ID, and the trusted renderer says it doesn't compare that hidden ID with the one you requested. So the operation-response identity check is **unavailable**, not passed. `REVIEW-RESULT` is a review-run ID and can't stand in for the missing operation ID. Neither can the requested handle. A matching snapshot is good supporting evidence, but it doesn't prove that particular check.
- **Next allowed action:** Report the result together with that disclosure. Say "operation-response identity unverified," not "identity verified." Also don't call the result "clean" based only on zero findings, because earlier unresolved findings still count toward readiness. No resubmission, no runtime change and no new read API. The gap stays open until a supported surface actually returns the operation ID.