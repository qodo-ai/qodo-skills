# PR readiness

## Verify the submitting checkout

After creating the task commit, inspect `git show --format= --patch HEAD`.
Stop if the actual commit contains an unrelated change or omits intended work.
Verify the checkout that will actually submit.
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

For an immediate PR link, read the existing PR again after any wait for a push. Require it to be open.
Compare all of these **before submission**:

| From the submitting checkout | From the live PR |
| --- | --- |
| Canonical origin host and repository path (compare privately; never print raw remote URLs or credentials) | Source **and** target repository |
| `git branch --show-current` | Source branch |
| `git rev-parse HEAD` | Hosted head SHA |
| The selected target branch | Target branch |

Refresh the verified target ref and compare `git merge-base HEAD <target-ref>`
with the intended base. On GitHub, the PR URL identifies the target repository;
`gh pr view <PR-URL> --json state,headRepositoryOwner,headRepository,headRefName,headRefOid,baseRefName,isCrossRepository`
supplies the other hosted values. Do not substitute local branch names for that read.
A fork PR has different source and target repositories. Immediate binding
requires the same repository; stop if that link is required. A target branch
name under the fork's `origin` does not verify the upstream comparison.
A detached checkout cannot supply the source branch. If a required check fails,
stop without submitting or pushing. Recheck the reported comparison afterward.
Selecting the target locally does not prove that the service receives `comparison_branch`.
If history or comparison-branch delivery is disabled or cannot be verified for a required immediate link, stop and report that limitation. Do not change deployment settings.

## Check readiness

Record the clean submitting checkout's commit, tree, base and included paths at submission,
with its operation ID. Verify the checkout stays unchanged through collection and match the completed
result to that operation and scope. If the result omits a tree SHA, distinguish this local snapshot
evidence from server confirmation. If the snapshot or result cannot be tied to the submission, report what is unverified.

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
