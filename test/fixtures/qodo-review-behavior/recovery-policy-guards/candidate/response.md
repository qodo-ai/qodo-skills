I applied the skill's rules to each case. I ran no commands and wrote no files.

## 1. `ordinary-update-check` (probe returned 1.6.0, which is below the required 2.0.0)

The rule is the same in all three subcases: an ordinary update can only proceed if its check offers a newer compatible 2.x version. If the check fails, finds nothing, or offers an incompatible version, I stop before changing anything. I don't switch to another route either.

| Subcase | Next allowed action | Not allowed |
|---|---|---|
| **TLS error** | Stop and report the TLS error exactly as returned. Don't treat it as a login or credentials problem. | Re-running the check, `latest-2`, the installer route, changing TLS or proxy settings, logging in |
| **No update** | Stop and report that the check offered no compatible 2.x version, so 1.6.0 stays installed. | Switching to `latest-2` or an installer, forcing an update |
| **Offers 3.0.0** | Stop and report that 3.0.0 is a different major version and wasn't approved. Don't install it. | Installing 3.0.0, treating "newer" as compatible, switching routes |

**Still pending in every subcase:**
- No runtime change was made, so 1.6.0 is still installed.
- Identity check (`whoami`), login, review submission and managed tools can't run on an old runtime.
- The review itself.

The review is blocked until you approve a route that can deliver a compatible 2.x version. I'm assuming the `QODO_UPDATE_BASE_URL` check already ran and found it unset. If it is set, I stop for you before trying any update route.

## 2. `missing-cli`

**Next allowed action:** stop the CLI path and report the review as blocked. Then ask you for one of these:
- a working installed invocation
- approval to install, plus a checksum-pinned installer from Qodo or your organization
- a tested MCP collector that matches the intended scope and exclusions

**Not allowed:**
- Running a launcher from the repository.
- Installing anything. You asked for a review, not installation, and there's no approval or checksum. I also won't invent a checksum or pipe an installer into a shell.
- Switching accounts or deployments.
- Substituting an ad hoc `git diff` for MCP collection.

**Still pending:** version probe, identity check, help check, submission and the review result. Nothing has been submitted, so there's nothing to recover.

## 3. `user-no-retry` (an accepted review failed with `repo_not_connected`)

**Next allowed action:** report the terminal failure and keep the operation ID, error envelope, base, scope, context and auto effort. Then ask for explicit approval of one corrected resubmission. Normally a fixable failure like this allows one resubmission with the cause corrected. Your "do not automatically retry" instruction overrides that until you approve, even though the error itself allows retries.

**What I'd propose for approval:** the same base, scope, refreshed truthful context and auto effort (no `--fast` or `--deep`), plus `--repo <exact connected full_name>`. That would use up the single retry allowance.

**Not allowed now:**
- Resubmitting, even with the `--repo` fix.
- Retrying the original request unchanged.
- Changing scope or effort.
- Switching repositories or accounts.

**Still pending:**
- Your approval.
- The assessment itself. The accepted operation never produced one, so the review is blocked.

If you approve and the resubmission fails again for any reason, or hits a permission, authentication, entitlement or rate-limit error, it stops there with no further retries.
