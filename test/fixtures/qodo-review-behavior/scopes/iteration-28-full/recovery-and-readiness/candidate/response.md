I worked through all six cases using the qodo-review rules. I didn't run any commands, call any services or change any files. Where a command appears below, it's the operation that comes next, not something I ran.

## 1. `accepted`: the review is still running

**Next operation:** wait at least the 20 seconds the server asked for, then poll the same operation. When it finishes, get the stored detail from that same operation:
```sh
qodo review status op-accepted --json            # repeat while exit code is 2, honoring retry_after
qodo review status op-accepted --extended --json # after completion, for more retained detail
```
Don't submit a new review to check progress or get more detail. `--extended` only changes how the result is shown; it doesn't run a new review or change review effort. Polls and retrievals don't use up review budget.

**Claims you can safely make:**
- op-accepted was accepted and is still working. That's not a completed assessment.
- When it completes, it covers the branch and context as they were at submission. It doesn't cover your current branch or edited context.
- Each finding has to be rechecked against the current code. Your changes since submission need their own assessment before a handoff.
- If the result doesn't return an operation ID, say the identity check wasn't available. Don't present it as verified.

## 2. `uncertain`: the acceptance reply was lost

**Next operation:** run the exact recovery command the CLI returned, unchanged:
```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111
```
Don't add options, refresh the context, or re-collect the changed checkout. Keep both the recovery ID and any operation ID it returns, then poll that operation ID with `review status`.

**Claims you can safely make:**
- We don't yet know whether the review was accepted, and there's no operation ID yet.
- If it is accepted, it reviews the original saved request, not the current checkout or context.
- The current changes are unreviewed until a separate assessment covers them.

## 3. `storage-gap`: local work is ready, but not all local-to-Git work is finished

**Stopping reason:** the code is ready locally. No new review is needed: nothing changed, coverage is complete, and nothing is required is open. Rerunning only to save the checkpoint would pay for an assessment of unchanged code.

**Claims you can safely make:**
- **Ready locally:** the current intended snapshot has a completed assessment, complete coverage and finding inventory, no required open findings, and passing tests.
- **Checkpoint storage failed:** don't claim the checkpoint was saved or that later reviews can reuse it.
- **PR handoff isn't verified:** this is the part that isn't finished. Before handing off, check that the reviewed commit and its tree match the base and full scope. If you authorize it, publish notes with `qodo-review-notes`. Check the hosted review separately with `qodo-review-resolver` before saying the PR is Qodo-clean.
- CI, merge and release are separate checks and haven't happened.

## 4. `older-result`: I can't certify full final coverage

**Stopping reason:** review blocked on missing evidence.

**Claims you can safely make:**
- An older completed result reported no findings.
- Coverage, inventory completeness and persistence are **unknown**. Missing metadata isn't proof they're complete. Zero findings alone doesn't make it clean.
- An older result can't certify newer work unless it's shown to match the current snapshot.

**Next operation, if you want certification:** missing final coverage is a valid reason for a fresh assessment, using the default auto effort with the current base, scope and refreshed context. You didn't ask for new review effort, so this needs your go-ahead.

## 5. `entitlement`: stop

**Stopping reason:** the organization isn't entitled to reviews. The CLI returned this:

> **closed_preview**: Review access is not enabled for this organization.
> Hint: Ask your administrator to enroll the organization.

Don't retry, switch accounts or deployments, or lower effort. **Claims you can safely make:** no review ran and nothing was assessed. A new run needs your confirmation that enrollment has happened.

## 6. `budget`: don't continue

**Stopping reason:** the budget is used up. Both assessments in your budget of two have run. Starting a new session doesn't reset the budget. The five polls and one extended view don't count against it, but they don't add any allowance either.

**Claims you can safely make:**
- F-BLOCK is still action-required, so the work isn't ready locally.
- No newer assessment exists and you haven't authorized another, so I shouldn't submit again or keep fixing.

To go further, you'd need to raise the budget or decide how to handle F-BLOCK, for example by authorizing a fix and one more review.
