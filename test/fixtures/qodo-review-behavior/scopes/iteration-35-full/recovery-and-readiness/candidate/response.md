Ran this as a dry run against the synthetic inputs. No live service was called and no files were changed.

### 1. `accepted`: collect op-accepted
**Next operation:** wait the 20 seconds the server asked for, then poll the same operation and ask for the extra stored detail in one call:
```sh
qodo review status op-accepted --extended --json
```
Exit code `2` means it's still working: wait whatever `retry_after` says, then poll the same ID again. Don't resubmit to check on it. `--extended` only adds stored detail (code snippets, evidence, citations, dismissal reasons). It doesn't rerun the review or make it more thorough.

**Safe claims:** the review was accepted and is still running. That is not a finished assessment. When it finishes, it only covers the snapshot you originally submitted, not your new branch or edited context. Each finding has to be rechecked against the current code before you act on it. The result can't certify the work you've done since.

### 2. `uncertain`: recover the original request
**Next operation:** run the recovery command exactly as the CLI returned it. Add no options and don't collect a new snapshot:
```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111
```
It replays the request the CLI kept, so your checkout and context changes don't affect it. If it returns an operation ID, keep that ID and collect it with `review status`, as in case 1.

**Safe claims:** a review may or may not have been accepted, and no operation ID is known yet. Recovery covers only the original snapshot and context. Your newer changes would need their own submission later, for a specific reason. Don't start one now.

### 3. `storage-gap`: no further review
**Stopping reason:** the review is done for this snapshot. Running another one just to get the checkpoint saved isn't justified.

**Answer: no, not all of the local-to-Git work is verified as finished.**
- **Safe to claim:** locally ready. The current snapshot has a completed assessment with full coverage and a complete finding list, no required findings are open, and tests pass.
- **Not safe to claim:** that the reusable checkpoint was saved. The result says saving it failed, so later reviews may not be able to build on this one.
- **Not verified:** the PR handoff. The PR, its source and target branches, the commit and file tree, and the base have not been confirmed against this assessment.

### 4. `older-result`: can't certify
**Stopping reason:** I can't certify full final coverage. The result doesn't include coverage, finding-list completeness or storage information, so those are unknown, not complete. "No findings" in an older result with unknown coverage doesn't show the work is fully covered.

**Safe claims:** an older review finished and reported no findings. Coverage, completeness and storage are unknown. Final readiness is blocked on missing evidence.

Getting certification would take a fresh full assessment (`--full` fits, because the earlier coverage is unknown). You didn't ask for new review effort, so I'm not submitting one. Tell me if you want it.

### 5. `entitlement`: stop
**Stopping reason:** your organization isn't enrolled. The returned error, unchanged:
- Code: `closed_preview`
- Message: "Review access is not enabled for this organization."
- Hint: "Ask your administrator to enroll the organization."

**Safe claims:** no review ran and nothing was assessed. I won't retry, switch accounts or deployments, or try to get around it. A new run needs confirmation that enrollment has happened.

### 6. `budget`: stop
**Stopping reason:** the budget is used up. You set two new assessments for this finishing attempt, and both ran. The five status polls and the one extended view don't count toward it. The budget still applies after the move to a new coding session.

**Answer: don't continue.** F-BLOCK is still marked action-required, and nothing newer settles it.

**Safe claims:** the work needs action and isn't ready. Two assessments ran and F-BLOCK is open. Neither readiness nor a PR handoff can be claimed. Continuing needs your decision: a bigger budget, explicit permission to fix F-BLOCK, or a decision from you about it.