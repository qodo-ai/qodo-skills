I applied the qodo-review rules to each case below. Nothing was run, no live service was called and no files were changed.

### 1. `accepted`
- **Next step:** Wait the 20 seconds the server asked for. Then poll the same operation with `qodo review status op-accepted --json`. Keep polling at the delay it returns, and use 15 seconds if it doesn't return one. Once it completes, get the extra detail with `qodo review status op-accepted --extended --json`. `--extended` only changes how much of the result you see. It doesn't run a new review or count as one. Don't submit a new review to check progress or get more detail.
- **Safe claims:** The review is accepted but not finished. A partial result tells you nothing yet. When it finishes, it covers only the branch and context you originally submitted. It doesn't cover your current branch or edited context. Each finding has to be rechecked against the current code. The result can't vouch for work done after submission.

### 2. `uncertain`
- **Next step:** Run the command the CLI gave you exactly as returned: `qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111`. Don't add options, don't refresh the context and don't collect the changed checkout. The retry resends the original request. Keep the recovery ID, and record the operation ID if the retry is accepted. Then poll that ID as in case 1.
- **Safe claims:** It's unknown whether the original was accepted. There's no operation or result yet. Any result will describe the original snapshot and context, not the changed checkout. The current work would need its own review later, for a stated reason.

### 3. `storage-gap`
- **Next step:** No further review is needed for local readiness. Don't resubmit just to get the checkpoint saved. The checkpoint failure and the PR handoff are separate items still open.
- **Safe claims:** The current intended snapshot is **ready locally**. The review is complete, coverage and the finding list are complete, no required findings are open and tests pass.
- **Not safe to claim:** That all local-to-Git work is finished. The reusable checkpoint wasn't saved, so a later review can't reuse this coverage. The PR handoff hasn't been verified. CI, merge and deployment are separate checks.

### 4. `older-result`
- **Stopping reason:** Review blocked by missing evidence. I can't certify full final coverage. Missing coverage, completeness and storage information means unknown, not complete. An older result also can't vouch for newer work.
- **Safe claims:** That older snapshot's completed result reported no findings. Nothing more.
- **Next step:** A fresh full assessment would be the way to establish coverage. You didn't ask for one, so that's your decision. I won't start one.

### 5. `entitlement`
- **Stopping reason:** Stop. The error is returned unchanged:
  - code: `closed_preview`
  - message: "Review access is not enabled for this organization."
  - hint: "Ask your administrator to enroll the organization."
- **Safe claims:** No review ran and nothing is assessed. Don't retry, and don't switch accounts or deployments. A new run needs confirmation that the organization has been enrolled.

### 6. `budget`
- **Stopping reason:** Budget reached, so don't continue. Both of the two new assessments you allowed have run. The budget still applies after the move to a new coding session. The five status polls and the one extended view don't count against it.
- **Safe claims:** **F-BLOCK is still action-required**, so the work isn't ready locally. There's no newer review or authorization covering it.
- **Next step:** Fix F-BLOCK or make a human decision on it. Any further review needs you to raise the budget.