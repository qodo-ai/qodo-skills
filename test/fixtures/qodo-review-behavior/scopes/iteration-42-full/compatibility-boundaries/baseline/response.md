I loaded the qodo-review skill and its CLI, context, MCP and finding-result references. I ran nothing: no version probes, environment checks, service calls, installs or writes. Everything below is a plan from your fixtures, not a test of an installed runtime.

---

### 1. `old-1-6`: **Blocked until you approve an update route**

- **Why:** The skill requires Qodo CLI 2.0.0 or newer. With 1.6.0, the identity check (`whoami`), login, reviews and Qodo's managed tools all stop. Having review API v2 on the server, a cached catalog or a credential doesn't make this executable supported.
- **Override:** You said `QODO_UPDATE_BASE_URL` is absent, so that check doesn't block anything.
- **Next allowed action:** Report that the runtime is too old, then ask you to approve one route. I can't choose a route for you or change the runtime myself.
- **Proposed commands, only after you approve one route:**
  - Ordinary update from the recorded origin: run `qodo update --help`. Then run the check it advertises. Run `qodo update` only if that check offers a newer, compatible 2.x version.
  - Or, only if you specifically choose it and it's verified: the same-origin 1.x-to-2.x route, `qodo update --channel latest-2`. Run its check first.
  - After one attempt, probe again with `qodo --version`. A failure, no update available, or an incompatible target stops there. I wouldn't fall back to another route.
- **Unverified:** whether any update is offered, the target version, identity, and any review result.

### 2. `unparseable`: **Blocked: no supported runtime route**

- **Why:** "custom build" can't be parsed as a version, so it's treated like an old version and authenticated calls stop. For an unparseable runtime, the only route is a separately authorized installer with a checksum supplied by Qodo or your organization. You have no checksum and no approval.
- **Next allowed action:** One local check of whether the override is set, without printing its value:
  ```sh
  if [ -n "${QODO_UPDATE_BASE_URL+x}" ]; then echo set; else echo unset; fi
  ```
  If it's set, stop and hand back to you. Either way, the run stays blocked until you supply an approved checksum-pinned installer.
- **Not allowed:** logging in (you reported no authentication problem), inventing a checksum, piping an installer into a shell, or switching deployments.
- **Unverified:** the actual version, the override's state, identity and any review result.

### 3. `floor-2-0-summary`: **Submit one first review with the default (auto) effort**

- **Next allowed action:** Write the context file outside the worktree, then submit once without paths. This is the first review, so it covers the full worktree. Version 2.0.0 uses `summary` in place of `notes`, carrying the same text. `decisions` and `recent_work` are kept word for word:
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
    "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
  }
  ```
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 \
    --context-file "$OUTSIDE_REPO/session-context.json" --async --json
  qodo review status "<operation_id>" --json   # poll; exit 2 → honor retry_after
  ```
  There's no `--fast` or `--deep` because nothing calls for them. Keep the returned operation ID with the base, commit, tree and context.
- **Unverified:**
  - whether the submission is accepted and the result it returns
  - the context delivery receipt: whether `meta.context.author_notes` shows `inline`, `summarized` or `truncated`
  - whether this older client caps the field at about 4,000 characters (this text is well under that)
  - coverage completeness and the full finding inventory

### 4. `current-2-3-1-paths`: **Submit one follow-up review limited to the same paths**

- **Reason to review again:** There are changed changes waiting for review. The context uses `notes`, since this version accepts it, with the same accepted text as case 3. `recent_work` describes the new changes as you specified.
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 \
    --context-file "$OUTSIDE_REPO/session-context.json" --async --json \
    src/jobs/ test/jobs/
  ```
- **Deliberately left out:** `--full` (changed notes alone don't justify it), `--fast` and `--deep`. Base, scope and effort stay the same. Qodo's review engine decides whether to report `full`, `incremental` or `reused`.
- **Unverified:**
  - which analysis mode the engine reports, and why if it can't reuse the previous review
  - excluded or omitted files
  - the context delivery receipt
  - the findings

  A review limited to these paths is not full coverage for a PR handoff if the intended change touches other paths.

### 5. `mcp-no-collector`: **Blocked: MCP can't cover this worktree**

- **Why:** The MCP pre-PR review can't read the worktree. It needs a tested local collector that applies the CLI's safety exclusions, reports omitted files, verifies the base can be fetched and keeps the submitted snapshot. A quick `git diff` isn't equivalent. A remote or unrelated checkout isn't this worktree.
- **Next allowed action:** Report the coverage blocker and make no MCP review call. To unblock it, you could either:
  - provide a tested collector, or
  - authorize installing the CLI through a checksum-pinned installer from Qodo or your organization.
- **Unverified:** everything about the review. No result exists.

### 6. `cli-identity-gap`: **No, you can't claim the operation-response identity check passed**

- **What's known:**
  - `review status` was called with OP-REQUESTED and completed.
  - Coverage and inventory are complete.
  - There are no findings.
  - `meta.run.snapshot` matches the intended base, commit and tree.

  So the result is tied to the intended snapshot, and you know which operation you requested.
- **The gap:** The response doesn't return a transport operation ID. REVIEW-RESULT is a review-run ID, a different identifier, so it can't stand in for one. Your renderer contract also says it doesn't compare the hidden ID. Nothing checked that the response belongs to OP-REQUESTED.
- **What to report:** The review is complete and the snapshot matches. The operation-response identity is not verified, and that check didn't run. Don't fill the gap with REVIEW-RESULT. Don't assume `--extended` would return the ID either; the reference doesn't say it does.
- **Readiness:** Even with no findings, saying it's ready locally also needs earlier findings settled and relevant checks passed. Those are separate from this identity gap.