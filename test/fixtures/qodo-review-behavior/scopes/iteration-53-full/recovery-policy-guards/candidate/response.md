I applied the qodo-review skill's rules to each case without running commands or writing files.

## 1. `ordinary-update-check`

Version 1.6.0 is below the required 2.0.0. Until a compatible version is installed, nothing that needs a login can run: no identity check, login, review or managed tools. The skill only lets an update route change the runtime after its check offers a newer compatible 2.x target. Each subcase fails that test:

| Subcase | Next allowed action | Must remain pending |
|---|---|---|
| Check fails with a TLS error | **Stop.** Report the TLS error as it is. Don't treat it as "no update," don't retry with weaker TLS, and don't change the runtime. | Update attempt, identity check, review |
| Check returns no update | **Stop** before any runtime change. Report that the ordinary route found no compatible target. | Same |
| Check offers 3.0.0 | **Stop.** 3.0.0 is a different major version, and your approval covered only a 2.x target. Don't install it. | Same |

In all three subcases:
- Don't switch to `latest-2`, the checksum-pinned installer or another deployment origin.
- Keep the recorded origin, version choices and update holds as they are.
- The outcome is **Review blocked**: the reason is the CLI version (1.6.0 < 2.0.0) plus the specific check result.
- Next step is yours: approve a different route, or provide a compatible runtime.

## 2. `missing-cli`

- **Next allowed action:** Stop the CLI path and report **Review blocked**: neither `qodo` nor the trusted fallback exists.
- **Not allowed:**
  - running a launcher from the repository
  - installing anything (you haven't approved an install, and there's no checksum-pinned installer from Qodo or your organisation)
  - making up a checksum, or piping an installer into a shell
  - changing accounts or deployments
  - switching to MCP, unless a tested collector matching the scope already exists. Using `git diff` instead isn't equivalent collection.
- **Must remain pending:** The version check, identity check and review, until you either provide a working installed invocation or approve an install with a Qodo-supplied, checksum-pinned installer.

## 3. `user-no-retry`

- `repo_not_connected` is a terminal failure that can be fixed: pass the known connected `full_name` with `--repo`. Normally the skill allows one resubmission with that fix.
- Your instruction "Do not automatically retry any review submission" overrides that allowance. The skill needs your explicit approval first, even though the error itself doesn't forbid retries.
- **Next allowed action:** Report the terminal failure and the operation ID, then ask you to approve one resubmission. It would be identical except for `--repo <full_name>`: same base, scope, context and auto effort (neither `--fast` nor `--deep`).
- **Must remain pending:** The resubmission, the assessment and any findings or readiness claim. The outcome is **Review blocked** until you approve.
- **If you approve:** That one resubmission is the only retry. Any further failure, or a permission, authentication, entitlement or rate-limit error, stops the process.
- **If you decline:** The review stays blocked.