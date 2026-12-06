# PR readiness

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
