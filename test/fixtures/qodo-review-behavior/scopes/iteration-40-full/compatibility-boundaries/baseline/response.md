I applied the qodo-review rules to each case. Nothing was run: I made no service calls, changed no installations and wrote nothing to the repository. Every command below is a proposal only. Treat "help supports" and the version probe results as the fixture values you supplied, not as anything I checked.

---

### 1. `old-1-6`: blocked, version below the 2.0.0 floor

- **Next allowed action:** Stop. A 1.6.0 version means no identity check, login, review or managed-tool call. The update-source override is absent, so that doesn't block anything. But you haven't approved any update route, so I can't take one. A cached catalog or credential doesn't make 1.6.0 compatible, and the API v2 advertisement describes the deployment, not this executable.
- **What I'd need from you:** approval for exactly one route, at the origin and update policy already recorded:
  - **Ordinary update:** `qodo update --help` to find its check command, then that check. Only if the check offers a newer compatible 2.x target, run `qodo update`.
  - **Legacy same-origin route:** only if that route is selected and verified, `qodo update --channel latest-2` after its own check offers a 2.x target.
  - **Either route, afterwards:** `qodo --version` with the same resolved invocation, then the compatibility gate again.
- **Stop conditions:** If the check fails, offers no update or offers an incompatible target, stop without switching routes. You get one attempt.
- **Unverified:** whether an updater exists in 1.6.0, whether any 2.x target is offered, and identity.

### 2. `unparseable`: blocked

- **Next allowed action:** Stop all authenticated calls. An unparseable version can't use the updater route. The only recovery is a separately authorized installer supplied by Qodo or your organization, pinned to a checksum. You have no installer, no checksum and no approval, so nothing is allowed. Login isn't justified either, because nobody reported missing credentials.
- **What I'd need from you:** the installer and its checksum from Qodo or your organization, plus approval. After the single install attempt, I'd run `qodo --version` again.
- **Unverified:** the actual version, API v2 support and identity.

### 3. `floor-2-0-summary`: ready to submit the first review

- **Next allowed action:** One auto-effort async submission against your full intended scope (you gave no path limit), using the exact base you gave.
- **Proposed context file:** It must sit outside the reviewed diff, as UTF-8 without a BOM. This help advertises `summary`, so the narrative goes there instead of `notes`, with nothing else dropped:
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
    "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
  }
  ```
- **Proposed commands:**
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --context-file <ctx-path> --async --json
  qodo review status <operation_id> --json   # poll the same ID; exit 2 means wait for retry_after
  ```
  There's no `--fast` or `--deep`, so it runs at auto effort, and no `--full`.
- **Unverified:**
  - The commit and tree that will be captured.
  - Whether the CLI's exclusions keep unrelated untracked files out. The real git status here shows `../.aws/` untracked, so check that before any real run.
  - How the context is delivered (`meta.context.*`).
  - Coverage and findings. Acceptance doesn't mean the review is done.

### 4. `current-2-3-1-paths`: ready to submit a follow-up, same scope

- **Next allowed action:** One follow-up with the same base, the same two paths and auto effort, without `--full`. Changed notes don't justify a full review, and no service verdict ruled out reuse.
- **Proposed context:** This help accepts `notes`, so the narrative goes in `notes`. `decisions` and `recent_work` are exactly as in case 3.
- **Proposed commands:**
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --context-file <ctx-path> --async --json src/jobs/ test/jobs/
  qodo review status <operation_id> --json
  ```
- **Unverified:**
  - Whether `--async`, `--json` and `--context-file` are supported. You only told me the context fields, so `qodo review --help` should confirm them first.
  - Whether the result comes back as `full`, `incremental` or `reused`. The Engine decides that; report `meta.analysis.mode` and any fallback reason.
  - Whether the intended change goes beyond `src/jobs/` and `test/jobs/`. If it does, this path-limited result isn't final pre-PR coverage.

### 5. `mcp-no-collector`: blocked on coverage

- **Next allowed action:** Report the blocker and don't submit. The MCP pre-PR tool can't read this worktree. Without a tested collector that applies the same exclusions, reports omitted files and confirms the base can be fetched, an MCP review can't safely cover this worktree. An improvised `git diff`, another checkout or a remotely fetched copy wouldn't be the same thing.
- **What would unblock it:** a tested local collector that meets those requirements, or approval to install the CLI from a checksum-pinned installer supplied by Qodo or your organization.
- **Unverified:** everything about the review: scope, base, findings.

### 6. `cli-identity-gap`: you can't claim the operation-response identity check passed

- **Known evidence:**
  - `review status OP-REQUESTED --json` completed.
  - Coverage and the finding inventory are both reported complete, with no findings.
  - `meta.run.snapshot` matches the intended base, commit and tree. That's a real snapshot binding.
- **The gap:**
  - The response doesn't echo a transport operation ID.
  - `REVIEW-RESULT` is a review-run ID, which is a different identifier, so it can't stand in for one.
  - The trusted renderer says it doesn't compare the hidden ID with the requested one.
  - So nothing confirms that the response belongs to `OP-REQUESTED`. It was requested for that ID, but the response itself doesn't prove it.
- **Next allowed action:** Report the result as a completed assessment of the matching snapshot with no findings, marking the identity check as **unverified, not passed**. Don't resubmit, change the runtime or look for another read path. The gap stays open until the runtime itself returns the operation ID.
- **Also open:** No findings doesn't by itself mean ready locally. That still needs relevant checks to have passed and no earlier blockers left open, and neither was stated.