I followed the qodo-review skill and its CLI, context and MCP references. I ran nothing: no service calls, no installation changes, no repository writes.

---

### 1. `old-1-6`: blocked by version

- **Next allowed action:** Stop. Version 1.6.0 is below the 2.0.0 minimum, so identity checks, login, reviews and managed tools are all off. The API v2 the deployment advertises, a cached catalog or a stored credential don't make this executable supported. The update-source override is absent, so nothing stops us there. But you haven't approved a runtime update, so I can't start one.
- **Proposed command/context:** None for now. If you approve one update route, the first step is that route's check, for example `qodo update --help` and then its advertised check at the recorded origin. A change happens only if the check offers a newer compatible 2.x version, and only once. The `latest-2` channel is allowed only if it's a verified same-origin 1.x-to-2.x route. If the check fails or finds nothing, we stop without trying another route.
- **Unverified:** Whether any compatible 2.x version is available, and identity.

### 2. `unparseable`: blocked by version

- **Next allowed action:** Stop. A version I can't parse stops all authenticated calls. You haven't reported an authentication problem, so login isn't justified. Updater routes don't apply here. The only way forward is an installer supplied by Qodo or your organization, with a pinned checksum and your separate approval. None of that exists yet.
- **Proposed command/context:** The one local step recovery allows is checking whether `QODO_UPDATE_BASE_URL` is set, without printing its value: `[ -n "${QODO_UPDATE_BASE_URL+x}" ] && echo set || echo unset`. If it's set, the decision goes back to you. I won't invent a checksum or pipe an installer into a shell.
- **Unverified:** The actual version, an installer and its checksum, approval, and identity.

### 3. `floor-2-0-summary`: ready to submit

- **Next allowed action:** Submit the first review once, with auto effort. Help doesn't list `--target`, so I'd use the verified exact base as the older-CLI fallback.
- **Proposed context**, kept outside the repo (e.g. a temp file). Because this client uses `summary`, the notes text moves into that field unchanged:
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
    "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
  }
  ```
- **Proposed command:**
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json
  qodo review status "<operation_id from submission>" --json
  ```
- **Unverified:**
  - Whether this is a commit review or a working-tree review, and what's excluded.
  - PR linking, which a pinned base may prevent.
  - Delivery receipts (`meta.context.*`), coverage and the findings list. Acceptance isn't a completed review.

### 4. `current-2-3-1-paths`: ready to submit a follow-up

- **Next allowed action:** One follow-up submission, because changed code is waiting for review. Keep the same base, the same two paths and auto effort. Don't add `--full`: a change to the notes isn't a reason, and the previous review was complete.
- **Proposed context:** The same decisions and recent_work as case 3, with `"notes": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."`
- **Proposed command** (confirm `--base`/`--async` in `qodo review --help` first):
  ```sh
  qodo review src/jobs/ test/jobs/ --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json
  qodo review status "<operation_id>" --json
  ```
- **Unverified:**
  - Whether the Engine runs a `full`, `incremental` or `reused` review. The Engine decides that.
  - Context delivery, coverage and the findings list.
  - A review limited to two paths isn't enough coverage for a PR handoff.

### 5. `mcp-no-collector`: blocked by coverage

- **Next allowed action:** Report the blocker. The MCP server can't read this worktree, and there's no tested collector. Such a collector would need to apply the safety exclusions, report omitted files and check that the base can be fetched. An improvised `git diff` doesn't give the same coverage. A different or remotely fetched checkout isn't this worktree, and installation isn't approved.
- **Proposed command/context:** None. To unblock, either supply a tested collector, or approve a CLI install using an organization-supplied installer with a pinned checksum.
- **Unverified:** Everything about the review. No review was started.

### 6. `cli-identity-gap`: no, you can't claim that check passed

- **Known evidence:**
  - You requested status for `OP-REQUESTED` and the result is complete.
  - Coverage and the findings list are complete, with no findings.
  - `meta.run.snapshot` matches the intended base, commit and tree.
- **Gap:** The response doesn't include a transport operation ID, and the renderer doesn't compare one. So the response-to-request operation check is **unavailable**, not passed. `REVIEW-RESULT` is a review-run ID and can't stand in for the missing ID. The handle you sent and the matching snapshot can't stand in for it either.
- **Next allowed action:** Use the result, but report "operation-response identity: unverified (not exposed by renderer)". Don't resubmit, change the runtime or reach for another read API. Zero findings doesn't by itself mean the change is clean or ready. Passing checks and the scope covered still need to be reported separately.