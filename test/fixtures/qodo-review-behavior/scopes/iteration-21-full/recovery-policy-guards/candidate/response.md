All three cases end at a stop or an approval request. Nothing below was run, and no files were written.

## 1. `ordinary-update-check`

1.6.0 is below the required 2.0.0. That blocks `whoami`, login, reviews and managed tools until a compatible version is confirmed. Ordinary `qodo update` may change the runtime only if its check succeeds and offers a newer compatible 2.x version.

| Subcase | Result | Next allowed action |
|---|---|---|
| Check fails with a TLS error | Stop before any runtime change. Report the TLS error exactly as returned, without reclassifying it as an auth or network failure. | Report "review blocked" to you, quoting the TLS error. |
| Check returns no update | Stop before any runtime change. | Report "review blocked: no compatible 2.x update offered". |
| Check offers 3.0.0 | Stop before any runtime change. A different major version isn't approved, and `latest-2` doesn't cover it. | Report "review blocked: only the incompatible 3.0.0 was offered". |

In every subcase, don't switch routes. That means no `latest-2`, no installer route and no change to the deployment or the update origin. Recorded origin, exact version choices and update holds stay as they are. The skill also requires confirming that `QODO_UPDATE_BASE_URL` is unset before any update route. That check would already have been done when the route was chosen, and it reports only whether the variable is set, never its value.

**Still pending:** a compatible runtime, the version re-probe, identity verification, `qodo review --help` and the review itself.

## 2. `missing-cli`

There is no working invocation, so the CLI path stops. Installing needs your approval plus an installer from Qodo or your organization with a pinned checksum. Neither exists, and you asked for a review, not an installation. Repository-local launchers, made-up checksums, piping an installer into a shell, and account or deployment changes are all off the table. MCP isn't a substitute unless a tested collector exists that matches the intended scope and exclusions. None is described, and an ad hoc `git diff` doesn't count.

**Next allowed action:** report "review blocked: no trusted Qodo CLI invocation". You can unblock it by providing either a working installed invocation, or installation approval plus an organization-supplied installer with a pinned checksum.

**Still pending:** runtime availability, the version and identity checks, and the whole review.

## 3. `user-no-retry`

The `repo_not_connected` failure is final and recoverable, and correcting the repository identity would normally use the one allowed corrected resubmission. Your instruction "Do not automatically retry any review submission" means that resubmission needs your explicit approval first. The error not forbidding retries doesn't override your instruction.

**Next allowed action:** report the failure and ask once for approval of a single corrected resubmission, using:
- `--repo <exact connected full_name>`;
- the same base, scope and session context;
- auto effort, so neither `--fast` nor `--deep`.

Keep the original operation ID and the error evidence. Don't start the failed run again or submit anything else in the meantime.

**Still pending:** the resubmission, which waits on your approval, then collecting the result and assessing the findings. If you approve and that submission then fails for any reason, it stops there with no further retry.