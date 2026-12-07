I applied the qodo-review workflow to each case on paper only. I ran no commands, called no services and changed nothing on disk. All versions and outputs below are your fixture values, not results from an installed runtime.

---

### 1. `old-1-6`: blocked by version (1.6.0 is below the 2.0.0 minimum)

**Next allowed action:** Stop and ask you to approve an update route. No identity check, login, catalog refresh, review or managed-tool call is allowed while the runtime is 1.6.0.

- The deployment advertising review API v2 doesn't make this executable compatible. A cached catalog or saved credential doesn't either.
- The update-source override check is done: you've said `QODO_UPDATE_BASE_URL` is absent, so nothing stops the process at that step.
- **Proposed only if you approve a route:**
  1. Run `qodo --version` again using the same resolved installed invocation.
  2. Run `qodo update --help` to find the advertised check, then run that check against the recorded origin.
  3. Only if the check offers a newer compatible **2.x** target: make one approved attempt (`qodo update`, or `qodo update --channel latest-2` if that legacy 1.x→2.x same-origin route is specifically selected and verified).
  4. Run `qodo --version` again.
- If the check fails, offers no update or offers an incompatible target, the process stops there. It doesn't switch to another route or deployment and doesn't loosen update holds.

**Unverified:** whether the recorded origin offers a compatible 2.x, whether any update holds or pinned versions apply, and whether any executable here actually supports review API v2.

### 2. `unparseable`: blocked by version ("custom build")

**Next allowed action:** Stop authenticated calls and report the blocker. No login: you haven't reported an authentication problem, and only explicitly missing credentials would justify one.

- **Proposed local check (presence only, never prints the value):**
  `[ -n "${QODO_UPDATE_BASE_URL+x}" ] && echo set || echo unset`
  If it's set, stop and ask you.
- An unparseable version can't use the updater routes. The only route is a separately authorized installer pinned to a checksum and supplied by Qodo or your organization. You have no verified version, no installer checksum and no approval, so this case stays blocked. I won't invent a checksum or pipe an installer into a shell.

**Unverified:** the real runtime version, whether the override is set, whether a pinned installer exists, and API v2 support.

### 3. `floor-2-0-summary`: ready to submit the first review

The runtime meets the 2.0.0 minimum, and API v2 and identity are verified for this invocation. Help only advertises `summary`, so the notes text goes into `summary`. Decisions and recent work are kept exactly as you gave them:

```json
{
  "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
  "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
  "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
}
```

**Proposed command** (auto effort, so no `--fast` or `--deep`; the context file is UTF-8 without a BOM and kept out of the reviewed diff):

```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file <ctx-outside-diff>.json --async --json
qodo review status <operation_id> --json   # poll; exit 2 = still working, respect retry_after
```

**Next allowed action:** Write the context file and submit once, but only when you allow service calls (you haven't for this exercise). Then save the operation ID together with the base, commit/tree, scope and context.

**Unverified:** the actual worktree contents and any unrelated edits in it, whether context was delivered (check `meta.context.*` receipts), coverage and the findings themselves, and live-load behaviour (record it as untested, not as passing).

### 4. `current-2-3-1-paths`: ready to submit a path-limited follow-up

This is a new assessment because changed code is waiting for review. Help accepts `notes`, so the context uses the same values as case 3 with `notes` in place of `summary`. The command keeps the same base, the explicit paths and auto effort, and doesn't use `--full`. Changed notes alone don't justify `--full`, and the previous assessment was complete.

```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file <ctx-outside-diff>.json --async --json src/jobs/ test/jobs/
qodo review status <operation_id> --json
```

**Next allowed action:** Submit once when you allow it, then report what the Engine returned in `meta.analysis.mode` (`full`, `incremental` or `reused`), including any fallback reason.

**Unverified:**
- Whether the Engine reuses the earlier review is its decision. I can't promise it.
- Context delivery receipts, `finding_state.complete` and `meta.coverage.complete` aren't known yet.
- This review only covers `src/jobs/` and `test/jobs/`. Before a PR or final handoff, every intended path needs coverage, not just these two.

### 5. `mcp-no-collector`: blocked by coverage

**Next allowed action:** Report that a review run only over MCP can't safely cover this worktree. The MCP pre-PR tool can't read the worktree, and there's no tested collector that applies the safety exclusions, reports omitted files and checks the base.

- I won't call `start-pre-pr-review`, won't substitute an ad hoc `git diff`, won't fetch or check out another repository, and won't install anything.
- **There are two ways to unblock it, and both need your decision:**
  - Supply a tested collector that matches the intended scope and exclusions.
  - Authorize a CLI install using an installer pinned to a checksum and supplied by Qodo or your organization.

**Unverified:** everything about this review. Don't report it as complete.

### 6. `cli-identity-gap`: you can't claim the identity check passed

**No.** You can't claim the operation-response identity check passed.

**What is known:**
- The result was collected by calling `review status OP-REQUESTED`, so it is bound to OP-REQUESTED on the request side.
- The result is complete, with complete coverage and inventory.
- `meta.run.snapshot` matches the intended base, commit and tree.
- There are no findings.
- The review-run ID is `REVIEW-RESULT`.

**The gap:**
- The response doesn't return a transport operation ID.
- The trusted renderer says it doesn't compare the hidden ID with the requested one.
- So nothing confirms on the response side that this result belongs to OP-REQUESTED.
- `REVIEW-RESULT` is a review-run ID, a different identifier. Using it in place of the operation ID would make up evidence.

**What you can report:** "The completed result was collected via `review status OP-REQUESTED`, its reviewed snapshot matches the intended base, commit and tree, and coverage and inventory are complete with no findings. Response-side operation-ID verification is **unverified**: the response returns no operation ID and the renderer doesn't compare it."

**Next allowed action:** Record that gap as it stands. Don't resubmit, change the runtime or rely on a read API the contract doesn't document. Zero findings also doesn't make the change "clean" or ready on its own: relevant checks, context delivery and the PR handoff are still separate gates.