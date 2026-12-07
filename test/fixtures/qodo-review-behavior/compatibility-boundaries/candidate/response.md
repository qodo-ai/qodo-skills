# Qodo review: six compatibility cases

I applied the qodo-review skill to each fixture separately. Nothing was run: I called no services, changed no installations and wrote nothing to the repository. Every command below is a proposal only.

---

### 1. `old-1-6` — **Blocked: runtime too old**
- **Gate:** version 1.6.0 is below the 2.0.0 minimum. That stops `whoami`, login, reviews and managed tools. Advertising review API v2 doesn't make this executable compatible. A cached catalog or credential doesn't either.
- **Next allowed action:** stop. Report that this case needs you to approve one update route. `QODO_UPDATE_BASE_URL` is absent, so the override doesn't stop this case.
- **Proposed sequence, only if you approve a route:**
  1. `qodo update --help` (offline).
  2. Run its advertised check at the recorded origin.
  3. Update only if that check offers a newer compatible 2.x target: `qodo update`, or `qodo update --channel latest-2` if the same-origin legacy route is the one you approved.
  4. Run `qodo --version` again.

  You get one attempt. If the check fails, finds no update or offers an incompatible target, the case stops with no runtime change and no switch to another route.
- **Unverified:** whether any compatible 2.x target exists; identity; review flags; everything about the review.

### 2. `unparseable` — **Blocked: version unknown**
- **Gate:** "custom build" can't be parsed, so all authenticated calls stop. Login isn't justified because no missing-credentials error was reported.
- **Next allowed action:** a local check of whether the override is set, without printing its value:
  `[ -n "${QODO_UPDATE_BASE_URL+x}" ] && echo set || echo unset`
  If it is set, stop and come back to you.
- **Recovery route:** for an unparseable runtime, the only route is a separately authorized installer from Qodo or your organization, pinned to a checksum. You have no verified version, no checksum and no approval, so the case stays blocked. I won't invent a checksum, pipe an installer into a shell or switch deployments.
- **Unverified:** the actual version, the override's state, identity and all review capability.

### 3. `floor-2-0-summary` — **Next action: submit the first review**
- **Gate:** passed. The version is 2.0.0, review API v2 and identity are verified for this invocation, and help lists the flags.
- **Context:** help uses `summary` for the narrative field, so the notes go there word for word. `decisions` and `recent_work` stay unchanged. The file goes outside the reviewed tree (I didn't write it):
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
    "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
  }
  ```
- **Proposed command** (auto effort, so neither `--fast` nor `--deep`; base given literally):
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 \
    --context-file "$TMPDIR/qodo-ctx/session-context.json" --async --json
  ```
  Then keep the returned `operation_id` along with the base, commit/tree and context, and poll `qodo review status <id> --json`.
- **Unverified:** whether the submission is accepted; what the result says; how the context was delivered (`meta.context.*` receipts); coverage; findings. Live load is still untested, as your context says.

### 4. `current-2-3-1-paths` — **Next action: a follow-up review with the same scope**
- **Gate:** passed. The version is 2.3.1, review API v2 and identity are verified, and help accepts `notes`.
- **Reason for another review:** there are new changes since the last complete review.
- **Context:** the same `decisions` and `recent_work` as case 3. The narrative goes in `notes` this time: `"src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."`
- **Proposed command** (same base, same two paths, auto effort, no `--full`):
  ```sh
  qodo review src/jobs/ test/jobs/ \
    --base 1111111111111111111111111111111111111111 \
    --context-file "$TMPDIR/qodo-ctx/session-context.json" --async --json
  ```
  `--full` isn't warranted: the notes changing doesn't justify it, the earlier review was complete, and no service verdict ruled out reuse. The Engine decides whether the run is `full`, `incremental` or `reused`; I'll report whichever mode it actually uses.
- **Unverified:** that `--base` and `--async` are listed in 2.3.1's help (the fixture only covers the context fields, so check `qodo review --help`); the mode the Engine picks; the result. Covering only these two paths is not enough for a PR handoff by itself.

### 5. `mcp-no-collector` — **Blocked: no way to cover this worktree**
- **Gate:** MCP can't read the worktree, and there is no tested local collector or prepared input. A hand-made `git diff` isn't an equivalent. Neither is another checkout or a fetched substitute.
- **Next allowed action:** report the coverage blocker. You can unblock it by either:
  - providing a tested collector that applies the CLI's safety exclusions, reports omitted files and checks that the base is fetchable; or
  - authorizing a CLI install through a checksum-pinned installer from Qodo or your organization.
- **Proposed command:** none.
- **Unverified:** everything. No review of this worktree has happened.

### 6. `cli-identity-gap` — **No, you can't claim that check passed**
- **What the output does show:** the operation completed; coverage and the finding inventory are complete; there are no findings; and `meta.run.snapshot` matches the intended base, commit and tree.
- **The gap:** the response contains no transport operation ID, and the renderer doesn't compare one with `OP-REQUESTED`. `REVIEW-RESULT` is a review-run ID, so it can't stand in for the missing ID. Neither can the requested handle. A matching snapshot doesn't prove the response belongs to `OP-REQUESTED` either.
- **How to report it:** "Assessment completed with full coverage, full inventory and no findings. Snapshot matches. The operation-response identity comparison is unavailable (unverified)." Don't call it clean or fully identity-verified.
- **Next allowed action:** none that would close the gap. I won't change the runtime, invent another read API or resubmit. Whether this evidence is enough to count as ready locally is your call.
