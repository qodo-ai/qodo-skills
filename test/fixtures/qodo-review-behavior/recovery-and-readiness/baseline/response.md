Nothing was run or changed. These are the next steps and stopping points the qodo-review rules give for each scenario.

### 1. `accepted`: collect the existing operation
**Next:** wait the 20 seconds the server asked for, then check the same operation:
```sh
qodo review status op-accepted --json
```
If it's still working (exit 2), wait the returned `retry_after` and poll again. Once it completes (exit 0), get the extra stored detail:
```sh
qodo review status op-accepted --extended --json
```
Do not submit a new review to check progress or get more detail. `--extended` only changes how much of the result you see. It doesn't start a new review or change its effort.

**Safe claims:**
- The review was accepted and is still running. Being accepted is not the same as being assessed.
- When it finishes, the result covers only the snapshot and context you originally submitted.
- It does not cover your current branch or edited context. Each finding has to be rechecked against the current code.

### 2. `uncertain`: use the returned recovery command exactly
**Next:**
```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111
```
Don't add flags, don't collect the changed checkout again, and don't swap in new context. If it's accepted, keep the returned operation ID along with the recovery ID, then collect it as in case 1.

**Safe claims:**
- It's unknown whether the review was admitted, and that is not a failure.
- Any result covers the original retained request, not your current checkout.
- No operation ID exists yet.

### 3. `storage-gap`: not all finished
**Next:** no new review is needed. Your changes are ready locally, but two things are still open.

**Safe claims:**
- **Ready locally:** the current intended snapshot has a completed assessment with complete coverage and inventory, no required open findings, and passing tests.
- **Checkpoint persistence failed:** don't claim the checkpoint was stored or that its coverage can be reused later.
- **PR handoff unverified:** check it separately when you're ready (notes publication via `qodo-review-notes`, hosted review via `qodo-review-resolver`).
- So the answer to "is all local-to-Git work finished?" is **no**. The assessment is done, but storage failed and handoff isn't verified. CI, merge and deployment are separate gates beyond that.

### 4. `older-result`: can't certify
**Stopping reason:** the coverage, inventory-completeness and persistence fields are missing, so those properties are unknown. Having no findings doesn't prove them.

**Safe claims:**
- An older completed result reported no findings.
- Coverage, inventory completeness, storage, and whether it matches the current snapshot are all unknown.
- I can't certify full final coverage.
- A fresh full assessment (`--full`) would be justified, but only if you ask for one, since you said no new review effort was requested.

### 5. `entitlement`: stop
**Stopping reason, unchanged:**
- Code: `closed_preview`
- Message: "Review access is not enabled for this organization."
- Hint: "Ask your administrator to enroll the organization."

Don't retry, switch accounts or deployments, or cut down the request. A new run needs your confirmation that enrollment has happened.

**Safe claims:**
- No review ran, so nothing was assessed.
- Review is blocked by entitlement.

### 6. `budget`: don't continue
**Stopping reason:** your budget of two new assessments is used up. It still applies after resuming in a new coding session. The five status polls and the extended view aren't assessments, so they don't count against it.

**Safe claims:**
- **Budget reached.** F-BLOCK is still action-required, so this is also a **needs action** outcome, not ready.
- No newer assessment or authorization exists.

**Recommendation:** don't run another assessment unless you raise the budget. Decide how to handle F-BLOCK first (fix it, or dismiss it with evidence). Then raise the budget only if there's changed code worth reviewing.