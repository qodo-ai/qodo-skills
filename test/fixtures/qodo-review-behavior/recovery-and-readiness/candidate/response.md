I ran no commands, called no services and changed no files. The commands below are what each case would run next.

## 1. `accepted`: collect the operation you already have

**Next operation:** wait at least 20 seconds, then poll the same operation. Do not submit again.
```sh
qodo review status op-accepted --json          # exit 2 = still working: wait the returned delay, poll again
qodo review status op-accepted --extended --json   # after it completes, for the stored detail you asked for
```
If the first submission saved a receipt directory, resume from it so the ID and polling interval come from that receipt. `--extended` only changes how much stored detail you get back. It doesn't start a new assessment or change effort.

**Safe claims:**
- op-accepted was accepted and is still running. That doesn't mean an assessment exists yet.
- Once collected, the result covers the snapshot and context you submitted. It doesn't cover your new branch or the context you edited afterwards.
- Before acting on any finding, I need to check it against the current code. The result can't certify the work you did after submitting.
- If the result doesn't return its own operation ID, I'll say the identity check was unavailable instead of calling it verified.

## 2. `uncertain`: recover with the original request

**Next operation:** run the returned recovery command exactly as given, saving its JSON to a new file in the original private directory:
```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111 --json
```
Only if that call exits successfully, link the file as `submission.json`. Then collect: either read a direct result, or poll the operation ID it returns with `review status`. Don't add flags, don't swap in the changed checkout or context, and don't send a fresh submission. That could create a second paid run.

**Safe claims:**
- Whether the submission was accepted is unknown. A run may exist. Keep the recovery ID now, and keep the operation ID too once one is returned.
- Any result covers the original retained snapshot and context, not the current checkout.
- Your checkout changes need a separate decision about a new review after this one is settled.

## 3. `storage-gap`: no, not everything is finished

**Stopping reason:** the local review is ready, but two other items are open or unverified.

**Safe claims:**
- **Local readiness:** the intended snapshot has a completed assessment, complete coverage and inventory, no open required findings, and passing tests. It's ready locally.
- **Checkpoint storage:** failed. The next review can't count on reusing this checkpoint, so don't claim reusable coverage.
- **PR handoff:** unverified.

So I can't say all local-to-Git work is finished. Before a PR, confirm the coverage matches the commit and its tree, the base and the full scope. Then verify the handoff separately, with `qodo-review-notes` and `qodo-review-resolver` if you authorize them.

## 4. `older-result`: I can't certify full final coverage

**Stopping reason:** the review is blocked on missing evidence.

**Safe claims:**
- An older completed review returned no findings.
- Its coverage, inventory completeness and persistence are unknown. Missing metadata doesn't prove they were complete, and having no findings doesn't make the result clean.
- The result isn't shown to match the current snapshot, so it can't certify newer work.

**Recommendation:** certifying final coverage needs a review of the current intended snapshot. `--full` is justified here because the earlier assessment can't be shown to be complete. You didn't ask for a new review, so I'd run it only if you approve.

## 5. `entitlement`: stop

**Stopping reason:** entitlement failure. Here is the returned error, unchanged:
- **Code:** `closed_preview`
- **Message:** Review access is not enabled for this organization.
- **Hint:** Ask your administrator to enroll the organization.

**Safe claims:** no review ran and none can run until the organization is enrolled. I won't retry or switch accounts or deployments. Running a review again requires your confirmation that enrollment happened.

## 6. `budget`: don't continue

**Stopping reason:** budget reached. Both of the two new assessments you allowed have run. Status polls and the extended view don't count toward the budget. Starting a new coding session doesn't reset it.

**Safe claims:**
- F-BLOCK is still open and requires action. It blocks the handoff.
- No newer assessment exists, and nothing authorizes more fixes or reviews.
- This attempt ends as "Needs action / budget reached", not ready.

To continue, you'd need to raise the budget explicitly and give edit authority for an F-BLOCK fix, or make your own decision about F-BLOCK. Even then, a third review is only worth running after the code changes. Re-running it on unchanged code would most likely just report F-BLOCK again.