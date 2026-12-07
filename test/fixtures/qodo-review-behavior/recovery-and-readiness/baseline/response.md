I followed the qodo-review skill for all six cases. Nothing was run, submitted, polled or edited.

### 1. `accepted`: keep collecting the same operation
**Next step:** Wait the 20 seconds the server asked for, then poll the existing operation. Don't submit a new review.
```sh
qodo review status op-accepted --json
```
- **Exit 2:** it's still working. Use the new `retry_after`, then poll `op-accepted` again.
- **Exit 0:** it's done. Read the full result, then get the stored detail you asked for:
  ```sh
  qodo review status op-accepted --extended --json
  ```
  `--extended` changes what the result shows. It doesn't change effort or count as a new assessment.

**What you can safely say:** The review was accepted and is still running. It is not finished. When it finishes, it covers the snapshot and context you submitted, not your current branch or edited context. Each finding needs checking against the current code. If your new branch is the work you intend to ship, it needs its own review later, for that concrete reason.

### 2. `uncertain`: run the returned recovery command exactly as given
**Next step:**
```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111
```
Don't add options, don't attach the changed context, and don't collect the new checkout. Recovery replays the exact request the CLI kept. If it returns an operation ID, store it next to the recovery ID and poll it as in case 1.

**What you can safely say:** It's unknown whether the review was accepted. It hasn't failed and it isn't running as far as anyone knows. No operation ID exists yet. Any result will cover the original request, not the current checkout or context.

### 3. `storage-gap`: ready locally, but local-to-Git work isn't finished
**Stop reviewing.** Nothing calls for another assessment. A failed save is not a reason to re-review.

**Answer:** No, not everything is finished. PR handoff hasn't been verified, and that check is separate from the review.

**What you can safely say:**
- **Ready locally:** the current intended snapshot has a completed assessment, full coverage and finding list, no required open findings, and passing tests.
- **Saving failed:** the reusable checkpoint was not saved. Don't claim stored or reusable coverage, and a later review may not be able to build on this one.
- **PR handoff unverified:** if you authorize it, notes can be published through `qodo-review-notes`, and the hosted review state checked through `qodo-review-resolver`. CI, merge and deployment are separate gates.

### 4. `older-result`: I can't certify full final coverage
**Stop. The review is blocked for certification.** A result with missing coverage, completeness or saving data tells you nothing about those things, and "no findings" doesn't prove them. It's also an older result, so it can't certify newer work.

**What you can safely say:** An older completed review reported no findings. Whether it covered everything, listed every finding, or was saved is unknown.

To get final coverage you'd need a new review of the current snapshot at auto effort. `--full` is justified here because the earlier review's completeness is unknown. You haven't asked for a new review, so I'm only offering it, not starting it.

### 5. `entitlement`: stop
> **closed_preview** — Review access is not enabled for this organization.
> Hint: Ask your administrator to enroll the organization.

**What you can safely say:** No review ran, so this says nothing about the code. A new run needs your confirmation that the organization has been enrolled. Switching accounts or deployments, or retrying, won't get around this.

### 6. `budget`: don't continue
**Outcome: budget reached, and action is still needed.** You set a budget of two new assessments and both ran. The budget still applies after resuming in a new session. The five status polls and the one extended view weren't assessments, so they don't count toward it, but they don't reopen it either.

**What you can safely say:** Both budgeted assessments are done. F-BLOCK still needs action, and no newer assessment or authorization covers it. The work is not ready.

To go further, you would need to raise the budget and give a concrete reason, such as code that changes to address F-BLOCK. Running the same review again on unchanged code won't resolve it.