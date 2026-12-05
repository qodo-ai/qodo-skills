# PR readiness

Before opening a ready-for-review PR or marking a draft ready, wait for the completed review
of the exact candidate and settle required findings. Run the repository's applicable pre-PR
checks, including tests for shared code the change affects. If branch CI is available, verify
it passed on that commit. Apply required PR metadata, such as labels, at creation.
If a required check fails, fix it within scope or report the blocker, even if it also fails on the base.

When PR creation is authorized but a required check is pending, failed or runs only on a PR,
open a draft and state which checks remain. If drafts are unavailable or the user explicitly
requires a ready PR at creation, explain the blocker before opening. Mark a draft ready only
after the checks pass and the user’s request covers that transition; honor explicit draft requests.
