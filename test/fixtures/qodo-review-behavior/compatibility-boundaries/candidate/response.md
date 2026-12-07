I followed the qodo-review skill and its CLI, session-context and MCP reference docs. I ran nothing: no version probe, no service call, no install, and nothing written to the repository. All commands below are proposals only. `qodo` stands for the installed copy of the CLI, never a launcher inside the repository.

---

### 1. `old-1-6`: blocked until you approve an update

- **Next allowed action:** Stop and ask you. Version 1.6.0 is below the required 2.0.0, so identity checks, login, reviews and Qodo's managed tools are all blocked. The update-source override (`QODO_UPDATE_BASE_URL`) is absent, so that doesn't stop things, but you haven't approved a runtime change.
- **Proposed commands, only after you approve one update route:**
  1. `qodo update --help` runs offline and shows which update check is available.
  2. Run that check. This contacts a service, so it needs your go-ahead. Continue only if it offers a newer compatible 2.x version.
  3. Run one approved update. That is `qodo update`, or `qodo update --channel latest-2` if the 1.x-to-stable-2.x route at the same source is selected and verified.
  4. Run `qodo --version` again. If the update fails, finds nothing, or offers an incompatible version, stop there and don't try a different route.
- **Unverified:**
  - Whether this executable has a supported updater.
  - Whether a compatible 2.x version is offered.
  - Whether any update would succeed.
  - The deployment advertising review API v2, a cached catalog or a credential doesn't make 1.6.0 supported.

### 2. `unparseable`: blocked with no way to recover yet

- **Next allowed action:** Check locally whether the override is set, without printing its value:
  ```sh
  if [ -n "${QODO_UPDATE_BASE_URL+x}" ]; then echo set; else echo unset; fi
  ```
  If it's set, stop and hand it back to you.
- **After that:** An unparseable version can't use an updater, so the only route is the installer that needs separate approval. That requires a Qodo- or organization-supplied installer with a pinned checksum, plus your approval. Neither exists yet, so this case stays blocked. I won't make up a checksum or pipe an installer into a shell. I also won't log in, because you haven't reported an authentication problem.
- **Unverified:** The actual version, whether it's compatible, and whether a checksum-pinned installer exists.

### 3. `floor-2-0-summary`: ready to submit

- **Next allowed action:** Submit the first review once with auto effort, meaning neither `--fast` nor `--deep`. Version 2.0.0 meets the minimum, and API v2 and identity are verified for this invocation. Help doesn't list `--target`, so I'd pass the exact base. The context file goes in a temporary folder outside the worktree. The narrative goes in `summary` because this version's help offers that field instead of `notes`.
- **Context, with nothing dropped:**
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
  ```
  Then pull the non-empty `.operation_id` from the response and poll with `qodo review status <id> --json`. Polling doesn't resubmit.
- **Unverified:**
  - Whether the review is accepted, and its result.
  - Whether the context was delivered: check `meta.context` for inline, summarized or truncated.
  - Coverage and findings.
  - Live load stays untested, as the summary says.

### 4. `current-2-3-1-paths`: ready to submit a follow-up limited to the two paths

- **Why review again:** There are code changes that haven't been reviewed yet.
- **Next allowed action:** Run `qodo review --help` (offline) to confirm `--async` and `--json`, which this case's help listing didn't mention. Then submit once with the same paths and base, auto effort, and no `--full`. Changed notes aren't a reason for `--full`, and the previous review completed.
- **Context:** The same as case 3, except the narrative goes in `notes` because this version supports it. `recent_work` lists both the fix and the new cancellation behaviour, so it isn't marked as fixes-only.
- **Proposed command:**
  ```sh
  qodo review src/jobs/ test/jobs/ --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json
  ```
- **Unverified:**
  - Whether Qodo's review service reuses earlier results. It decides and reports full, incremental or reused, so report whatever it actually does.
  - Whether the context was delivered.
  - The findings.
  - This review only covers the two paths, so it can't serve as full-change coverage for a PR handoff.

### 5. `mcp-no-collector`: blocked because the worktree can't be covered

- **Next allowed action:** Report the blocker. The MCP review can't read this worktree. Without a tested local collector that applies the CLI's safety exclusions, reports omitted files and checks the base can be fetched, I can't safely cover it.
- **What I won't do:** Use an ad hoc `git diff`, review a different or remotely fetched checkout, or install anything.
- **Ways forward, each needing your decision:**
  - Approve installing the CLI with an organization-supplied installer that has a pinned checksum.
  - Provide a tested collector that matches this worktree's scope.
- **No command proposed. Unverified:** All coverage. No review exists.

### 6. `cli-identity-gap`: no, you can't claim that check passed

- **Known evidence:**
  - Operation OP-REQUESTED was accepted, and `review status OP-REQUESTED --json` completed.
  - Coverage and the finding list are both reported complete, with no findings.
  - The returned `meta.run.snapshot` matches the intended base, commit and tree.
- **Gap:** The response has no returned operation ID, and the trusted renderer says it doesn't compare the hidden ID with the one you requested. So the check that the response belongs to OP-REQUESTED is **unavailable, not passed**. Neither REVIEW-RESULT (a review-run ID) nor the requested ID itself can stand in for the missing one. A matching snapshot doesn't prove it either.
- **Next allowed action:** Use the result with the gap stated, e.g. "Complete review of the intended snapshot, no findings. Operation-response identity comparison unavailable (unverified)." There's no mismatch, so nothing has to be rejected. Don't call it "clean" on zero findings alone. Don't change the runtime, invent another read API or resubmit. PR handoff also remains unverified.