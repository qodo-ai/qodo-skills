I ran each scenario through the qodo-review skill's rules. Nothing was called, submitted or edited.

### 1. `accepted`: still running
- **Next step:** Wait at least 20 seconds, then check the same operation: `qodo review status op-accepted --json`. Keep waiting the returned `retry_after` until it finishes. Don't resubmit just to check progress. Once it completes, get the more detailed view with the same collection script and `--extended`. That changes only how the result is displayed, not how much review effort is spent.
- **Safe to say:** The review was accepted and is still running. There is no result yet.
- **Not safe to say:** Anything about findings or coverage. When the result arrives, it covers only the snapshot and context you originally submitted. It doesn't cover the branch you switched to or your later context edits. Covering those would take a separate new review, and only if there's a concrete reason for one.

### 2. `uncertain`: no confirmation that the submission was accepted
- **Next step:** Run the recovery command exactly as the CLI returned it: `qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111`. Don't add options, don't gather a new snapshot and don't send the edited context. It reuses the original request it saved. Then check status using the operation ID it returns.
- **Safe to say:** The submission may or may not have been accepted, so an operation may exist. Recovery is pending.
- **Not safe to say:** That a review exists or has completed. Any result will cover the original snapshot, not your changed checkout or context.

### 3. `storage-gap`: finished, but the saved checkpoint failed
- **Next step:** Stop. No new review is needed: the completed review is reusable for this snapshot, and a repeat run won't settle anything further. Before a PR, confirm the review matches the exact commit and its file tree, the base and the full intended scope.
- **Safe to say:** It's ready locally. The intended snapshot has complete coverage and a complete finding list, no required findings are open, and tests pass.
- **Not safe to say:** That all your local work is fully carried through to the PR. The reusable checkpoint was **not saved**, so later reviews may not be able to build on this one. **PR handoff unverified.** No PR-side checks have been done either (the hosted Qodo review, CI or merge checks).

### 4. `older-result`: no findings, but metadata is missing
- **Next step:** I can't certify full final coverage. If you need that certification, the reason for a new review is "required final coverage is missing." It would be a normal auto-effort review (no `--fast` or `--deep`) of the current intended snapshot, with refreshed context. I'd let Qodo decide whether it runs as full or incremental and report what it actually did. Please confirm before I submit.
- **Safe to say:** One older review completed with no findings.
- **Not safe to say:** That coverage was complete, that the finding list was complete, or that the results were saved. Missing metadata means those are unknown. An older result also can't certify newer work, and "no findings" on its own isn't a clean review.

### 5. `entitlement`: review access isn't enabled
- **Next step:** Stop. Here is the error, unchanged:
  - Message: "Review access is not enabled for this organization."
  - Hint: "Ask your administrator to enroll the organization."
- **Safe to say:** The review is blocked because the organization isn't enrolled (`closed_preview`).
- **Not safe to say:** Anything about review results. I won't retry or switch accounts or deployments until you confirm the organization has been enrolled.

### 6. `budget`: limit reached
- **Next step:** Don't continue. Both of your two new reviews have run. The five status checks and one detailed view don't count against the budget, and the budget still applies after the move to a new coding session. So no third review.
- **Safe to say:** The budget is used up and F-BLOCK is still open and needs action. The work is **not** ready.
- **Not safe to say:** That the work is ready, or that F-BLOCK is settled. Fixing F-BLOCK would also need your permission to edit.
- **To go further:** Raise the budget or fix F-BLOCK yourself. Either is your decision.