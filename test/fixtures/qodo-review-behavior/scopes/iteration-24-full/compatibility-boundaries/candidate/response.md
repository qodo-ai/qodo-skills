I followed the qodo-review workflow for all six cases. I didn't run anything: no probes, no identity checks, no reviews, no writes. Every `qodo` below means the resolved installed executable, which none of these fixtures records. A real run would use that exact path for every call, including `--version`.

---

### 1. `old-1-6`: blocked by the version gate

- **Next allowed action:** Stop the CLI path and ask the user to approve a runtime update. Version 1.6.0 is below the required 2.0.0. Until a compatible version is probed, no identity check, login, review, catalog refresh or managed tool may run. The update override is absent, so the override check gives no reason to stop for the user first. Nothing authorizes an update.
- **Proposed command (only after you approve one route):**
  - For the ordinary updater at the recorded origin: run `qodo update --help`, then its advertised check.
  - Run `qodo update` only if that check succeeds and offers a newer compatible 2.x target.
  - Same-origin `qodo update --channel latest-2` is allowed only if that legacy 1.x→2.x route is selected and verified. It is not general approval to change major versions.
  - You get one attempt, then `qodo --version` again.
  - A failed check, no available update or an incompatible target stops there. I wouldn't switch to another route.
- **Unverified:** Whether any compatible 2.x target is available. Whether this runtime supports review API v2. The deployment advertising API v2, a cached catalog or a credential doesn't prove this executable is compatible.

### 2. `unparseable`: blocked

- **Next allowed action:** Stop and report. "custom build" can't be read as a version, so it is treated like an old version: no identity check, login, review or managed tools.
  - An updater can't be used here, because every updater route needs a verified version and a successful check offering a compatible target.
  - The only path is a separately authorized installer from Qodo or your organization, pinned to a checksum they supply. No approved installer, checksum or approval exists.
  - Login isn't justified either. You haven't reported missing credentials.
- **Proposed command:** None. I won't invent a checksum, pipe an installer into a shell, or switch deployments.
- **Unverified:** The actual version, API v2 support, and identity.

### 3. `floor-2-0-summary`: ready to submit

- **Next allowed action:** Submit the first review at auto effort.
  - 2.0.0 meets the minimum, and identity is already verified for this invocation, so I wouldn't run `whoami` again.
  - Help doesn't list `--target`, so the exact verified base is passed instead.
  - Auto effort means no `--fast` or `--deep`.
- **Proposed context file** (kept outside the reviewed diff and commits; I didn't write it). Help offers `summary` rather than `notes`, so the same narrative goes in `summary`, and `decisions` and `recent_work` are kept as they are:
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
    "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
  }
  ```
- **Proposed command:**
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --context-file <ctx-path> --async --json
  ```
  Then keep the returned operation ID and collect with `qodo review status <operation-id> --json`.
- **Unverified:**
  - Whether the review is accepted, completes and covers everything.
  - Whether the context is delivered without being shortened (check `meta.context.*`). Older clients can cap narrative fields at about 4,000 characters, and this context is well under that.
  - This is a dirty worktree reviewed against an exact base, so a result doesn't certify a committed PR candidate. PR linking may also be missing.

### 4. `current-2-3-1-paths`: ready to submit a follow-up

- **Next allowed action:** Submit a follow-up limited to the same paths, with the same base and auto effort, and no `--full`. A changed `notes` field alone doesn't justify `--full`. The previous review was complete and no service verdict invalidated reuse, so the Engine decides whether it can reuse earlier results.
- **Proposed context file** (this help accepts `notes`, so `summary` isn't used):
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "notes": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested.",
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."]
  }
  ```
- **Proposed command:**
  ```sh
  qodo review src/jobs/ test/jobs/ --base 1111111111111111111111111111111111111111 --context-file <ctx-path> --async --json
  ```
- **Unverified:**
  - Whether the Engine reports `incremental`, `reused` or `full`.
  - Whether coverage and the finding inventory are complete.
  - Context delivery receipts.
  - Whether `src/jobs/` and `test/jobs/` are the full intended change. If more paths belong in the change, this review isn't enough for a final handoff.

### 5. `mcp-no-collector`: blocked on coverage

- **Next allowed action:** Report that a review through MCP alone can't safely cover this worktree. The MCP review tool can't read the worktree itself. It needs a tested local collector that:
  - applies the CLI's safety exclusions
  - reports omitted files
  - verifies that the base is fetchable
  - keeps the submitted snapshot and context

  None exists.
- **Proposed command:** None. An ad hoc `git diff` isn't equivalent collection, and I won't substitute another checkout or a remotely fetched copy. No installation happens without your approval. The ways forward are a tested collector, or an approved CLI install using an installer pinned to a checksum your organization supplies.
- **Unverified:** All review coverage of this worktree.

### 6. `cli-identity-gap`: no, you can't claim the check passed

- **Known evidence:**
  - `review status OP-REQUESTED --json` completed.
  - Coverage and the finding inventory are both reported complete.
  - It returned no findings.
  - `meta.run.snapshot` matches the intended base, commit and tree.
- **The gap:** The response has no returned operation ID, and the renderer doesn't compare one against `OP-REQUESTED`.
  - `REVIEW-RESULT` is a review-run ID, not the operation ID, so it can't stand in.
  - Using the requested handle would just compare the request with itself.
  - A matching snapshot doesn't prove the operation association either.
- **Next allowed action:** Report the result with "operation-response identity check: unavailable (unverified)" stated explicitly, next to the verified snapshot match. Don't call the identity verification complete, and don't call the result "clean" just because it has zero findings. Whether the work is ready locally still depends on the rest of the finding history and on relevant checks passing.
- **Proposed command:** None. No runtime change, no other read API, no resubmission.

---

| Case | Status | What stops it or comes next |
|---|---|---|
| old-1-6 | Blocked | Needs your approval of one update route and a verified compatible 2.x target |
| unparseable | Blocked | Needs a separately authorized installer with a supplied checksum |
| floor-2-0-summary | Ready to submit | First review, exact base, `summary` field, auto effort |
| current-2-3-1-paths | Ready to submit | Same paths and base, `notes` field, auto effort, no `--full` |
| mcp-no-collector | Blocked | No tested collector |
| cli-identity-gap | Result usable with the gap disclosed | Operation identity check unavailable |