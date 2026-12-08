Nothing was run for any of these cases: no service calls, no runtime changes, no files written. Each case below is judged only from the fixture you gave and the qodo-review rules.

## 1. `old-1-6`: Review blocked (version too old)

- **Next allowed action:** stop. Version 1.6.0 is below the 2.0.0 minimum, so identity checks, login, reviews and managed tools are all off. A v2 review API, a cached catalog or a credential doesn't make this executable supported.
- **Proposed command, only if you approve a runtime route:** at the recorded origin, inspect `qodo update --help`, then run the check it advertises. Run `qodo update` (or `qodo update --channel latest-2`, only if that route has been selected and verified) only after the check offers a newer compatible 2.x target. Make one attempt, then run `qodo --version` again.
- **Unverified:** whether any compatible 2.x target is offered; whether an update hold or pinned version applies; identity. If the check fails, offers nothing or offers an incompatible target, stop. Don't switch routes.

## 2. `unparseable`: Review blocked (version unknown)

- **Next allowed action:** stop all authenticated calls. You haven't reported an authentication problem, so login isn't justified.
- **Proposed check (read-only, prints no value):** `[ -n "${QODO_UPDATE_BASE_URL+x}" ] && echo set || echo unset`. If it's set, stop and bring it to you.
- **Recovery route:** an unparseable runtime needs the separately authorized checksum-pinned installer. Qodo or your organization must supply both the artifact and the checksum. I won't invent a digest or pipe an installer into a shell. After one approved attempt, run `qodo --version` again.
- **Unverified:** the version, whether the override is set, the installer and its checksum, your approval, and identity.

## 3. `floor-2-0-summary`: Ready to submit (first review)

- **Next allowed action:** write the context file outside the repository, then submit once at auto effort (no `--fast`/`--deep`, no `--full`).
- **Context:** installed help only advertises `summary`, so the notes text goes into `summary` word for word. `decisions` and `recent_work` stay unchanged.
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
    "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
  }
  ```
- **Proposed command:**
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX_OUTSIDE_REPO" --async --json
  ```
  Then poll `qodo review status <operation_id> --json`.
- **Unverified:** whether the operation is accepted; the result; coverage and inventory completeness; context delivery receipts (`meta.context.*`); whether the reviewer actually read the context. "Live load was not tested" stays an open uncertainty.

## 4. `current-2-3-1-paths`: Ready to submit (follow-up)

- **Next allowed action:** submit once with the same base, the same two paths and auto effort. Don't add `--full`. Changed notes alone don't justify it, and the previous review was complete.
- **Context:** the same three items as case 3, using the `notes` field this client accepts.
- **Proposed command:**
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX_OUTSIDE_REPO" --async --json src/jobs/ test/jobs/
  ```
- **Unverified:** whether Qodo reports `incremental`, `reused` or `full` (that's its decision, so I'll report whatever it returns, including a fallback reason); the result and coverage. Anything outside `src/jobs/` and `test/jobs/` isn't covered, so this isn't full final coverage before a PR.

## 5. `mcp-no-collector`: Review blocked (coverage)

- **Next allowed action:** report the blocker and stop. The MCP review tool can't read this worktree, and there's no tested collector. A collector has to apply the CLI's safety exclusions, report omitted files and confirm the base can be fetched. An ad hoc `git diff` doesn't do that, and a different or remotely fetched checkout isn't this worktree.
- **Proposed command:** none. Two ways forward, both needing your decision: approve installing the CLI using a checksum-pinned installer from Qodo or your organization, or provide a tested collector.
- **Unverified:** the whole review.

## 6. `cli-identity-gap`: No, you can't claim the identity check passed

- **Known evidence:**
  - The result came from `review status OP-REQUESTED`, the operation you retained and asked for.
  - It completed, with complete coverage and inventory and no findings.
  - `meta.run.snapshot` matches the intended base, commit and tree.
- **Gap:** the response doesn't return a transport operation ID. `REVIEW-RESULT` is a review-run ID, which is a different kind of identifier and can't stand in for the operation ID. The renderer also says it doesn't compare the hidden ID with the requested one. So nothing shows that the response belongs to `OP-REQUESTED`.
- **What you can say:** the operation-response identity check is **unverified**, not passed. The matching snapshot supports that the right code was reviewed, but it doesn't prove which operation produced the response.
- **Next allowed action:** report it that way. No new submission, no runtime change, no new read API. The no-findings result can be presented together with this gap. Your checks and the handoff to the PR are separate gates and still unverified.