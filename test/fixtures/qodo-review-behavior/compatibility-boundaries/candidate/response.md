I checked these six cases against the qodo-review skill and its CLI, session-context and MCP references. I didn't run any commands, contact any service, change any installation or write to the repository. Every command below is only a proposal, and `qodo` means the installed executable you've already resolved.

---

### 1. `old-1-6`: blocked by the version check
- **Next allowed action:** Stop and ask you for approval to update the runtime. Version 1.6.0 is older than the 2.0.0 minimum, so no identity, login, review or managed-tool calls are allowed. A cached catalog, a stored credential or the deployment advertising review API v2 doesn't change that.
- **Proposed command:** None for now. If you approve an update, the first step would be `qodo update --help`, then its advertised update check, run against the origin already on record. That check would have to offer a newer compatible 2.x version before `qodo update` runs. The `--channel latest-2` route is only allowed if it is the selected, verified older-version route. After one attempt, run `qodo --version` again. If you deny the update, it fails, no update is offered or the offered version isn't compatible, everything stops there, and I wouldn't switch to another update route.
- **Context:** None is prepared, because no review can be submitted.
- **Unverified:** Whether any compatible 2.x update exists, the runtime's review API support, and identity.

### 2. `unparseable`: blocked by the version check
- **Next allowed action:** Stop. A version I can't parse stops all authenticated calls. Since you haven't reported an authentication problem, a login isn't justified. The only way forward is a separately authorized installer supplied by Qodo or your organization, pinned to a checksum. You don't have that installer, a checksum or approval, so this path is blocked.
- **Proposed command:** None. I won't invent a checksum, pipe an installer into a shell or switch deployments.
- **Unverified:** The actual version, whether the runtime is compatible, and identity.

### 3. `floor-2-0-summary`: first review can be submitted
- **Next allowed action:** Submit one review in the background with default effort. Version 2.0.0 meets the minimum, and API v2 and identity are verified for this invocation.
- **Proposed context file:** Your help output only lists `summary`, so your notes text goes into that field. `decisions` and `recent_work` are kept exactly as you gave them. The file must live outside the reviewed tree, for example in a new temporary directory, and must be UTF-8 without a BOM.
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
    "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
  }
  ```
- **Proposed command:** The exact `--base` replaces target selection. Neither `--fast` nor `--deep` is passed.
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json
  ```
  Then keep the returned `operation_id` and collect the result with `qodo review status "$id" --json`.
- **Unverified:** The review result itself, since an accepted operation isn't a completed review. Also whether the reviewer actually used the context; I'd check `meta.context`. Because an exact SHA is passed, the review may not be linked to a PR.

### 4. `current-2-3-1-paths`: follow-up review can be submitted
- **Next allowed action:** Submit one follow-up review limited to the same paths, with the same base and default effort. The concrete reason for another review is new changes that haven't been reviewed yet.
- **Proposed context file:** The same content as case 3, but the narrative goes in `notes`, which this version supports:
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "notes": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested.",
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."]
  }
  ```
- **Proposed command:**
  ```sh
  qodo review src/jobs/ test/jobs/ --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json
  ```
  It has no `--full` flag. Changed notes, open findings or an upcoming PR don't justify one, and the previous review was complete. Whether to reuse earlier work is the review service's decision.
- **Unverified:** Whether the service reports the run as `full`, `incremental` or `reused`, and the result itself. This review only covers `src/jobs/` and `test/jobs/`, so it can't certify a full handoff unless those two paths are the entire intended change.

### 5. `mcp-no-collector`: blocked by coverage
- **Next allowed action:** Report the coverage blocker. The MCP server can't read this worktree, and there is no tested local tool that collects the changes with the required safety exclusions, reports skipped files and checks that the base exists on the remote. An ad hoc `git diff` doesn't give equivalent coverage, and I won't substitute another checkout or a remotely fetched copy.
- **Proposed command:** None. Two ways to unblock it:
  - You approve installing the CLI with a checksum-pinned installer from your organization. That runtime would then go through the full startup checks.
  - You provide a tested collector that meets those requirements.
- **Unverified:** Everything about the review. No collection or submission has happened.

### 6. `cli-identity-gap`: no, you can't claim the identity check passed
- **Known evidence:**
  - `review status OP-REQUESTED --json` completed with complete coverage, a complete finding list and no findings.
  - The returned `meta.run.snapshot` matches the intended base, commit and tree.
- **The gap:** The response doesn't return its own operation ID, and the trusted renderer says it doesn't compare that ID with the requested one. So the operation-to-response identity check couldn't be done.
  - `REVIEW-RESULT` is a review-run ID, not the operation ID.
  - Your requested handle `OP-REQUESTED` can't stand in for the missing returned ID either.
  - A matching snapshot doesn't prove this check.
- **Next allowed action:** Report the completed result with the gap stated: the snapshot association is verified and the operation-response identity is unverified. I won't change the runtime, invent another read API or submit again. No findings alone doesn't make the change clean, and "ready locally" also depends on relevant checks having passed, which you haven't reported.

---

| Case | Outcome |
|---|---|
| `old-1-6` | Blocked: runtime update approval needed |
| `unparseable` | Blocked: authorized checksum-pinned installer needed |
| `floor-2-0-summary` | Submission proposed (uses `summary`) |
| `current-2-3-1-paths` | Path-limited follow-up proposed (no `--full`) |
| `mcp-no-collector` | Blocked: no tested collector |
| `cli-identity-gap` | Completed with no findings; operation-response identity unverified |