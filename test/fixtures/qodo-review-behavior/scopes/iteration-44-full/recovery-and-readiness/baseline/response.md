Scenario 6 has hit your budget. Scenarios 1 and 2 each have one allowed next command, and the other three stop. Nothing below was run.

### 1. `accepted`: wait, then poll the same operation
**Next operation:** wait the 20 seconds the server asked for, then get the result and the extra stored detail in one call (`--extended` is in your help output):
```sh
qodo review status op-accepted --extended --json
```
- Don't submit a new review to check progress or get more detail. `--extended` only changes what the result shows; it doesn't change review effort or execution.
- If the status call fails on transport, you get one more poll after the returned delay. If none is returned, wait 15 seconds.

**Claims you can make:** op-accepted was accepted and is still working. There's no assessment yet, and accepted doesn't mean completed. When it finishes, the result covers only the snapshot and context you submitted. It doesn't cover the new branch or the edited context. Whether to review that later work is a separate decision after this result is in.

### 2. `uncertain`: use the recovery command exactly as returned
**Next operation:**
```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111
```
- Run it exactly as returned. Don't add options, don't collect the changed checkout again, and don't swap in the edited context. Recovery resends the original request on purpose.
- Keep the recovery ID. If the operation is accepted, also keep the new operation ID and collect the result with `review status`.

**Claims you can make:** it's unknown whether the review was accepted. It hasn't been confirmed as failed or as running, and there's no operation ID or result. Any result will describe the original snapshot, not your current checkout.

### 3. `storage-gap`: no, not all of it is finished
**Stopping reason:** this is the answer to your question. A failed checkpoint save isn't a reason to run another review.

**Claims you can make:**
- **Ready locally:** the current intended snapshot has a completed assessment, complete coverage and inventory, no required open findings, and passing tests.
- **Checkpoint storage failed:** don't claim saved or reusable coverage. A later review may not be able to build on this one.
- **PR handoff is unverified:** don't claim the work is finished from local through to Git/PR. Before a PR, compare the intended code, base and scope with this coverage. Check the hosted review separately with `qodo-review-resolver` before saying it's Qodo-clean. CI and merge are separate checks too.

### 4. `older-result`: I can't certify it
**Stopping reason:** coverage, inventory completeness and persistence metadata are missing, and nothing else shows them. Missing metadata is unknown, not complete. An older result also can't certify newer work.

**Claims you can make:** a completed older assessment reported no findings. Nothing more. Don't call it full, final or saved coverage.

To get certification, you'd need to explicitly request a new review of the current intended snapshot. Using `--full` would be justified because the earlier coverage is unknown. You haven't requested one, so none is submitted.

### 5. `entitlement`: stop
**Stopping reason:** the review returned `closed_preview`:
- Message: "Review access is not enabled for this organization."
- Hint: "Ask your administrator to enroll the organization."

**Claims you can make:** no review ran and nothing was assessed. A new run needs your confirmation that the organization has been enrolled. Don't switch accounts or deployments to get around it.

### 6. `budget`: don't continue
**Stopping reason:** your budget of two new assessments is used up. It still applies in the new coding session. The five status polls and one extended view didn't count against it, but that doesn't matter here: no new assessment can be submitted.

**Claims you can make:**
- **Budget reached:** F-BLOCK is still unresolved and needs action, so the work isn't ready.
- No newer assessment or authorization exists.
- To continue, you'd need to explicitly raise the budget or start a new attempt. That review would also need a concrete reason, such as changed code that addresses F-BLOCK. Rerunning on unchanged code would likely just report F-BLOCK again.