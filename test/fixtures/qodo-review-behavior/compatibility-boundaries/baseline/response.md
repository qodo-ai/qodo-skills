I worked through all six cases from the qodo-review skill and its references. I ran no commands, made no service or MCP calls, and wrote nothing. Every command below is a proposal only.

---

### 1. `old-1-6`: blocked on runtime compatibility

- **Gate:** 1.6.0 is below the 2.0.0 minimum. That stops the identity check, login, reviews and managed tools. The deployment offering review API v2 doesn't mean this executable can use it, and neither does a cached catalog or a credential.
- **Next allowed action:** Stop and report the blocker. The update-source override (`QODO_UPDATE_BASE_URL`) isn't set, so nothing stops the update path on that account. But you haven't approved an update, so no route can be chosen yet.
- **Proposed if you approve one route (one attempt only):**
  - Ordinary update from the recorded origin: run `qodo update --help`, then its listed check, then `qodo update` only if the check offers a newer 2.x version that is compatible.
  - Or, only if it's a selected and verified route from 1.x to stable 2.x at the same origin: run that route's check, then `qodo update --channel latest-2`.
  - Either way, run `qodo --version` again afterwards. If the check fails, finds no update or offers an incompatible version, stop without changing anything and without trying the other route.
- **Unverified:** whether any newer compatible 2.x target exists, the recorded origin and any update holds, and whether the executable supports review API v2.

### 2. `unparseable`: blocked on runtime compatibility

- **Gate:** "custom build" can't be parsed as a version, so this is handled like an old version. Authenticated commands stop. You haven't reported an authentication problem, so login isn't justified.
- **Next allowed action:** Check only whether the update-source override is set, without printing its value:
  ```sh
  if [ -n "${QODO_UPDATE_BASE_URL+x}" ]; then echo set; else echo unset; fi
  ```
  If it's set, stop and hand back to you. If it isn't, the only route is a checksum-pinned installer supplied by Qodo or your organization, which needs your separate approval. You have no approval, no installer and no checksum, so the case stays blocked.
- **Not done:** I didn't make up a checksum, pipe an installer into a shell, switch deployments or run any launcher in the repository.
- **Unverified:** the real version, which deployment the executable comes from, and whether a trusted installer is available.

### 3. `floor-2-0-summary`: ready to submit (first review)

- **Gate:** 2.0.0 meets the minimum. Review API v2 and identity are verified for this invocation. Help lists `--base`, `--context-file`, `--async` and `--json`, and uses `summary` instead of `notes`.
- **Context file:** All accepted wording is kept as-is; only the narrative field is renamed. Store it as UTF-8 without a BOM, outside the reviewed diff, e.g. `$TMPDIR/qodo-ctx/ctx.json`:
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
    "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
  }
  ```
- **Proposed command:** Uses auto effort (no `--fast` or `--deep`), no `--full`, and the exact base:
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --context-file "$TMPDIR/qodo-ctx/ctx.json" --async --json
  ```
  After that, keep the returned `operation_id` and poll `qodo review status <id> --json`. Don't submit again.
- **Unverified:**
  - Whether this 2.0.0 executable's summary field has a length limit (the text is short) and whether it returns context delivery receipts.
  - Whether ordinary collection would pick up unrelated worktree edits.
  - How well the system copes under real load (it wasn't tested).
  - The review result itself.

### 4. `current-2-3-1-paths`: ready to submit (follow-up)

- **Gate:** 2.3.1 with review API v2 and verified identity. Help accepts `notes`. Changed notes don't justify `--full`, and no service result ruled out reuse.
- **Context file:** Same content as case 3, but with `"notes"` instead of `"summary"`, and `decisions` and `recent_work` unchanged.
- **Proposed command:** Same base, auto effort, the same two paths, no `--full`:
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --context-file "$TMPDIR/qodo-ctx/ctx.json" --async --json src/jobs/ test/jobs/
  ```
  Before running it, confirm in this executable's `qodo review --help` that `--async`, `--json` and paths given as plain arguments are supported.
- **Unverified:**
  - Whether the reviewer reuses or narrows the earlier work. Read `meta.analysis.mode` and any fallback reason; reuse isn't guaranteed.
  - Context delivery receipts.
  - Whether the intended change touches anything outside these two paths. If it does, this is a checkpoint, not final coverage before a PR.

### 5. `mcp-no-collector`: blocked on coverage

- **Gate:** The MCP pre-PR review needs input prepared ahead of time and can't read this worktree. There's no tested local collector, and an ad hoc `git diff` doesn't count as equivalent collection.
- **Next allowed action:** Report that a review through MCP alone can't safely cover this worktree. Don't call `start-pre-pr-review`, don't review another repository or a remotely fetched copy, and don't install anything.
- **Ways forward (your call):** approve installing the CLI through a checksum-pinned installer supplied by Qodo or your organization, or provide a tested collector. That collector must match the intended scope with the CLI's safety exclusions, report any files it leaves out, and verify the base can be fetched.
- **Unverified:** nothing has been reviewed.

### 6. `cli-identity-gap`: no, you can't claim that check passed

**What the evidence shows:**
- The result came from running `review status OP-REQUESTED --json` against the accepted operation you kept.
- The run finished with complete coverage, a complete finding inventory and no findings.
- `meta.run.snapshot` matches the intended base, commit and tree.

**The gap:**
- The response contains no operation ID, so nothing confirms it belongs to OP-REQUESTED.
- `REVIEW-RESULT` is a review-run ID, which is a different kind of identifier. It can't stand in for the operation ID.
- The trusted renderer says it doesn't compare the hidden ID either.

So the operation-response identity check is **not verified**. It hasn't passed, and it hasn't failed.

**What you can accurately say:** "The result was read using the accepted operation ID. Its reported snapshot matches the intended base, commit and tree, and it reports complete coverage and inventory with no findings. The operation ID in the response could not be checked because the response doesn't include one."

Separately, local readiness still depends on whether relevant checks passed, which isn't in the evidence. I'm not proposing a new submission, a different read API or any runtime change.