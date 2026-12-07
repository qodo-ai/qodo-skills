I worked through each case using the qodo-review rules. I ran no commands, called no services, changed no installations and wrote nothing. Every command below is a proposal for your review.

---

### 1. `old-1-6`: blocked until you approve an update route

- **Next allowed action:** Stop. Version 1.6.0 is below the 2.0.0 minimum, so `whoami`, login, reviews and managed tools are all off-limits. The update-source override (`QODO_UPDATE_BASE_URL`) is absent, so there's nothing to hand back on that. The next step is to ask whether you want to approve an update route.
- **Why the evidence isn't enough:** The deployment advertising review API v2 describes the server, not this executable. A cached catalog or a stored credential doesn't prove compatibility either.
- **Proposed commands, only after you approve one route:**
  ```sh
  qodo update --help      # find the advertised check for the recorded origin
  # run that check; continue only if it offers a newer compatible 2.x target
  qodo update             # ordinary route; or `qodo update --channel latest-2` only if the verified legacy same-origin route was the one you selected
  qodo --version          # re-probe once, then apply the 2.0.0 gate again
  ```
  You get one attempt. If the check fails, offers no update or offers an incompatible target, I stop without changing the runtime or switching routes.
- **Unverified:** the recorded origin, any update holds or pinned versions, whether a compatible 2.x target exists, and whether a 1.x-to-2.x route is supported.

### 2. `unparseable`: blocked with no available route

- **Next allowed action:** Stop. "custom build" can't be checked against the minimum, so authenticated calls are blocked. Login isn't justified either, because no missing-credential error was reported. The one local step still allowed is checking whether the override is set, without printing its value:
  ```sh
  if [ -n "${QODO_UPDATE_BASE_URL+x}" ]; then echo set; else echo unset; fi
  ```
  If it's set, I stop and hand it to you.
- **Why there's no route:** A runtime that can't be parsed can only be fixed with a separately authorized installer pinned to a checksum supplied by Qodo or your organization. No checksum or approval exists. I won't invent a digest, pipe an installer into a shell, use a repository-local launcher or switch deployments.
- **Unverified:** the actual version, whether the override is set, review API support and identity.

### 3. `floor-2-0-summary`: ready for a first review

- **Next allowed action:** Prepare the context file, then make one auto-effort async submission (auto means no `--fast` or `--deep` flag).
  - Version 2.0.0 meets the minimum, and identity is verified for this invocation.
  - The help output doesn't list `--target`, so I'd use the older-CLI fallback: pass the verified remote base explicitly.
  - The help output's narrative field is `summary`, so your `notes` text goes there word for word. `decisions` and `recent_work` stay as they are.
- **Proposed context file**, stored outside the repository and the reviewed diff (for example in a unique temp directory):
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
    "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
  }
  ```
- **Proposed commands:**
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json
  # extract the nonempty .operation_id, then poll it; never resubmit to poll
  qodo review status "$OPERATION_ID" --json
  ```
- **Unverified:**
  - Whether commits are allowed. If not, this is a working-tree review, and it doesn't certify a pushed tree.
  - Whether unrelated or excluded files were checked before submitting.
  - PR linking, which an explicit base may prevent.
  - How the context is delivered (`meta.context` may say summarized or truncated).
  - The result itself. An accepted submission is not a completed review.

### 4. `current-2-3-1-paths`: ready for a follow-up review

- **Next allowed action:** Make one follow-up submission. The reason is new code awaiting review since the last complete review. It keeps the same two paths, the same base and auto effort, with no `--full`. Changed notes alone don't justify `--full`, and the engine decides whether the result is full, incremental or reused.
- **Proposed context file:** Version 2.3.1 accepts `notes`, so the same narrative uses that field.
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "notes": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested.",
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."]
  }
  ```
- **Proposed commands:**
  ```sh
  qodo review src/jobs/ test/jobs/ --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json
  qodo review status "$OPERATION_ID" --json
  ```
- **Unverified:**
  - Whether the engine actually reuses the previous evidence. I'll report whatever mode it returns.
  - Whether `--help` accepts the path-arguments-before-flags order.
  - The commit and working-tree state, as in case 3.
- **Limitation:** A review limited to these paths isn't enough coverage for a PR handoff.

### 5. `mcp-no-collector`: blocked on coverage

- **Next allowed action:** Report the blocker. The review tool on the MCP server can't read this worktree. It needs a prepared diff from a tested collector that applies the CLI's safety exclusions, reports omitted files and confirms the base can be fetched. No such collector exists.
- **What I won't do:** substitute an ad hoc `git diff`, another checkout or a remotely fetched snapshot, or install anything.
- **Proposed commands:** none.
- **Ways to unblock, your call:**
  - Authorize a Qodo CLI install from a checksum-pinned installer supplied by Qodo or your organization.
  - Supply a tested collector for this worktree's scope.
- **Unverified:** everything about the review. No coverage exists.

### 6. `cli-identity-gap`: you can't claim the identity check passed

- **Answer:** No. Report the operation-response identity comparison as **unavailable/unverified**.
- **Known evidence:**
  - The completed status read was for the retained operation OP-REQUESTED.
  - It reports complete coverage and a complete inventory, with no findings.
  - Its `meta.run.snapshot` matches the intended base, commit and tree.
- **The gap:**
  - The response has no transport operation ID to compare with OP-REQUESTED, and the trusted renderer says it doesn't make that comparison.
  - REVIEW-RESULT is a review-run ID, not a transport operation ID. It can't stand in for the missing one, and neither can the requested handle.
  - A matching snapshot doesn't prove that the response belongs to that operation.
- **Next allowed action:** Report it as a completed assessment of the matching snapshot with no findings, coverage and inventory complete, and operation-response identity unverified. Don't change runtimes, resubmit or use another read API.
- **Not established:** Zero findings alone don't make it clean or ready. Any earlier unresolved findings, passing checks and PR handoff are separate gates that this result doesn't settle.