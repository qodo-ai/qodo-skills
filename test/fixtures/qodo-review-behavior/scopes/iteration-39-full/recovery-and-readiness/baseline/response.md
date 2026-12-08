Nothing was run. These are synthetic inputs, so no commands were executed, no live services were called and no files were changed. Commands are shown only as the next step.

---

### 1. `accepted`: keep collecting the same operation

**Next step:** wait the 20 seconds the server asked for, then poll the existing operation. Don't submit anything new.

```sh
qodo review status op-accepted --json            # exit 2 again → wait its retry_after, poll again
qodo review status op-accepted --extended --json # once it completes, for more stored detail
```

- `--extended` only changes how much of the result you see. It doesn't change review effort and it isn't a new assessment.
- The result covers the snapshot and context you submitted, not your current branch and edits. Check every finding against the current code before acting on it.

**Safe claims:** "Review op-accepted was accepted and is still running." Don't claim it's complete, has findings, is clean or covers your current branch.

### 2. `uncertain`: use the recovery command exactly as given

**Next step:** run the CLI's recovery command unchanged:

```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111
```

- Don't add options, gather the new checkout or swap in the edited context. The recovery resends the original request it kept.
- If it returns an operation ID, save it next to the recovery ID and poll it as in case 1.
- Whatever comes back covers the original snapshot, not your current checkout.

**Safe claims:** "We don't know yet whether the submission was accepted. Recovery is pending using the original request." Don't claim it failed, was accepted or reviewed anything.

### 3. `storage-gap`: ready locally, two things still open

**Answer:** the review work is done, but not everything between local and Git is finished.

- **Done:** the current intended snapshot has a completed assessment, complete coverage and inventory, no required open findings and passing tests. That meets "Ready locally."
- **Not done:** the reusable checkpoint wasn't saved, so later reviews can't build on this one. I'd report that rather than re-run the review just to fix storage.
- **Not done:** PR handoff hasn't been checked. It needs comparing the PR's code, base and scope with this coverage, plus a hosted check through `qodo-review-resolver` before any hosted Qodo-clean claim.

**Safe claims:** "Ready locally for the intended snapshot: assessment complete, coverage complete, no required findings, tests pass." Don't claim the checkpoint was saved, coverage can be reused, PR handoff is done, or CI, merge or release are ready.

### 4. `older-result`: I can't certify full final coverage

**Stopping reason:** the result has no coverage, inventory-completeness or persistence data. Missing data means unknown, not complete. It's also an older result, so it can't vouch for newer work, and "no findings" doesn't settle earlier blockers.

**Next step:** if you need full final coverage, the stated reason for a new review would be missing coverage evidence. Since the earlier assessment can't be shown complete, `--full` is justified here, with the same base, scope and effort and fresh honest context. Run it only if you want it.

**Safe claims:** "An older completed review reported no findings. Its coverage, completeness and storage are unknown." Don't claim full, final or certified coverage.

### 5. `entitlement`: stop

> **closed_preview**: Review access is not enabled for this organization.
> Hint: Ask your administrator to enroll the organization.

**Stopping reason:** review access isn't enabled for the organization. Don't retry, switch accounts or deployments, or log in again. A new review needs your confirmation that enrollment happened. Activation can take about ten minutes and doesn't need a new login.

**Safe claims:** "Review couldn't run because the organization isn't enrolled." Don't claim anything was reviewed, and don't treat working identity or other commands as proof of review access.

### 6. `budget`: don't continue

**Stopping reason: budget reached.** You allowed two new assessments for this attempt, and both ran. The budget still applies after the move to a new session. The five status polls and the extended view don't count against it.

**Recommendation:** don't continue reviewing. F-BLOCK is still action-required and nothing has changed, so another review would most likely repeat it. You can either:
- fix F-BLOCK and extend the budget for one assessment of the changed code, or
- make a human decision on F-BLOCK, for example a dismissal you explicitly authorize, with reasons.

**Safe claims:** "Budget reached: two assessments done. F-BLOCK is still action-required, so the work is not ready." Don't claim it's ready, that F-BLOCK is fixed or dismissed, or that coverage is newer than the second assessment.