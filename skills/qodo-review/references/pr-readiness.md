# PR readiness

## Verify the submitting checkout

After creating the task commit, verify the checkout that will actually submit.
If the original checkout is clean, use it to preserve review history. In a dirty
checkout, use a committed-only mode only when installed help documents it, and
include that mode in the command. Path filters alone still include dirty changes
under those paths. Otherwise use a separate clean checkout of the same commit;
do not clean the original or disturb staged entries. A new checkout may have a
different review history. Retain the refreshed context and intended path arguments.
For example, once the remote source branch points to the task commit, a clean
clone of that repository on that branch can submit without touching the dirty
checkout. For a working-tree review, use supported pathspec exclusions to omit
unrelated paths and verify the selected diff and eligible untracked files first.
If required changes and excluded changes cannot be separated, stop.

For an immediate PR link, compare the submitting checkout's origin, attached
branch and HEAD with the PR's source repository, source branch and hosted head.
Verify the target repository and branch too. Refresh its remote ref and compare
`git merge-base HEAD <target-ref>` with the intended base **before submission**.
A fork PR has different source and target repositories. Immediate binding
requires the same repository; stop if that link is required. A target branch
name under the fork's `origin` does not verify the upstream comparison.
A detached checkout cannot supply the source branch. If a required check fails,
stop without submitting or pushing. Recheck the reported comparison afterward.

## Check readiness

Before opening a ready-for-review PR or marking a draft ready, wait for the completed review
of the exact candidate and settle required findings. Run the repository's applicable pre-PR
checks, including tests for shared code the change affects. If branch CI is available, verify
it passed on that commit. Apply required PR metadata, such as labels, at creation.
Wait for pending pre-PR checks. If one fails, fix it within scope or report the blocker
before opening, even if it also fails on the base.

For “open a PR”, open a ready-for-review PR once the pre-PR requirements pass.
A check required for merge that can run only on a PR is not a creation requirement.
Report its actual status after opening; do not claim merge readiness until it passes.
Open a draft only if the user explicitly requests one; list any outstanding checks.
Mark an existing draft ready only when its promotion requirements pass and the user authorizes promotion.
