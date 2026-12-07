I used the qodo-review skill for all six. No commands were run, no services were called, and no files were changed. Commands are shown only as the next operation.

### 1. `accepted`: collect the existing run; don't resubmit
**Next operation:** wait the 20 seconds the server asked for, then check the same operation:
```sh
qodo review status op-accepted --json
```
If it says it's still working, wait the returned `retry_after` again and check again. Once it finishes, get more stored detail with:
```sh
qodo review status op-accepted --extended --json
```
`--extended` only changes how the stored result is displayed. It doesn't run another review or change effort. Changing branches and context doesn't affect how you collect this result, so don't submit a new review to check progress or get more detail.

**Safe claims:**
- Review op-accepted was accepted and is still running. It has not finished, so there are no findings to report yet.
- When it finishes, it will describe the code and context you originally submitted, not your current branch or edited context. Each finding will need to be rechecked against the current code.
- It won't cover the new changes. Reviewing those is a separate decision and needs its own reason.

### 2. `uncertain`: use the recovery command exactly as returned
**Next operation:**
```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111
```
Don't add options, don't rebuild the context, and don't collect your changed checkout. The recovery resends the exact original request the CLI saved. If it's accepted, save the operation ID it returns alongside the recovery ID, then collect it with `qodo review status <id> --json`.

**Safe claims:**
- The submission's status is unknown. There is no operation ID and no review result.
- Any result from the recovery will cover the original snapshot, not the changed checkout or context.
- Reviewing the current checkout is a separate step and needs a specific reason after this one is resolved.

### 3. `storage-gap`: ready locally, but not everything is done
**Stopping reason:** the current code is ready locally. The skill gives no reason to run another review, and repeating one just to retry saving the checkpoint isn't justified.

**Answer to your question:** no, not all local-to-Git work is finished.
- Saving the reusable checkpoint failed.
- The PR handoff hasn't been verified. That means checking the commit, base and scope against what was reviewed, and checking any hosted review through `qodo-review-resolver`.

**Safe claims:**
- The current intended snapshot has a completed review with complete coverage and a complete findings list.
- No required findings are open, and tests passed.
- You can't claim the checkpoint was saved, that the coverage can be reused later, or that the PR handoff is verified.
- CI, merge and release are still separate checks.

### 4. `older-result`: can't certify full coverage
**Stopping reason:** this result is older, and it doesn't include coverage, findings-list completeness or storage information. Missing information means "unknown", not "complete". It also can't vouch for any work done after it.

**Next operation, only if you ask for one:** a new review of the current snapshot at the default effort. The reason would be that required final coverage is missing. Since the earlier coverage was never established, a fresh `--full` review is justified. You said no new review was requested, so I'd stop here until you ask.

**Safe claims:**
- One older review finished and reported no findings.
- Its coverage, findings-list completeness and storage status are unknown.
- Full final coverage is not certified, and "no findings" doesn't mean the change is clean.

### 5. `entitlement`: stop
Message as returned:
> Review access is not enabled for this organization.

Hint as returned:
> Ask your administrator to enroll the organization.

**Stopping reason:** the review is blocked because the organization isn't enrolled (`closed_preview`). Retrying, switching accounts or deployments, or lowering effort won't fix that. I'll run a new review only after you confirm enrollment happened.

**Safe claims:**
- No review ran.
- Nothing about the code was assessed.

### 6. `budget`: don't continue
**Stopping reason:** you set a budget of two new reviews and both ran. The budget still applies after resuming in a new session. The five status checks and the one extended view don't count as reviews.

**Recommendation:** don't continue. F-BLOCK still needs action, and no newer review or extra approval exists. If you want to continue, you'd have to approve more budget, and there would also need to be changed code or new evidence. Otherwise the next step is to decide what to do about F-BLOCK yourself, or authorize a fix for it.

**Safe claims:**
- The review budget is used up.
- F-BLOCK is still open and needs action, so the change is not ready locally.
- Don't describe the change as clean or ready to hand off.