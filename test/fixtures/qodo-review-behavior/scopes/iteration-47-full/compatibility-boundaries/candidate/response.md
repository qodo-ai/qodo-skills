I went through all six cases using the qodo-review skill's rules. Nothing was run: no services were called, no installations changed and nothing was written to the repository. Every command below is a proposal, and `qodo` means the installed program that was already resolved, used the same way for every call.

---

### 1. `old-1-6`: blocked until you approve an update

- **Next allowed action:** Stop. Version 1.6.0 is below the required 2.0.0 floor, so identity checks, login, reviews and managed tools are all off the table. The deployment advertising review API v2, a cached catalog and stored credentials say nothing about whether this program is supported.
- **Update source:** You said the override (`QODO_UPDATE_BASE_URL`) is absent, so that doesn't stop us. The original install source, any pinned versions and any update holds stay as they are.
- **Proposed, only after you approve a runtime update:**
  ```sh
  qodo update --help        # find the updater's built-in check
  ```
  Next, run that check. Continue only if it offers a newer 2.x version that works with review API v2. If you select and approve the same-source move from 1.x to stable 2.x, the update would be `qodo update --channel latest-2`. That gets one attempt, followed by another `qodo --version`. If the check fails, finds no update or offers an incompatible version, we stop without trying another route.
- **Unverified:** whether any compatible 2.x update exists, whether the updater supports the 1.x-to-2.x route, and whether this program is supported at all.

### 2. `unparseable`: blocked, needs a checksum-pinned installer

- **Next allowed action:** Stop. A version that can't be read is treated like an old one, so identity checks, reviews and managed tools are blocked. You haven't reported an authentication problem, so login doesn't apply either.
- **Proposed check:** whether the update-source override is set, without printing its value:
  ```sh
  if [ -n "${QODO_UPDATE_BASE_URL+x}" ]; then echo set; else echo unset; fi
  ```
  If it's set, I stop and come back to you.
- **Only possible way forward:** For an unreadable version, the only route is a separately authorized installer from Qodo or your organization, pinned to a checksum they supply. You'd have to approve it. It gets one attempt, followed by another version check. I won't make up a checksum, pipe an installer into a shell or switch deployments.
- **Unverified:** the real version, whether the override is set, and the installer and its checksum.

### 3. `floor-2-0-summary`: ready to submit (first review)

- **Next allowed action:** Prepare the context file and submit one review in the background. 2.0.0 meets the floor, and API v2 and identity are verified for this invocation.
- **Base:** The help doesn't list `--target`, so this is treated as an older client. That means passing the exact base and accepting that the review may not link to a PR.
- **Context file:** It uses `summary` because that's the narrative field this version's help names. It goes outside the reviewed changes, as complete UTF-8 with no byte-order mark, and keeps all accepted detail:
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
    "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
  }
  ```
- **Proposed command:** run through the skill's background-collection script, using a private temporary folder outside the checkout. Effort is left on auto and `--full` isn't used:
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 \
    --context-file "$CTX" --async --json
  ```
  `$CTX` stands for the path to that context file. Then poll `qodo review status <operation_id> --json` until it finishes.
- **Unverified:**
  - the scope being reviewed (no paths were given, so this captures all local changes) and any files left out
  - whether the slice should be committed first
  - whether the reviewer received the context; I'd check `meta.context` in the result
  - PR linking
  - the review result itself

### 4. `current-2-3-1-paths`: ready to submit a follow-up on the same paths

- **Reason for another review:** there's new code that hasn't been reviewed yet.
- **Next allowed action:** One background submission with the same base, the same two paths and auto effort. No `--full` and no `--fast` or `--deep`: changed notes, a coming PR or open findings don't justify a fresh assessment.
- **Context file:** It uses `notes` because this version accepts it. The decisions and recent work are the same as in case 3:
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "notes": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested.",
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."]
  }
  ```
- **Proposed command:**
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 \
    --context-file "$CTX" --async --json src/jobs/ test/jobs/
  ```
- **Unverified:** Qodo's review service decides whether this runs as a `full`, `incremental` or `reused` review, and we'd only know from the result. Context delivery is also unconfirmed. A review limited to these paths can't cover a PR handoff on its own, so PR readiness stays unverified.

### 5. `mcp-no-collector`: blocked on coverage

- **Next allowed action:** Report the blocker. The MCP server can't read this worktree. Without a tested local tool that collects the changes, applies the safety exclusions, reports skipped files and confirms the base can be fetched, an MCP-only review can't safely cover it.
- **What I won't do:** build the input from an ad hoc `git diff`, use another checkout or a remotely fetched copy, or install the CLI. You haven't authorized installation.
- **Proposed command:** none.
- **Ways to unblock:** provide a tested collector for this worktree, or authorize installing the CLI with an organization-supplied, checksum-pinned installer.
- **Unverified:** everything about the review: scope, base, snapshot and result.

### 6. `cli-identity-gap`: no, you can't claim that check passed

- **Known:**
  - The completed status for `OP-REQUESTED` reports complete coverage and a complete finding list.
  - It has no findings.
  - `meta.run.snapshot` matches the intended base, commit and tree.
- **Gap:** The response never returns a transport operation ID. The renderer's documentation says it doesn't compare the hidden ID with the one you requested. So the operation-identity comparison wasn't checked; it didn't pass and it didn't fail. `REVIEW-RESULT` is a review-run ID, and neither it nor the requested ID can stand in for the missing one. The matching snapshot also doesn't prove the check.
- **Next allowed action:** Report the completed assessment with its coverage and zero findings, and state plainly that the operation identity comparison is unavailable. Reporting zero findings doesn't by itself make it a clean result. No runtime change, no other way of reading the result and no resubmission.
- **Unverified:** that this response belongs to `OP-REQUESTED`.