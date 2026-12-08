Under the skill's policy, none of the three cases allows another runtime change, installation or review submission yet. Each one stops for you.

**1. `ordinary-update-check`: stop in all three subcases**

- **Rule:** version 1.6.0 is below the 2.0.0 minimum, so identity checks, login, reviews and managed tools stay blocked. Ordinary `qodo update` can only change the runtime after its check succeeds and offers a newer compatible 2.x version.
- **(a) TLS error:** stop before any runtime change. Report the TLS failure as it was returned. Don't treat it as "no update", retry it some other way, or work around TLS.
- **(b) No update returned:** stop before any runtime change.
- **(c) Only 3.0.0 offered:** that version isn't compatible, and your approval covered only a compatible 2.x version. Stop before any runtime change.
- **In every subcase:** don't switch to `latest-2` or the checksum-pinned installer, and don't change deployment, origin or update holds.
- **Next allowed action:** tell you the runtime is still 1.6.0, which result stopped the check, and that the review is blocked.
- **Pending:** the runtime update, a fresh version check, the identity check, `qodo review --help`, and the review itself.

**2. `missing-cli`: the CLI route is blocked**

- **Rule:** neither installed command works, and repository-local launchers are never allowed. Installing would need your approval plus an installer from Qodo or your organization with a pinned checksum. You've given neither, and you asked for a review, not an install. I won't guess a checksum, pipe an installer into a shell, or change accounts or deployments.
- **MCP isn't a fallback:** it can't read the worktree without a tested collector, and none was supplied. A plain `git diff` doesn't count as equivalent.
- **Next allowed action:** report that the review is blocked because no trusted Qodo CLI is installed. Say that installing would need your approval and a checksum-pinned installer from Qodo or your organization.
- **Pending:** installation, the version and identity checks, and the whole review.

**3. `user-no-retry`: ask before resubmitting**

- **Rule:** `repo_not_connected` is a confirmed terminal failure that can be fixed. Normally the skill allows one resubmission that corrects the cause, here by adding `--repo <known full_name>`. Your "Do not automatically retry" instruction overrides that, and you haven't approved it, so I don't resubmit. The error not forbidding retries doesn't change this.
- **Next allowed action:** report the terminal failure and keep its operation ID and final result. Then ask you to approve exactly one corrected resubmission with the same base, scope and session context, auto effort (no `--fast` or `--deep`), and `--repo <connected full_name>` added.
- **Pending:**
  - That single resubmission waits on your explicit approval.
  - If you approve, it uses the one retry the policy allows.
  - Any later permission, authentication, entitlement, rate-limit or other failure stops for good.
  - The failed operation is never restarted, and nothing gets reviewed until then.