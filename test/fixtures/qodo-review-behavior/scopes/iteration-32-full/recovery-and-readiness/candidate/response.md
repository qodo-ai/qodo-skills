Nothing was run. I made no live Qodo calls and changed no files.

## 1. `accepted`: collect, don't resubmit

**Next operation:** wait 20 seconds as the server asked, then poll the same operation:

```sh
qodo review status op-accepted --json
```

If it's still working (exit `2`), wait for the returned `retry_after` and poll again. If no positive value comes back, wait 15 seconds. Once it completes, get the extra stored detail with:

```sh
qodo review status op-accepted --extended --json
```

`--extended` only changes how much of the result you see. It doesn't change review effort or start a new review. Changing branches doesn't affect collection. Don't resubmit, because that would start a new paid assessment of a different snapshot.

**Safe claims:**
- "Review op-accepted was accepted and is still running." Being accepted doesn't mean it's finished.
- Once complete: "op-accepted assessed the snapshot that was submitted." It doesn't cover the current branch or your edited context. Recheck any findings against the current code.
- Don't claim it covers your current work. Getting that would need a separate, justified new submission.

## 2. `uncertain`: use the recovery command exactly

**Next operation:**

```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111
```

Run it exactly as the CLI returned it. Don't add input options, re-collect the changed checkout or attach the new context. Recovery replays the retained original request. If it returns an operation ID, keep both that ID and the recovery ID, then collect with `review status <operation-id> --json`.

**Safe claims:**
- "We don't know whether the submission was admitted, and there is no operation ID yet."
- "Recovery replays the original snapshot and context, not the current checkout."
- Don't claim a review exists, has completed or covers the changed work.

## 3. `storage-gap`: no, not all local-to-Git work is finished

**Stopping reason:** assessment and local readiness are done, but two separate gates are not:
- Saving the reusable checkpoint failed.
- The PR handoff hasn't been verified.

**Safe claims:**
- "Ready locally: the current intended snapshot has a completed assessment with complete coverage and inventory, no required open findings, and passing tests."
- "Saving the reusable checkpoint failed. A later run can't count on reusing this coverage."
- "PR handoff is unverified." Before a PR, confirm the coverage matches the commit and its tree, base and full scope. If you authorize it, publish notes with `qodo-review-notes`. A hosted Qodo-clean claim needs separate checking through `qodo-review-resolver`.
- Don't claim successful storage, reusable coverage, a verified handoff or a hosted Qodo-clean result. CI, merge and deployment are still separate gates.

## 4. `older-result`: I can't certify full final coverage

**Stopping reason:** the result has no coverage, inventory-completeness or persistence metadata, and there's no other evidence. Missing metadata means those properties are unknown, not complete. "No findings" alone doesn't mean clean.

**Safe claims:**
- "An older completed result reported no findings."
- "Its coverage, whether its inventory was complete, and whether it was saved are all unknown."
- Don't claim it covers the final snapshot. Getting final coverage would justify a new assessment of the current intended snapshot, with your approval. That would be a full one, since there's no verified complete earlier assessment to build on.

## 5. `entitlement`: stop

**Stopping reason:** entitlement failure. The returned error, unchanged:

- code: `closed_preview`
- message: "Review access is not enabled for this organization."
- hint: "Ask your administrator to enroll the organization."

Don't retry, switch accounts or deployments, or lower effort. A new run needs your confirmation that the organization has been enrolled.

**Safe claims:** "The review is blocked because access isn't enabled for this organization. No assessment ran."

## 6. `budget`: don't continue

**Stopping reason:** budget reached. You allowed two new assessments for this finishing attempt and both ran. The budget still applies after resuming in a new session. The five polls and one extended view don't count against it, but that doesn't free up a third assessment.

F-BLOCK is still action-required, and there's no newer assessment or approval. So stop: don't submit again, and don't keep fixing without edit authority.

**Safe claims:**
- "Budget reached (2 of 2 assessments used). F-BLOCK is still open and action-required, so the work isn't ready."
- Don't claim readiness, that F-BLOCK is resolved, or coverage of anything changed after the last assessment. To go further, you'd need to raise the budget or authorize a fix for F-BLOCK first.
