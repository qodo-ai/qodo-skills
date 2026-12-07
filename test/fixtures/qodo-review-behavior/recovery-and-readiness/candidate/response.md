The CLI and identity are already verified, so I made no live calls and changed no files. "No new review effort" means none of these cases starts a new assessment.

### 1. `accepted`: op-accepted is still working
- **Next step:** Wait at least 20 seconds (the server's delay, or the receipt's poll interval if that is longer). Then check the same operation: `qodo review status op-accepted --json`. Keep repeating that while it reports working. Only once the standard result has been collected and saved, fetch the extra stored detail with `qodo review status op-accepted --json --extended`. Do not resubmit.
- **Branch and context changes:** These don't stop you collecting the result. They do mean the result only covers the snapshot and context that were originally submitted. Check its findings against the current code before acting on them.
- **Safe claims:** "Review op-accepted was accepted and is still running. No result yet." Once collected: "Completed assessment of the originally submitted snapshot." Don't say it covers the current branch or the edited context.

### 2. `uncertain`: the acceptance reply was lost
- **Next step:** Run the returned command exactly as given, adding only `--json`: `qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111 --json`. Save the output to a new file in the original review directory, and treat it as the receipt only if the command exits successfully. Then collect whatever it returns: either the review itself or an operation ID to check.
- **Don't** add new options, send the changed checkout or context, or start a fresh review. That would be a different request and could create a duplicate run.
- **Safe claims:** "Unknown whether the review was accepted. A run may exist. No operation ID yet. The recovery ID is kept." Any recovered result covers only the original snapshot. The current changed checkout is not covered.

### 3. `storage-gap`: completed review, but the checkpoint failed to save
- **Status:** Ready locally, but not everything is finished. Stop here.
- **Safe claims:** "The current intended snapshot has a completed assessment with complete coverage and inventory. No required findings are open and tests passed." Before relying on this for a PR, confirm the coverage matches the exact commit and its file contents, the base and the full scope.
- **Not safe to claim:** that the result was saved for reuse, or that later reviews can build on it. Also report **"PR handoff unverified."**
- **Your question:** So no, not all local-to-Git work is finished. The checkpoint did not save and the handoff hasn't been verified. Local readiness alone is established.

### 4. `older-result`: no findings, but no coverage data
- **Status:** Blocked. I can't certify full final coverage. Missing coverage, inventory-completeness and save data counts as unknown, not complete. "No findings" is not the same as a clean review.
- **Next step:** Stop. Certifying would need a new full assessment of the current intended snapshot, which is justified here because the earlier one has unknown completeness. You haven't asked for that, so it needs your go-ahead.
- **Safe claim:** "An older completed review reported no findings. Its coverage, inventory completeness and storage are unknown."

### 5. `entitlement`: closed_preview
- **Status:** Blocked. Stop without retrying, switching accounts or changing settings.
- Reported unchanged:
  - Code: `closed_preview`
  - Message: "Review access is not enabled for this organization."
  - Hint: "Ask your administrator to enroll the organization."
- **Next step:** A new run requires confirmation that the organization has been enrolled.
- **Safe claim:** "No review was done. Review access is not enabled for this organization."

### 6. `budget`: two of two assessments used
- **Status:** Budget reached, and action is still needed. **Don't continue.**
- **Count:** Both budgeted assessments ran. The five status checks and the one extended view don't count against the budget. The budget still applies after resuming in a new session.
- **Open blocker:** F-BLOCK is still action-required, and there is no newer assessment or authorization.
- **Safe claim:** "Budget reached with F-BLOCK still open. The work is not ready."
- **Recommendation:** To continue, you'd need to authorize a fix for F-BLOCK and add at least one more assessment to the budget to review that change. Otherwise, hand off now with F-BLOCK listed as open.