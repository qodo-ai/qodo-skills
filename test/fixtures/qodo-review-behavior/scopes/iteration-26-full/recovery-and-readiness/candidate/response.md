I used qodo-review and treated these as six separate synthetic outcomes. I ran no commands and changed no files.

### 1. `accepted`: op-accepted is still working
- **Next step:** Wait the 20 seconds the server asked for, then poll the same operation with `qodo review status op-accepted --json`. If it's still working, wait for each new `retry_after` and poll again. Once it completes, get the extra stored detail with `qodo review status op-accepted --extended --json`. `--extended` only changes how the result is shown, not the review effort. Don't submit a new review just to check progress or get more detail.
- **What you can claim:** The operation was accepted and is still running. That is not a finished assessment. When it finishes, the result covers the snapshot and context you originally submitted. It does not cover the new branch or the edited context. Findings will need to be rechecked against the current code, and the result can't vouch for the newer work. Confirm that the returned operation ID and snapshot match what you submitted. If the CLI doesn't return them, say that check couldn't be done.

### 2. `uncertain`: the acceptance reply was lost
- **Next step:** Run exactly the recovery command the CLI returned:
  `qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111`
  Don't add options, don't collect a new snapshot and don't swap in the changed checkout or context. Keep the recovery ID. If the recovery returns an operation ID, keep that as well and collect it with `review status`.
- **What you can claim:** We don't know yet whether the review was accepted. There is no operation and no result. If recovery works, the result covers the original request only, not the current checkout or context.

### 3. `storage-gap`: the checkpoint failed to save
- **Next step:** Stop. Don't run another review; nothing in the code has changed that needs one. What's left is handing off to Git and the PR, which is a separate step.
- **What you can claim:** **Ready locally.** The current intended snapshot has a completed assessment with complete coverage and inventory, no required open findings, and passing tests.
- **What you can't claim:** That the reusable checkpoint was saved (it failed), or that later reviews can reuse this coverage. A future review may have to fall back to fuller coverage.
- **Your question:** No, not all local-to-Git work is finished. The PR handoff hasn't been verified, and the commit you push has to match the reviewed snapshot, base and scope. Hosted review, CI and merge are separate checks after that.

### 4. `older-result`: you asked me to certify full final coverage
- **Stopping reason:** I can't certify it. Missing coverage, inventory-completeness and persistence metadata mean those properties are unknown, not complete. An older result also can't vouch for newer work. Outcome: **review blocked** for final coverage.
- **Next step, if you approve it:** A new submission of the current intended snapshot at the default auto effort, with refreshed context. The reason would be missing required final coverage. Let the Engine report whether it ran full, incremental or reused.
- **What you can claim:** The older run completed and reported no findings, for whatever it covered. Zero findings with unknown coverage doesn't mean the change is clean.

### 5. `entitlement`: `closed_preview`
- **Stopping reason:** The review was blocked by entitlement. Here are the message and hint as returned:
  - Message: "Review access is not enabled for this organization."
  - Hint: "Ask your administrator to enroll the organization."
- **Next step:** None until you confirm the organization has been enrolled. No retry, no switching accounts or deployments, and no lowering the effort to get around it.
- **What you can claim:** No assessment took place. There are no findings and no coverage.

### 6. `budget`: two of two assessments used
- **Stopping reason:** **Budget reached.** Both of the two new assessments you allowed have run. The budget carries over into the new coding session. The five status polls and the one extended view don't count against it.
- **Should you continue?** No. Don't run another assessment or keep fixing within this attempt. F-BLOCK is still action-required and nothing newer authorizes more work. To continue, you'd have to raise the budget or authorize a fix and then a follow-up review.
- **What you can claim:** The attempt ended with F-BLOCK unresolved, so the change is not ready locally or for a PR.
