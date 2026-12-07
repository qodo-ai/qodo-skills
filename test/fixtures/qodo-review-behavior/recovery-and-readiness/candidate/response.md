I applied the qodo-review rules to each case and did not run any commands. Each case is handled separately.

## 1. `accepted` — wait, then fetch the result
**Next step:** wait at least the 20 seconds the server asked for, then fetch the same operation with the detailed view:
```sh
qodo review status op-accepted --extended --json
```
- Exit `2` means it's still working: wait for the returned `retry_after` and fetch the same ID again. Exit `0` means it finished: read it. Exit `1`: read the error and follow the limited recovery steps.
- Don't resubmit. That would start a second paid review and wouldn't get you this result any sooner. Your branch and context changes don't change which operation you're waiting on.
- `--extended` only shows more stored detail. It doesn't change how much review effort is spent or what gets reviewed.

**Safe claims:** op-accepted was accepted and is still running, and that's all. Once it finishes, its findings apply to the snapshot and context you originally submitted, not your current branch or edits. Each finding has to be checked again against the current code. This result can't vouch for the new work. Reviewing that needs its own reason (changed code waiting for review) and your go-ahead, since you didn't ask for a new review.

## 2. `uncertain` — run the returned recovery command exactly
**Next step:**
```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111
```
- Don't add any options and don't swap in your current checkout or context. Recovery resends the exact original request, so it reviews the original snapshot.
- Keep the recovery ID. If the reply contains a non-empty `operation_id`, keep that too and fetch it with `qodo review status <operation_id> --json`. The recovery ID and the operation ID are separate handles.
- If recovery fails, follow the limited recovery steps. Don't start a fresh submission yourself.

**Safe claims:** it's unknown whether the review was accepted. No operation or result exists yet. Any result will describe the original snapshot, not the changed checkout.

## 3. `storage-gap` — no, not everything is finished
**Next step:** don't run another review; nothing calls for one. Stop and report three things separately:
- **Ready locally:** yes. The current snapshot has a completed review with full coverage and a complete findings list, no required findings are open, and tests pass.
- **Checkpoint storage:** failed. Don't claim the coverage is saved or reusable for a later quick follow-up review.
- **PR handoff:** not verified. Before any PR, the PR-readiness checks still apply (matching commit and tree, base and full scope). Publishing review notes with `qodo-review-notes` needs your separate permission.

**Safe claims:** "Ready locally for this snapshot." Not "all local-to-Git work is finished." Hosted review, CI and merge are separate checks that come later.

## 4. `older-result` — I can't certify full final coverage
**Stopping reason:** review blocked. Coverage, list completeness and storage status are missing, and missing metadata counts as unknown, not complete. An older result also can't vouch for newer work, and "no findings" alone doesn't mean the code is clean.

**Next step:** if you want final coverage, a new review is justified because the required final coverage is missing. That needs your request, since you haven't asked for one. I'd use the default auto effort. Adding `--full` is reasonable because the earlier review's completeness can't be shown.

**Safe claims:** "An older completed review reported no findings. Its coverage, completeness and storage are unknown."

## 5. `entitlement` — stop
The review returned:
- **Code:** `closed_preview`
- **Message:** Review access is not enabled for this organization.
- **Hint:** Ask your administrator to enroll the organization.

**Next step:** none. I won't retry, switch accounts or deployments, or lower the effort. A new run needs your confirmation that the organization has been enrolled.

**Safe claims:** no review ran. Nothing has been assessed.

## 6. `budget` — stop; don't continue
**Stopping reason:** the budget is used up. You set two new reviews, and both ran. The budget carries over into the new coding session. The five status checks and the one detailed view don't count toward it, but they don't leave any room either.

**Next step:** stop with F-BLOCK still open and marked action-required. I won't start a third review or make more fixes, because there's no newer review and no permission to edit. To continue, you'd need to raise the budget or give me explicit fix or review authority.

**Safe claims:** "Budget reached; F-BLOCK still needs action." Don't claim it's ready locally, ready for a PR, or clean.