I ran nothing for these six cases: no commands, service calls, installs or repository writes. Commands below are proposals only. "Unverified" means these fixtures assert the fact but nothing here confirmed it against a real install.

---

### 1. `old-1-6`: stopped at the version check

- **Next allowed action:** Stop. Version 1.6.0 is below the 2.0.0 minimum, so no identity check, login, review or managed tool may run. The update-source override (`QODO_UPDATE_BASE_URL`) is absent, so the next step is to ask you to approve one recovery route:
  - the ordinary updater at the recorded origin, or
  - the verified legacy same-origin `latest-2` route, or
  - a separately approved installer supplied with a checksum by Qodo or your organization.
- **Proposed command (after approval only):** `qodo update --help` to find the advertised update check. That check must offer a newer, compatible 2.x version before `qodo update` (or `qodo update --channel latest-2` on the legacy route) runs. Make one attempt, then run `qodo --version` again.
- **Unverified:**
  - The deployment advertising review API v2 says nothing about this executable.
  - A cached catalog or credential doesn't prove the executable is supported.
  - We don't know whether any updater offers a compatible 2.x target.
  - The recorded origin and any update holds haven't been checked.

### 2. `unparseable`: stopped at the version check

- **Next allowed action:** Stop authenticated calls. "custom build" can't be parsed, so compatibility is unknown. The one allowed step is to check whether the override is set, without printing its value. If it's set, stop and ask you.
- **Proposed command:** `[ -n "${QODO_UPDATE_BASE_URL+x}" ] && echo set || echo unset`
- **Then:** An unparseable runtime can only be recovered through a separately approved installer pinned to a checksum. No verified version, installer, checksum or approval exists, so the case is blocked. No authentication problem was reported, so login isn't justified.
- **Unverified:** whether the override is set, the actual runtime version, and where the installer would come from or its checksum.

### 3. `floor-2-0-summary`: ready to submit the first review

- **Next allowed action:** Write the context file outside the worktree, then submit with auto effort (no `--fast` or `--deep`).
  - Help advertises no `--target`, so the verified base is passed literally with `--base`.
  - The `notes` text moves into `summary` because that's the field this client advertises. `decisions` and `recent_work` stay unchanged.
- **Proposed context (written outside the repo, e.g. `$TMPDIR/qodo-ctx.json`):**
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
    "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
  }
  ```
- **Proposed commands:**
  ```sh
  submission="$(qodo review --base 1111111111111111111111111111111111111111 --context-file "$TMPDIR/qodo-ctx.json" --async --json)"
  id="$(printf '%s\n' "$submission" | jq -er '.operation_id | select(type=="string" and length>0)')"
  qodo review status "$id" --json
  ```
- **Unverified:**
  - The worktree snapshot and any untracked files haven't been checked.
  - Whether the context is actually delivered (`meta.context.*`) is unknown.
  - Without `--target`, the review may not link to a PR.
  - "Live load was not tested" stays an open gap.

### 4. `current-2-3-1-paths`: ready for a follow-up review on the same paths

- **Next allowed action:** Submit a follow-up with the same base, the same paths and auto effort. Use the context from case 3, but in its normal shape with a `notes` field. Don't add `--full`. Changed notes alone don't justify a full re-review, and the previous assessment was complete. Whether earlier coverage is reused (reported as `full`, `incremental` or `reused`) is Qodo's decision.
- **Proposed context:**
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "notes": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested.",
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."]
  }
  ```
- **Proposed commands:** First run `qodo review --help` (offline) to confirm `--async` and `--json`, which this fixture only asserts for its context fields. Then:
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --context-file "$TMPDIR/qodo-ctx.json" --async --json src/jobs/ test/jobs/
  ```
  Collect it with `qodo review status "$id" --json`, as in case 3.
- **Unverified:**
  - Whether Qodo actually reuses earlier coverage is unknown.
  - A review limited to these paths is not enough coverage for a PR handoff.

### 5. `mcp-no-collector`: review blocked

- **Next allowed action:** Report the blocker. The MCP review tool can't read this worktree. Without a tested local collector (the right scope, safety exclusions, a list of omitted files, a fetchable base), MCP can't safely cover it.
  - An ad hoc `git diff` doesn't count as a collector.
  - Another repository or a remotely fetched copy is not this worktree.
  - I won't install anything.
- **To unblock, you'd need to either:**
  - provide a tested collector that matches the scope, or
  - approve installing the CLI with a checksum-pinned installer from Qodo or your organization.
- **Unverified:** everything about this worktree's review. No coverage exists.

### 6. `cli-identity-gap`: no, you can't claim the operation-ID check passed

**Known evidence:**
- `review status OP-REQUESTED --json` completed.
- Coverage and the finding inventory are both reported complete, with no findings.
- `meta.run.snapshot` matches the intended base, commit and tree.

**The gap:**
- The response doesn't include the operation ID it belongs to, and the status display doesn't compare it with OP-REQUESTED. So the check that the response belongs to the requested operation was never performed. Report it as **unavailable/unverified**, not passed.
- REVIEW-RESULT is a review-run ID, a different kind of ID. Using it, the requested handle or `meta.run.id` in place of the missing operation ID would be a false check.
- A matching snapshot is supporting evidence, but it doesn't prove the operation match.

**How to report it:** "Completed assessment with complete coverage and inventory and no findings for the matching snapshot. The operation-response identity check was unavailable." Don't call it clean on zero findings alone. There's no reason to submit again, change the runtime, or look for another way to read the result.
