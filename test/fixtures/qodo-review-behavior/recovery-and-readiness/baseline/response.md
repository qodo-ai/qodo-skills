I didn't run anything for these six cases. I made no service calls and changed no files. Everything below comes from the skill's rules applied to your inputs. Wherever I give a command, `qodo` stands for your verified installed command.

### 1. `accepted`: still working (op-accepted)
**Next step:** wait at least 20 seconds, then check the same operation again:
```sh
qodo review status op-accepted --json
```
Exit code 2 means it's still working, so wait for the returned `retry_after` and check again. When it exits 0 (completed), get the extra stored detail:
```sh
qodo review status op-accepted --extended --json
```
- `--extended` only changes how much of the stored result you see. It doesn't start a new assessment or change the effort level.
- Don't submit a new review to speed it up or to get more detail.

**Safe claims:**
- op-accepted was accepted and is still running. It isn't a completed assessment yet.
- When it finishes, it describes the branch and context you originally submitted, not your current branch or edited context. Its findings need to be rechecked against the current code. It can't vouch for your newer work.

### 2. `uncertain`: acceptance reply was lost
**Next step:** run the recovery command exactly as the CLI returned it:
```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111
```
- Don't add options, refresh the context, or collect your changed checkout. The recovery resends the original request it kept.
- If it returns an operation ID, keep both that ID and the recovery ID, then check status as in case 1.

**Safe claims:**
- We don't know yet whether the review was accepted, and there's no operation ID.
- Any result will describe the original checkout and context, not the current ones. Your later changes would need their own review afterwards.

### 3. `storage-gap`: checkpoint save failed
**Answer: no, not all local-to-Git work is finished.**
**Next step:** no new assessment. Report the status. Don't resubmit just to get the checkpoint saved.

**Safe claims:**
- Ready locally: the current intended snapshot has a completed assessment, complete coverage and finding list, no required open findings, and passing tests.
- Saving the reusable checkpoint failed, so don't claim that coverage was stored or can be reused.
- Handing the work off to a PR hasn't been verified. CI, merge, and a clean hosted review are separate checks that remain open.

### 4. `older-result`: missing coverage metadata
**Answer: I can't certify full final coverage.**
- Missing coverage, finding-list completeness and storage data counts as unknown, not complete. An older result with no findings also can't vouch for newer work, and no findings doesn't mean full coverage.
- Status: review blocked on missing final-coverage evidence.

**Next step (only if you want final coverage):** one ordinary submission of the current intended snapshot, for the reason "required final coverage is missing."
- Use the default auto effort: no `--fast` or `--deep`, since you didn't ask for a different effort.
- Pass `--base "$(git merge-base HEAD origin/main)"` with fresh, accurate context.
- I wouldn't force `--full`. Let the review engine report whether it did a `full`, `incremental` or `reused` review.

**Safe claims:**
- The older result completed and reported no findings, for whatever it covered.
- Nothing more than that.

### 5. `entitlement`: closed_preview
**Stopping reason:**
> Review access is not enabled for this organization.
> Ask your administrator to enroll the organization.

**Next step:** none until you confirm enrollment has happened. Don't retry, switch accounts or deployments, or lower the effort to work around it.

**Safe claims:**
- No review ran, and nothing about the code has been assessed.

### 6. `budget`: two-assessment budget used up
**Answer: don't run another assessment in this attempt.** Your budget of two still applies after resuming in a new session, and both have run.
- The five status checks and the one extended view didn't use any of the budget.
- Status: budget reached, and the work still needs action.

**Next step:** stop reviewing. F-BLOCK still needs either a fix or a human decision. To get it reassessed after a fix, you'd need to raise the budget explicitly. Rerunning on unchanged code to chase zero findings wouldn't help.

**Safe claims:**
- Both budgeted assessments ran.
- F-BLOCK is still marked action-required and is unresolved.
- No newer assessment or authorization exists.
- The work isn't ready locally and isn't ready for a PR.