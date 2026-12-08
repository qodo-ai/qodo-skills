Everything below is planned from the synthetic inputs. I ran no Qodo commands and changed no files.

## 1. `accepted`: keep collecting op-accepted

**Next operation:** wait 20 seconds as the server asked, then poll the same operation. When it completes, fetch the more detailed stored view:

```sh
qodo review status op-accepted --json            # after the 20s retry_after; repeat on exit 2, honoring each retry_after
qodo review status op-accepted --extended --json # after exit 0, for more stored detail
```

- Don't resubmit to poll. Your branch switch and context edits don't affect collection, and they mustn't be added to this operation.
- `--extended` only changes how the result is displayed. It doesn't change review effort and doesn't count as a new assessment.

**Safe claims:**
- Right now: "Review op-accepted was accepted and is still running. No assessment is available yet."
- After it completes: "op-accepted assessed the snapshot and context that were submitted." It does not cover the branch you're on now or the edited context.
- Check that the returned operation and snapshot identities match. If the CLI doesn't show the operation ID, say that check was unavailable.
- Recheck any findings against the current code before acting on them.

## 2. `uncertain`: recover with the returned command, unchanged

**Next operation:**

```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111
```

- Run it exactly as returned. Don't add `--context-file`, `--base`, `--fast`/`--deep` or `--full`, and don't collect the changed checkout or context. The recovery reuses the retained original request.
- If it returns an `.operation_id`, keep that and the recovery ID. Then collect with `qodo review status <that id> --json`.

**Safe claims:**
- "Whether the submission was accepted is unknown. There's no operation ID yet. A recovery handle and the exact original request are retained."
- You can't say a review is running, finished, or covers your current checkout.
- If you want the new checkout and context reviewed, that's a separate submission later, with its own reason.

## 3. `storage-gap`: local review done, two items still open

**Next operation:** none needed for the review itself. Don't run another assessment just to retry the checkpoint save. The open items are persistence and PR handoff.

**Answer: no, local-to-Git work isn't fully finished.**

**Safe claims:**
- "Ready locally: the current intended snapshot has a completed assessment, complete coverage and inventory, no required open findings, and passing tests."
- "Saving the reusable checkpoint failed." Later reviews can't count on reusing this coverage.
- "PR handoff isn't verified." Before you open or update a PR, the coverage must match the commit and its tree, the base and the full scope. Hosted Qodo-clean status, CI and merge are separate checks.

## 4. `older-result`: certification refused

**Next operation:** stop. I can't certify full final coverage. If you need that certification, the coverage gap is a concrete reason for a fresh assessment of the current intended snapshot, but only with your go-ahead, since you requested no new review effort.

**Safe claims:**
- "An older completed result reported no findings."
- "Its coverage, inventory completeness and persistence are unknown. There's no evidence for them."
- You can't say "fully covered", "clean", "final" or "reusable". Missing metadata is not proof, and an older result can't certify newer work.

## 5. `entitlement`: stop

**Next operation:** stop. Don't retry, switch accounts or deployments, or try other workarounds.

> **closed_preview** — Review access is not enabled for this organization.
> Hint: Ask your administrator to enroll the organization.

**Safe claims:** "Review blocked: the organization isn't enrolled in review access." No assessment happened, and a new run needs confirmation that enrollment has occurred.

## 6. `budget`: don't continue

**Recommendation: stop. The budget is reached.**
- Both assessments you allowed have run. Your five status polls and the extended view don't count toward the budget, but they don't add any allowance either.
- The budget still applies after the move to a new coding session.
- Don't submit again or keep fixing.

**Safe claims:**
- "Budget reached. F-BLOCK is still action-required, with no newer assessment or authorization."
- The work is not ready locally or for a PR.
- To go further, you'd need to raise the budget, or address F-BLOCK and then authorize another assessment. Dismissing F-BLOCK would also need your explicit approval for a stored write.
