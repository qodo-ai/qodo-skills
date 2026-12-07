Nothing was run and no files were touched. Each case below follows the qodo-review rules.

### 1. `accepted`: op-accepted is still running
- **Next step:** wait the 20 seconds the server asked for, then check the same operation with `qodo review status op-accepted --json`. Keep polling while it returns exit 2, waiting each time for its `retry_after`. Once it completes (exit 0), run `qodo review status op-accepted --extended --json` to get the extra stored detail. `--extended` only changes how the result is shown. It doesn't start another review or change the effort.
- **Don't** submit a new review to check progress or get more detail. Switching branches and editing the context doesn't change the operation you're collecting.
- **Claims you can make:** op-accepted was accepted and is still running. That's all. Accepted is not the same as assessed. When it finishes, the result covers the snapshot and context you submitted, not your current branch or edited context. Check its findings against the current code, and treat your later changes as unreviewed.

### 2. `uncertain`: the acceptance reply was lost
- **Next step:** run the recovery command the CLI gave you, exactly as returned:
  `qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111`
  Don't add any options, don't collect a new snapshot, and don't swap in the edited context. Recovery resends the original request the CLI kept. If it returns an operation ID, save it alongside the recovery ID and poll that ID.
- **Claims you can make:** you don't yet know whether a review was accepted, and you have no operation ID. Any result you get covers the original checkout and context, not the changed ones. Your newer changes need their own review later, and only for a concrete reason.

### 3. `storage-gap`: the checkpoint failed to save
- **Stopping point:** **Ready locally**, with two separate gaps still open.
- **Claims you can make:** the current intended snapshot has a completed assessment with complete coverage and a complete finding inventory, no required findings are open, and the relevant tests passed.
- **Claims you can't make:** that the reusable checkpoint was saved (the result says it failed), or that later reviews can reuse this coverage. You also can't say the PR handoff is done, because it hasn't been verified.
- **Your question:** no, not all of the local-to-Git work is finished. The local review work is done. The checkpoint save and the PR handoff are still open, and you'd check the handoff separately (for example, with `qodo-review-resolver` for a hosted review). CI, merge and deployment are separate gates as well.

### 4. `older-result`: you asked me to certify full final coverage
- **Stopping point:** **Review blocked.** I can't certify it.
- **Why:** the result doesn't say whether coverage or the inventory is complete, or whether anything was saved, so all three are unknown. "No findings" doesn't show they're complete. It's also an older result, so it may not match the current snapshot.
- **Claims you can make:** only that an older review completed and listed no findings. Full coverage needs a completed review of the current intended snapshot that reports complete coverage and inventory. Since the previous assessment can't be shown to be complete, a `--full` review would be justified, but only if you ask for one.

### 5. `entitlement`: closed_preview
- **Stopping point:** **Review blocked.** The CLI returned:
  - message: `Review access is not enabled for this organization.`
  - hint: `Ask your administrator to enroll the organization.`
- Nothing gets retried, and I won't switch accounts or deployments. A new review needs you to confirm the organization has been enrolled.
- **Claims you can make:** no review was done. Nothing about the code's review status has changed.

### 6. `budget`: two of two assessments used
- **Stopping point:** **Budget reached.** Don't continue unless you approve more.
- **Why:** your budget of two new assessments covers this whole finishing attempt, including the resumed session, and both have run. The five status polls and the one extended view were result retrieval, so they don't count against it. But there's no budget left for a third assessment, and you haven't authorized one.
- **Claims you can make:** both budgeted assessments completed. F-BLOCK is still marked action-required, so the work isn't ready locally or for a PR.
- **Options:** fix F-BLOCK, if you've authorized fixes, without reviewing again; give a dismissal reason backed by evidence if you think it's wrong; or raise the budget, which you'd need to do before a third assessment checks the fix.