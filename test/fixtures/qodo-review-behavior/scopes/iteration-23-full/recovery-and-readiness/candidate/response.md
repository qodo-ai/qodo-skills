I worked through all six cases with the qodo-review skill's rules. These are plans only: I didn't run any commands, contact any services or change any files.

### 1. `accepted`: op-accepted is still running
- **Next step:** Wait the 20 seconds the server asked for. Then poll the same operation with `qodo review status op-accepted --json`. Exit code `2` means it's still working: honour the new `retry_after` and poll again. Exit code `0` means it's finished. After that, run `qodo review status op-accepted --extended --json` to get the extra stored detail. `--extended` only changes how the result is displayed; it doesn't start a new review or change the effort level.
- **Don't:** Submit a new review to check progress or get more detail, or replace this run because you switched branches or edited the context.
- **Safe claims:** The operation was accepted and is still running, so there's no assessment yet. Once it finishes, the result covers only what was originally submitted: the old branch, snapshot and context. It doesn't cover your current branch or edits, so check its findings against your current code. Reviewing the current work needs a separate, named reason, and that would be a new submission.

### 2. `uncertain`: the acceptance reply was lost
- **Next step:** Run exactly the recovery command the CLI returned: `qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111`. It replays the original request the CLI kept. Don't add options, don't attach the new context, and don't collect your changed checkout. If it returns an operation ID, save it alongside the recovery ID and poll that ID.
- **Safe claims:** It's unknown whether the review was accepted. There's no operation ID and no result yet. Even after recovery, the result covers the original snapshot and context, not your changed checkout. You can't say the review failed, and you can't say it ran.

### 3. `storage-gap`: the checkpoint didn't save
- **Next step:** Stop and report. No new assessment is needed, because nothing in the code calls for one. The local work is ready, but saving the checkpoint and the handoff to the PR are both still open.
- **Safe claims:** The current snapshot has a completed assessment with complete coverage and inventory. No required findings are open and the tests pass, so it's ready locally. You can't claim the reusable checkpoint was saved: the result warns that the save failed. You also can't claim the handoff to the PR or Git is done, because it hasn't been verified.
- **Your question:** No, the local-to-Git work isn't finished. Before opening or updating a PR, the PR-readiness checks still apply: reconcile against the code, the base and the full scope. Publishing review notes and verifying the hosted review are separate steps that each need your approval.

### 4. `older-result`: you asked me to certify full final coverage
- **Next step:** I can't certify full final coverage. Missing coverage, inventory-completeness and persistence fields mean those things are unknown, not that they're complete. An older result also can't certify newer work. Running a fresh full assessment would need your request; I wouldn't submit one on my own.
- **Safe claims:** An older review finished and reported no findings. Its coverage, whether its finding list is complete, and whether it was saved are all unknown. "No findings" here doesn't settle earlier blockers or show the review was clean.

### 5. `entitlement`: closed_preview
- **Next step:** Stop. Don't retry, switch accounts or deployments, or cut back the context.
  - Message: "Review access is not enabled for this organization."
  - Hint: "Ask your administrator to enroll the organization."
- **Safe claims:** No review ran, because the organization isn't enrolled. A new run needs your confirmation that enrollment has happened.

### 6. `budget`: two new assessments allowed, two used
- **Next step:** Stop; don't continue. Your budget was two new assessments, both ran, and the budget still applies after resuming in a new coding session. The five status polls and one extended view don't count against it.
- **Safe claims:** The budget is used up. F-BLOCK is still action-required, so the outcome is "budget reached, needs action", not ready. There's no newer assessment and no authorization for fixes or more reviews. Continuing needs a decision from you: raise the budget, authorize fixing F-BLOCK, or make a call on it yourself.