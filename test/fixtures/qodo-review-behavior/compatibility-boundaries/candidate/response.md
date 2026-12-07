Nothing was run for any of these cases. No service calls, runtime changes or repository writes. Each case below is judged on its own facts, as you asked.

---

### 1. `old-1-6`: blocked by an old runtime

- **Next allowed action:** stop the CLI path and ask you to approve one update route. Version 1.6.0 is below the 2.0.0 minimum. Because of that, no identity check, login, review or managed-tool call can run. The deployment advertising review API v2 doesn't make this executable supported. A cached catalog or credential doesn't either.
- **Recovery facts:** the `QODO_UPDATE_BASE_URL` override is absent, so that doesn't force a stop. Any recorded origin, version choices and update holds stay as they are. You haven't approved an update, so nothing can change yet.
- **Proposed commands, only after you approve one route:**
  ```sh
  qodo update --help            # find the advertised check
  # run the advertised check; continue only if it offers a newer compatible 2.x target
  qodo update                   # ordinary route, or, only if the verified legacy same-origin route is chosen:
  qodo update --channel latest-2
  qodo --version                # re-probe once after the single attempt
  ```
  If the check fails, finds no update or offers an incompatible target, everything stops before any runtime change. There's no switching to the other route.
- **Unverified:** whether a newer compatible 2.x target exists, whether the legacy route applies, identity, and catalog availability.

### 2. `unparseable`: blocked by an unknown version

- **Next allowed action:** check only whether the override is set, without printing its value:
  ```sh
  [ -n "${QODO_UPDATE_BASE_URL+x}" ] && echo set || echo unset
  ```
  If it's set, stop and hand back to you. Either way, the review path stays blocked.
- **Why:** "custom build" can't be parsed, so all authenticated calls are blocked. No updater route can apply, because there's no verified current version to update from. The only remaining route is a separately authorized installer pinned to a checksum, and neither the installer nor the approval exists. I won't invent a digest or pipe an installer into a shell. You haven't reported an auth problem, so login isn't justified either.
- **Needed from you:** a Qodo- or organization-supplied installer with its checksum, plus approval. After one install attempt, I'd probe `qodo --version` again.
- **Unverified:** the real version, review API support, identity and the override's state.

### 3. `floor-2-0-summary`: ready to submit

- **Next allowed action:** write the context file outside the repository, then submit at auto effort (no `--fast` or `--deep`). Help doesn't advertise `--target`, so the verified base is passed exactly. Help lists `summary` instead of `notes`, so the notes text goes in `summary` word for word. `decisions` and `recent_work` stay unchanged.
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
    "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
  }
  ```
  ```sh
  submission="$(qodo review --base 1111111111111111111111111111111111111111 \
      --context-file "$CTX_OUTSIDE_REPO" --async --json)"
  id="$(printf '%s\n' "$submission" | jq -er '.operation_id | select(type=="string" and length>0)')"
  qodo review status "$id" --json
  ```
- **Unverified:**
  - Whether the review gets linked to a PR. Without `--target`, passing an exact base can prevent that.
  - The commit and tree the review actually captured.
  - Whether the context was delivered in full (`meta.context.author_notes`).
  - The coverage and complete findings. An accepted submission is not a completed review.

### 4. `current-2-3-1-paths`: ready to submit a follow-up

- **Next allowed action:** submit with the same base, the same two paths and auto effort, without `--full`. Changed notes and open findings don't justify a full review, and no verdict ruled out reuse. The Engine decides whether the result is incremental, reused or full.
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "notes": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested.",
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."]
  }
  ```
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 \
      --context-file "$CTX_OUTSIDE_REPO" --async --json src/jobs/ test/jobs/
  # then: qodo review status "<operation_id>" --json
  ```
  `recent_work` includes the new behavior, so this round isn't presented as fixes only.
- **Unverified:** which mode the Engine reports, whether the context was delivered, and the result itself. Coverage limited to these paths isn't enough for a PR handoff unless those paths are the full intended change.

### 5. `mcp-no-collector`: review blocked

- **Next allowed action:** report the coverage blocker and stop. The MCP server can't read this worktree. Its review tool needs a prepared diff from a tested collector that applies the CLI's safety exclusions, reports omitted files and checks the base is fetchable. Without that, an MCP-only review can't safely cover this worktree.
- **Not allowed:** an ad hoc `git diff` (it isn't equivalent collection), a fetched substitute or a different checkout, inventing a collector mode, or installing the CLI.
- **To proceed, you'd need one of:**
  - Approval to install the CLI with an organization-supplied installer pinned to a checksum.
  - A tested collector that matches this scope and its exclusions.
- **Unverified:** everything about the review. No review exists.

### 6. `cli-identity-gap`: the assessment completed, but the identity check is unavailable

- **Answer:** no, you can't claim the operation-response identity check passed. It wasn't performed.
- **Known evidence:**
  - `review status OP-REQUESTED --json` completed.
  - It reports complete coverage, a complete inventory and no findings.
  - `meta.run.snapshot` matches the intended base, commit and tree.
- **Gap:**
  - The response contains no returned transport operation ID.
  - Your renderer contract says it doesn't compare that hidden ID with `OP-REQUESTED`.
  - `REVIEW-RESULT` is a review-run ID, so it can't stand in for the missing operation ID.
  - The requested handle can't stand in for it either.
  - Matching snapshot metadata is separate evidence and doesn't prove the operation association.
- **What you can report:** "The review completed with full coverage and no findings, and its snapshot matches. The check linking the response to the requested operation is unavailable." No findings doesn't settle earlier blockers or other readiness requirements on its own.
- **Next allowed action:** report the result with that caveat. Don't change the runtime, use another read API or submit again to close the gap.
