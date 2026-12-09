I loaded the qodo-review skill and its CLI, session-context and MCP references, then worked through each case. I ran nothing, made no service calls and wrote nothing to the repository. The commands below are proposals.

---

### 1. `old-1-6`: stopped, runtime too old

- **Next allowed action:** Stop. Version 1.6.0 is below the 2.0.0 minimum, so whoami, login, review and managed-tool calls are all blocked. The deployment advertising review API v2 doesn't make this executable compatible, and neither does a cached catalog or credential.
- **Recovery path:** You've told me the update-source override is absent, so a route is possible. It needs your approval, and it gets one attempt:
  1. Inspect `qodo update --help` (using the resolved installed invocation) and use its advertised check.
  2. Proceed only if that check offers a newer, compatible 2.x target. Same-origin `latest-2` is valid only if it is the selected, verified legacy route from 1.x to 2.x.
  3. If the check fails, offers no update or offers an incompatible target, stop. Don't switch routes.
  4. After an approved attempt, run the `--version` probe again.
- **Proposed command:** None until you approve a route.
- **Unverified:** whether any compatible 2.x target is offered, whether the origin or channel has update holds, and identity.

### 2. `unparseable`: stopped, version can't be read

- **Next allowed action:** Stop. A version I can't parse blocks the same calls as an old one. You haven't reported an authentication problem, so login isn't justified.
- **Recovery path:** The only allowed local step is to check whether `QODO_UPDATE_BASE_URL` is set, without printing its value. If it is set, I stop and come back to you. Either way, an unparseable runtime can only be fixed through a separately authorized installer. That installer must come from Qodo or your organization and be pinned to a checksum. None exists here, so the case stays blocked. I won't invent a digest or pipe an installer into a shell.
- **Proposed command:** None.
- **Unverified:** the real version, whether it supports review API v2, the override's presence, and identity.

### 3. `floor-2-0-summary`: ready to submit (first review)

- **Next allowed action:** Write the context file outside the reviewed diff, then submit once in async mode. Version 2.0.0 meets the minimum, and identity is already verified for this invocation, so I don't recheck it.
- **Context:** Help offers `summary` rather than `notes`, so the same notes text goes in `summary`. Nothing is shortened. `decisions` and `recent_work` stay as given.
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
    "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
  }
  ```
- **Proposed command:** This uses auto effort (no `--fast`, `--deep` or `--full`), the exact base and ordinary working-tree capture. Replace `qodo` with the resolved invocation.
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 \
    --context-file "$PRIVATE_TMP/session-context.json" --async --json
  ```
  After that, poll the returned `.operation_id` with `qodo review status <id> --json`.
- **Unverified:** whether the context is delivered in full (check `meta.context.author_notes`), the review result, coverage, and the operation and snapshot identity. "Live load was not tested" must stay in the context as an open item.

### 4. `current-2-3-1-paths`: ready to submit (follow-up)

- **Next allowed action:** Submit once with the same paths, the same base and auto effort. Changed notes aren't a reason for `--full`, because no verdict ruled out reuse. The engine decides whether the result comes back as `full`, `incremental` or `reused`.
- **Context:** Use the case 3 text, but put the narrative in `notes` instead of `summary`, because 2.3.1 accepts that field. `decisions` and `recent_work` are unchanged.
- **Proposed command:**
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 \
    --context-file "$PRIVATE_TMP/session-context.json" --async --json \
    src/jobs/ test/jobs/
  ```
- **Unverified:** you only confirmed that help accepts the context fields, so `qodo review --help` should confirm `--base` and `--async` first. Also unverified: which reuse mode the engine reports, how the context was delivered, and the result. This is a path-limited review, so it can't count as full coverage before a PR.

### 5. `mcp-no-collector`: blocked on coverage

- **Next allowed action:** Report the blocker. The MCP pre-PR tool can't read this worktree. It only accepts input that a local collector has already prepared. There's no tested collector here that applies the CLI's safety exclusions, reports omitted files and checks the base can be fetched. A quick `git diff` doesn't give equivalent coverage. Installing the CLI isn't authorized, and reviewing another repository or a fetched copy would review the wrong code.
- **Proposed command:** None.
- **To unblock:** either approve an install of the CLI through the trusted, checksum-pinned route, or supply a tested collector that matches this scope.
- **Unverified:** everything about the review itself.

### 6. `cli-identity-gap`: no, the operation-identity check didn't pass

**Answer: you can't claim the operation-response identity check passed.**

What is known:
- `review status OP-REQUESTED --json` finished and reports complete coverage, a complete finding inventory and no findings.
- `meta.run.snapshot` matches the intended base, commit and tree. That snapshot check passed.

The gap:
- The response doesn't include the transport operation ID it was answering for. The renderer's contract says it never compares that hidden ID with OP-REQUESTED.
- REVIEW-RESULT is the review-run ID. Substituting it, `meta.run.id` or the ID you requested would make the check pass by assumption. A matching snapshot also doesn't prove which operation the response belongs to.

How to report it: "Completed, full coverage, no findings, snapshot verified; the operation-response identity comparison is unavailable (unverified)." No further action is allowed to close the gap: no runtime change, no other read API and no resubmission. Separately, no findings doesn't settle any earlier required findings, and handing off to a PR is still unverified.