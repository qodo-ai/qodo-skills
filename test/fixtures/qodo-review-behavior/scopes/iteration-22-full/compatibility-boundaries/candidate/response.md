Nothing was run for any of the six cases. I made no service calls, installations, runtime updates or repository writes, and no context files were written. Each case below shows the next allowed action, the proposed command or context, and what is still unverified.

---

### 1. `old-1-6`: stop; needs your runtime approval

- **Gate:** 1.6.0 is below the 2.0.0 minimum, so identity, login, review and managed-tool calls all stop. The customer deployment advertising review API v2 doesn't change this. Neither does a cached catalog or a stored credential: both describe the deployment or account, not this executable.
- **Next allowed action:** Report the incompatibility and ask whether you approve a runtime route. You said the update-source override is absent, so that check doesn't stop us. Nothing can change until you approve.
- **If you approve the ordinary updater at the recorded origin:** inspect `qodo update --help` and run its advertised check first. Run `qodo update` once only if that check offers a newer compatible 2.x target, then probe again with `qodo --version`. `--channel latest-2` is allowed only if that legacy 1.x→2.x route is specifically selected and verified. A failed check, no update, or an incompatible target stops there, with no switching to another route.
- **Unverified:** whether any compatible 2.x target is offered; your origin and version holds; identity; and the whole review.

### 2. `unparseable`: stop; installer route blocked

- **Gate:** "custom build" can't be parsed, so all authenticated calls stop. You reported no authentication problem, so there is no reason to log in.
- **Next allowed action:** Check only whether `QODO_UPDATE_BASE_URL` is set, without printing its value (for example `[ -n "${QODO_UPDATE_BASE_URL+x}" ] && echo set || echo unset`). If it is set, stop for you. Either way, an unparseable runtime can only be fixed through the separately authorized, checksum-pinned installer from Qodo or your organization. No checksum and no approval exist, so this case is **blocked**. I won't invent a digest, pipe an installer into a shell, or switch deployments.
- **Unverified:** the actual version, review API support, identity, and whether an updater exists.

### 3. `floor-2-0-summary`: submit the first review (auto effort, exact base)

- **Gate:** 2.0.0 meets the minimum, and API v2 and identity are verified for this invocation. Help shows no `--target`, so I'd pass the exact verified base. This is a coherent, tested slice awaiting its first review, so it uses auto effort (no `--fast` or `--deep`). Help offers only `summary`, so the notes text goes there unchanged, with `decisions` and `recent_work` kept as they are.
- **Proposed context** (a file outside the reviewed diff, kept out of commits by the repo's existing ignore rules):
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
    "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
  }
  ```
- **Proposed command:**
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --context-file "$QODO_REVIEW_CONTEXT" --async --json
  ```
  Keep the returned `operation_id` along with the base, commit/tree, scope and context, then collect with `qodo review status <operation_id> --json`.
- **Unverified:** whether it gets accepted, and the result itself. Also the context-delivery receipt (`meta.context.*`); a receipt still wouldn't prove the reviewer read it. Without `--target` the review may not link to a PR. Live load is untested.

### 4. `current-2-3-1-paths`: submit a path-limited follow-up (auto, no `--full`)

- **Gate:** 2.3.1, API v2 and identity are all fine. There's a concrete reason for another review: new changes are waiting. Changed notes and open findings aren't reasons for `--full`, and no verdict invalidated reuse. Help accepts `notes`, so it's used directly. Keep the same paths, base and auto effort.
- **Proposed context:** the same as case 3, with `"notes"` in place of `"summary"` (same text). `recent_work` lists the changes since the previous review.
- **Proposed command** (after confirming `--base`, `--async` and `--json` in `qodo review --help`):
  ```sh
  qodo review src/jobs/ test/jobs/ --base 1111111111111111111111111111111111111111 --context-file "$QODO_REVIEW_CONTEXT" --async --json
  ```
- **Unverified:** whether the Engine reports `full`, `incremental` or `reused` (that's its call, not something I'd promise), and the result. A review limited to two paths can't certify the full change before handoff. Any other intended paths would still need coverage.

### 5. `mcp-no-collector`: review blocked

- **Next allowed action:** Report that an MCP-only review can't safely cover this worktree. The MCP review tool (`start-pre-pr-review`) can't read the worktree itself. No tested collector exists to apply the safety exclusions, report omitted files and verify the base is fetchable. An ad hoc `git diff` is not equivalent coverage, and a different checkout or a remotely fetched copy would not be this worktree.
- **No command proposed.** Two ways to unblock: you approve installing the CLI using an organization-supplied, checksum-pinned installer, or you supply a tested collector that matches the intended scope.
- **Unverified:** everything, since no review was submitted.

### 6. `cli-identity-gap`: no, you can't claim the identity check passed

- **Known:** OP-REQUESTED completed. Coverage and inventory are complete, there are no findings, and `meta.run.snapshot` matches the intended base, commit and tree. The snapshot evidence holds up.
- **Gap:** The response returns no transport operation ID, and the renderer doesn't compare one with OP-REQUESTED. REVIEW-RESULT is a review-run ID, not a stand-in for that missing ID. The matching snapshot doesn't prove the check either.
- **Report it as:** "Assessment complete with complete coverage and no findings; snapshot verified; operation-response identity comparison **unavailable (unverified)**." Zero findings alone shouldn't be called "clean."
- **Next allowed action:** Read the warnings and `review_agent_comment` in the same result, and report the gap. Don't change the runtime, invent another read API or submit again. `--extended` would only add detail and wouldn't close the gap.