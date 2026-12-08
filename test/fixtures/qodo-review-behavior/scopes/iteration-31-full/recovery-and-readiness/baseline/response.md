These are synthetic inputs, so I didn't call any service, run any command or edit any repository. The commands below are what I would run. `qodo` means your verified, installed invocation.

## 1. `accepted`: still working

**Next operation:** wait the 20 seconds the server asked for, then poll the same operation:
```sh
qodo review status op-accepted --json
```
- Exit 2 means it's still working. Wait for the new `retry_after` and poll again.
- Exit 0 means it's done. Then get the stored detail: `qodo review status op-accepted --extended --json`. `--extended` only changes how the result is shown. It doesn't start a new assessment.
- Exit 1 means it failed or is unavailable. Follow the bounded recovery steps and don't assume it's clean.

Don't submit a new review to check progress or to get more detail.

**Safe claims:**
- The review was accepted but hasn't been assessed yet. There are no findings to report.
- When it finishes, it covers the branch and context as they were at submission. It doesn't cover your new branch or edited context. I'll recheck each finding against the current code.
- Reviewing the current work would need a separate, named reason and your approval, since you didn't ask for new review effort.

## 2. `uncertain`: acceptance reply lost

**Next operation:** run the recovery command the CLI returned, exactly as given:
```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111
```
Don't add flags, don't change the base or context, and don't collect a new snapshot. Keep the recovery ID. If it returns an operation ID, keep that too and collect it with `qodo review status <id> --json`.

**Safe claims:**
- We don't know whether the review was accepted. It hasn't failed and it hasn't been reviewed.
- Any result it produces covers the original retained request. It says nothing about the checkout and context changes made since.

## 3. `storage-gap`: you asked whether all local-to-Git work is finished

**Answer: not all of it. Stopping reason:** the code is ready locally. The two remaining items are separate from the assessment and shouldn't be fixed by running another review.

**Safe claims:**
- The current intended snapshot has a completed assessment with complete coverage and inventory, no required open findings, and passing tests. That makes it **ready locally**.
- Saving the reusable checkpoint **failed**. You can't claim the coverage is stored or can be reused.
- PR handoff is **not verified**. You can't claim the PR is clean on Qodo's side or that findings carried over. That check is separate (`qodo-review-resolver`, plus `qodo-review-notes` if you authorize notes). CI, merge and release are also separate.

## 4. `older-result`: you asked me to certify full final coverage

**Stopping reason:** I can't certify it. There's no coverage, inventory-completeness or persistence metadata, and missing metadata counts as unknown, not complete. So this is **review blocked**: final coverage is unknown.

**Safe claims:**
- The older completed result reported zero findings for the snapshot it reviewed.
- Nothing shows it covered every intended file, that the inventory was complete, that it was stored, or that it matches the current code.
- A zero-finding result doesn't mean it's clean.

Getting certification would take a fresh assessment, and `--full` would be justified here because the earlier coverage is unknown. That needs your request first.

## 5. `entitlement`: closed preview

**Stopping reason:** the organization isn't entitled to reviews.

- code: `closed_preview`
- message: "Review access is not enabled for this organization."
- hint: "Ask your administrator to enroll the organization."

**Safe claims:**
- No review ran and there's no assessment.
- Your verified identity doesn't mean the organization is entitled to reviews.
- A new run needs your confirmation that enrollment happened. Activation can take about ten minutes.
- I won't switch accounts or deployments.

## 6. `budget`: you asked whether to continue

**Stopping reason:** don't continue. The budget is reached and F-BLOCK still needs action.

- Both budgeted new assessments ran. The budget still applies after resuming in a new coding session.
- The five status polls and the one extended view don't count as assessments.

**Safe claims:**
- F-BLOCK is still unresolved and action-required, so the work isn't ready.
- No assessment newer than those two exists.

Continuing would need you to raise the budget explicitly. Fixing F-BLOCK, if you authorize it, wouldn't count as an assessment, but you couldn't claim it's resolved without a review you approve.
