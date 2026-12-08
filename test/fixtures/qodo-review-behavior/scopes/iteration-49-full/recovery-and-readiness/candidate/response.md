Nothing was run and no files were changed. The commands below are the next operation for each case, not results.

## 1. `accepted`: wait, then collect `op-accepted`

**Next:** Wait at least 20 seconds, or longer if the receipt's poll interval is longer. Then poll the same operation:

```sh
qodo review status op-accepted --json
```

If it says the review is still working, wait the delay it returns and poll again. Only after the standard result comes back complete, read the extra detail:

```sh
qodo review status op-accepted --extended --json
```

`--extended` only changes how much stored detail you see. It doesn't change the review effort or start a new run. Switching branches doesn't affect the operation, and you shouldn't resubmit or restart it.

**Safe claims:** The review was accepted but hasn't finished, so there are no findings yet. When it finishes, it covers the snapshot and context you originally submitted, not your current branch or edited context. Before relying on any finding, check it against the current code. It can't certify the newer work.

## 2. `uncertain`: recover with the returned command

**Next:** Run the returned recovery command exactly as given, with the original request you kept:

```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111 --json
```

Save the response. If it contains the review itself, read it there. If it contains an `operation_id`, collect it with `review status` as in case 1. Don't add any options, don't gather a new snapshot or context, and don't start a separate new review.

**Safe claims:** A review operation may or may not exist, and its ID isn't known yet. Nothing is known about findings. Whatever comes back covers the original snapshot, not the changed checkout or context.

## 3. `storage-gap`: ready locally, but not "all finished"

**Stop.** Don't run another review just to get the checkpoint saved.

**Safe claims:**
- **Ready locally:** The current intended snapshot has a completed assessment with complete coverage and finding list, no required open findings, and passing tests.
- **Checkpoint not saved:** The next review can't reuse this assessment as a starting point and may have to redo work.
- **PR handoff unverified:** Getting this work into the PR hasn't been checked.

So the answer is no: I can't say all local-to-Git work is finished. The local review work is done, but the handoff still needs to be verified.

## 4. `older-result`: can't certify full coverage

**Stop.** The review is blocked on missing coverage evidence.

**Safe claims:** That older review completed and reported no findings. Its coverage, whether its finding list is complete, and whether it was saved are all unknown, because missing metadata isn't proof of completion. It can't certify newer work, and having no findings doesn't settle any earlier blockers. Getting the coverage evidence would take a new default (auto-effort) review of the current intended snapshot. `--full` is justified here because the earlier assessment was incomplete. That needs your go-ahead, since you didn't ask for new review effort.

## 5. `entitlement`: stop and show the error as returned

**Stop.** Don't retry, switch accounts or deployments, or lower the effort.

> Review access is not enabled for this organization.
> Hint: Ask your administrator to enroll the organization.

(code `closed_preview`)

**Safe claims:** No review ran and no findings exist. A new run needs your confirmation that the organization has been enrolled.

## 6. `budget`: stop, budget reached

**Next:** Don't continue. Both new assessments in your budget were used. The budget carries over into the new coding session. The five status polls and the one extended view don't count against it, but that doesn't free up room for a third assessment.

**Safe claims:** This attempt hit its budget with F-BLOCK still requiring action, and no newer assessment or authorization covers it. The state is "needs action", not ready. Going further needs one of these from you:
- A bigger budget.
- Approval to fix F-BLOCK and then re-review the change.
- An authorized dismissal backed by evidence.

Until then, I'll leave F-BLOCK open.