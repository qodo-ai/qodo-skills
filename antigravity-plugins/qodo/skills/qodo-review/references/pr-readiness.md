# PR readiness

## Verify the submitting checkout

Run the checks from the repository root with repository-rooted path arguments. After creating the task commit, capture `task_sha=$(git rev-parse --verify 'HEAD^{commit}')` and check its exit status. Inspect `git show --no-relative --no-ext-diff --no-textconv --root --diff-merges=first-parent --ignore-submodules=none --format= --patch "$task_sha"`.
For a merge, this shows the change from the branch's previous tip. If the installed Git lacks that option, compare the merge with its first parent explicitly.
Stop if the actual commit contains an unrelated change or omits intended work.
Use that same immutable SHA throughout the checks. After any wait or checkout change,
require the submitting HEAD to equal that recorded SHA. A local checkpoint or
pre-PR assessment does not require a hosted head or an existing PR.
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
Inspect the entire selected base-to-head patch as well as the latest commit:
`git diff --no-relative --no-ext-diff --no-textconv --ignore-submodules=none "$base_sha" "$task_sha" --`
with the exact submission path arguments after `--`. An earlier commit can add
unrelated work to the review even if the final commit contains only task edits.
The Git patch describes the selected changes. Verify the collector's eligibility
filters separately: it can omit tracked binaries and `.qodo/` paths even when
Git shows them. If required work is filtered or its inclusion cannot be
verified, report the coverage gap before submitting.
If that patch includes a submodule pointer, verify that the actual collector
includes the gitlink change. The preflight override applies only to the displayed
diff. Compare against the collector's patch or verify its Git options and effective
submodule settings. If an intended pointer may be omitted, stop before submission.

For an immediate PR link, read the existing PR again after any wait for a push. Require it to be open.
For a commit review, both heads must equal the recorded task SHA. For a
no-commit working-tree review, compare against the existing HEAD for association
only; the captured working-tree diff, not HEAD, identifies what was reviewed.
Compare all of these **before submission**:

| From the submitting checkout | From the live PR |
| --- | --- |
| Canonical origin host and repository path (compare privately; never print raw remote URLs or credentials) | Source **and** target repository |
| `git branch --show-current` | Source branch |
| `git rev-parse HEAD` | Hosted head SHA |
| The selected target branch | Target branch |

Pass verified refs and URLs as separate arguments, never as shell source.
Refresh the verified target ref and compare `git merge-base HEAD "$target_ref"`
with the intended base. On GitHub, the PR URL identifies the target repository;
`gh pr view "$pr_url" --json state,headRepositoryOwner,headRepository,headRefName,headRefOid,baseRefName,isCrossRepository`
supplies the other hosted values. Do not substitute local branch names for that read.
A fork PR has different source and target repositories. Immediate binding
requires the same repository; stop if that link is required. A target branch
name under the fork's `origin` does not verify the upstream comparison.
A detached checkout cannot supply the source branch. If a required check fails,
stop without submitting or pushing. Recheck the reported comparison afterward.
In an isolated checkout, verify `git branch --show-current` there. Adding a
worktree at the task SHA normally detaches HEAD; it does not preserve the PR
source branch. Use a clean checkout attached to the verified source branch.
The `--target` argument names the **target** branch. Verify the literal base
with `git merge-base` before submission; do not combine `--base` and `--target`.
Selecting the target locally does not prove that the service receives `comparison_branch`.
Exact-head binding also requires Engine database persistence (`review_agent.enable_database_persistence`).
Use verified deployment capabilities. If required binding, history or comparison-branch delivery is unavailable or unverified, stop and report the limitation. Do not change deployment settings.
Engine must find one match in a complete listing of at most 500 open PRs in the target repository.
Reading one PR does not prove that. A capability probe also cannot ensure a client will send
the branch if discovery later fails. If the user prohibits unlinked submissions, use only a
verified submission mode that refuses to proceed without the required identity; otherwise stop.
If binding to a particular PR is mandatory, the service must enforce that PR's
identity when it binds. Branch and head matching alone can select a replacement
PR if the original closes after preflight, or none at all. Even if a replacement
is acceptable, requiring the client to send the branch cannot guarantee any
link. If an unlinked run is forbidden, the service must refuse an unmatched run
at binding time. With only branch-based discovery,
stop before submission and explain why the requested guarantee is unavailable.

For each original finding ID, distinguish presence on the target PR from delivery
by this run. Verify current delivery only when returned evidence ties the delivery
event to this submission, the target PR, the reviewed head and the original ID.
A checkpoint shared with an earlier submission does not distinguish their deliveries. An inventory
entry without that provenance confirms presence only. Missing evidence leaves
current handoff unverified; a binding receipt does not establish a hosted scan.

## Check readiness

At submission, record the commit, tree, base, paths and capture mode (clean checkout or verified
committed-only capture), and retain the accepted operation ID. Match the result to that operation,
scope and intended handoff commit. Later unrelated edits do not alter its captured snapshot.
If the result omits a tree SHA, distinguish this local snapshot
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
