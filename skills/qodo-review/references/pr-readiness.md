# PR readiness

Before opening a ready-for-review PR or marking a draft ready, wait for the completed review
of the exact candidate and settle required findings. Run the repository's applicable pre-PR
checks, including tests for shared code the change affects. If branch CI is available, verify
it passed on that commit. Apply required PR metadata, such as labels, at creation.
If a required check fails, fix it within scope or report the blocker, even if it also fails on the base.

For “open a PR”, wait for pending pre-PR checks. If a required check fails and you cannot
fix it within scope, or it can run only after a PR exists, report the blocker before opening a PR.
Open a draft only if the user explicitly requests one; list any outstanding checks.
Mark an existing draft ready only when the checks pass and the user authorizes promotion.
