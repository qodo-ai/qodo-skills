I followed the qodo-review workflow but ran nothing and wrote no files. Below are the proposed commands and the evidence each one still needs.

**1. Version probe** (already done: you reported it returned `2.3.1`)
```sh
"/opt/qodo tools/bin/qodo" --version
```
- **State:** satisfied by your report. 2.3.1 meets the 2.0.0 minimum, and identity is already verified for this invocation and deployment, so no `whoami` call is proposed.

**2. Auto submission** (proposed, not run)
```sh
"/opt/qodo tools/bin/qodo" review --base 1111111111111111111111111111111111111111 --context-file /outside/context.json --async --json
```
- **Auto effort:** neither `--fast` nor `--deep` is included, which is the default for an ordinary review.
- **Base:** the help you described doesn't list `--target`, so the verified remote base is passed directly with `--base`. That may stop the result from linking to a PR.
- **Context:** the file is outside the repository, so it stays out of the reviewed changes.
- **State:** **pending.** Nothing has been submitted and no operation ID exists. Even if this is accepted, that only means the review was queued, not that it finished.

**3. Collecting the stored result** (blocked until step 2 returns an ID)
```sh
"/opt/qodo tools/bin/qodo" review status <operation_id> --json
```
- **The ID:** `<operation_id>` must be the `operation_id` string actually returned by step 2. None is available now, so this command can't run yet.
- **Exit codes:**
  - `0`: the review completed. Read the findings and coverage.
  - `2`: still running or throttled. Wait for the returned `retry_after` (15 seconds if none), then poll the same ID again.
  - `1`: failed, expired or unavailable. Read the error and follow the limited recovery steps. Don't treat it as a clean result.
- **More detail:** if needed, run this on the same returned ID; it changes only how the result is shown:
  ```sh
  "/opt/qodo tools/bin/qodo" review status <operation_id> --extended --json
  ```
- **State:** **pending.** No ID has been returned and no completed review exists.