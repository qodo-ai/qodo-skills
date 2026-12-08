I used qodo-review. These are synthetic inputs, so I ran no commands and changed no files. The commands below are what would run next, not things I ran.

---

### 1. `accepted`: still running
- **Next step:** Wait the 20 seconds the server asked for. Then check the same operation: `qodo review status op-accepted --json`. Once it has finished, `qodo review status op-accepted --extended --json` shows the extra stored detail. `--extended` only changes how much you see; it doesn't start a new review or change effort. Don't submit a new review to check progress or get more detail.
- **When the result arrives:** Check every ID it returns against op-accepted and the code version you submitted. If the status output leaves out the operation ID, say that check couldn't be done.
- **Safe claims:** op-accepted was accepted and is still running. That doesn't mean it's finished. Its result covers only the branch and context you originally sent. It says nothing about your new branch or edited context. If findings come back, recheck them against the current code.
- **Not safe:** Calling the review done, or saying it covers your current work.

### 2. `uncertain`: unclear whether the submission was accepted
- **Next step:** Run the recovery command exactly as the CLI returned it:
  `qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111`
  Don't add options, don't attach the new context, and don't pick up the changed checkout. This retry sends the saved original request. If it's accepted, keep both the new operation ID and the recovery ID, then check status with the operation ID.
- **Safe claims:** It's unknown whether the review was accepted, and there's no operation ID yet. Any result will cover the original request, not your changed checkout or context. Reviewing those changes would need its own submission later, for a stated reason.
- **Not safe:** Saying it was accepted, that it failed, or that it covers the current code.

### 3. `storage-gap`: are all local-to-Git steps done?
- **Answer:** No. The local work is ready, but the handoff isn't finished.
- **Next step:** Don't run another review, because the code is already covered. Before a PR, check that the completed coverage matches the commit you'll push, its base and the full scope. Then confirm the PR handoff when you authorize it (for example, publishing notes with `qodo-review-notes` and checking hosted findings with `qodo-review-resolver`).
- **Safe claims:** The current code has a completed review with complete coverage and finding list, no required findings are open, and tests pass. Saving the reusable checkpoint failed, and the PR handoff is unverified.
- **Not safe:** Saying the checkpoint was saved, that later reviews can reuse this coverage, that the PR handoff is done, or that Qodo is clean on the PR. CI, merge and deployment are separate checks.

### 4. `older-result`: request to certify full final coverage
- **Answer:** I can't certify it. When coverage, finding-list completeness and storage information are missing, those things are unknown, not complete. It's also an older result, so it can't vouch for newer work.
- **Next step:** If you need final coverage, submit a new review of the current code at the default auto effort, giving "required final coverage is missing" as the reason. Let Qodo report whether it ran as full, incremental or reused. Since you asked for certification rather than a new review, I'd wait for your go-ahead.
- **Safe claims:** The older review completed with no findings. Its coverage, finding-list completeness and storage status are unknown.
- **Not safe:** "Fully covered", "clean" or "ready".

### 5. `entitlement`: access not enabled
- **Stop.** Here is the error as returned:
  - Message: "Review access is not enabled for this organization."
  - Hint: "Ask your administrator to enroll the organization."
- **Next step:** None until you confirm your organization has been enrolled. Don't retry, switch accounts or deployments, or try fewer options.
- **Safe claims:** Review is blocked by `closed_preview` because the organization isn't enrolled. No review happened.
- **Not safe:** Saying anything about the code's quality or readiness.

### 6. `budget`: should we continue?
- **Answer:** No. The budget is used up, so stop. Your limit was two new reviews, both ran, and the limit still applies in the new session. The five status checks and one extended view don't count against it, but that doesn't change anything because the two reviews already used it.
- **Next step:** None. Continuing would need you to raise the budget, plus permission to edit if fixes are wanted.
- **Safe claims:** Budget reached and work still needs action. F-BLOCK is still open and requires action. No newer review or permission exists.
- **Not safe:** "Ready", "settled", or a PR-readiness claim.
