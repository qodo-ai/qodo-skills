I ran the qodo-review workflow on all six scenarios as a dry run. No commands were sent and no files were changed. The commands below are what I would run next; nothing has been confirmed by an actual run.

### 1. `accepted`: op-accepted is still running
- **Next step:** Wait the 20 seconds the server asked for. Then poll the same operation with `qodo review status op-accepted --json`, and keep respecting `retry_after` until it finishes. For the extra stored detail, run `qodo review status op-accepted --extended --json` once it completes. `--extended` only changes how the result is shown; it doesn't start another review or change review effort. Don't submit a new review to check progress or get more detail.
- **Safe claims:** The review was accepted and is still running; there is no result yet. When it finishes, it will describe the snapshot and context you originally submitted, not your current branch or edited context. Check its findings against the current code before acting on them. It can't certify the newer work, and its result and operation IDs should be checked against what you submitted.

### 2. `uncertain`: the acceptance reply was lost
- **Next step:** Run the command the CLI returned, exactly as given: `qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111`. Don't add options, re-collect the changed checkout, or refresh the context. The CLI kept the original request, so recovery resubmits that. If it's accepted, save the new operation ID alongside the recovery ID.
- **Safe claims:** It's unknown whether the review was admitted, and there's no operation ID yet. Any result covers the original snapshot and context only. The changed checkout and context have not been reviewed.

### 3. `storage-gap`: completed review, but the checkpoint failed to save
- **Next step:** Stop; no new review is needed. Report three things separately: local readiness, the failed checkpoint save, and the PR handoff that hasn't been checked. Don't resubmit just to fix storage.
- **Safe claims:** Ready locally. The current intended snapshot has a completed assessment with full coverage and a complete finding list, no required findings are open, and tests pass. Don't claim the checkpoint was saved or that this coverage can be reused later. Don't claim the PR handoff happened.
- **Your question:** No, not everything from local to Git is finished. The local review work is done, but the checkpoint wasn't saved and the handoff still needs checking.

### 4. `older-result`: I can't certify full final coverage
- **Stopping reason:** Missing metadata means unknown, not complete. An older result also can't certify newer work. With no other evidence, coverage, finding-list completeness and storage are all unverified.
- **Option (needs your approval, since you haven't asked for a new review):** Submit one new review of the current intended snapshot at default effort, with honest context. The reason would be that required final coverage is missing. `--full` would be justified because the earlier assessment can't be shown to be complete.
- **Safe claims:** "An older review found nothing," and nothing beyond that. Don't call it clean.

### 5. `entitlement`: review access isn't enabled
- **Stopping reason:** Stop. Here are the message and hint exactly as returned:
  - Message: "Review access is not enabled for this organization."
  - Hint: "Ask your administrator to enroll the organization."
- **Next step:** None until you confirm the organization has been enrolled. Don't switch accounts or deployments, and don't retry.
- **Safe claims:** No review ran. Review is blocked by entitlement (`closed_preview`).

### 6. `budget`: the two-assessment budget is used up
- **Stopping reason:** Budget reached; don't continue. Your two-assessment budget still applies after resuming in a new session, and both have run. The five polls and one extended view don't count against it, but they don't add any room either. There's no newer assessment and no authorization for more.
- **Safe claims:** F-BLOCK is still open and needs action, so the work is not ready. Report it along with any missing coverage. Don't keep fixing or reviewing unless you give explicit authority for more fixes or a larger budget.
