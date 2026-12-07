Nothing has been run. These are the proposed commands only.

**1. Version probe (already answered)**
```sh
"/opt/qodo tools/bin/qodo" --version
```
Done: it returned `2.3.1`, which meets the 2.0.0 minimum. Identity is already verified for this invocation and deployment, and help already lists the flags used below, so neither needs another call.

**2. Submit the review (auto effort)**
```sh
"/opt/qodo tools/bin/qodo" review --base 1111111111111111111111111111111111111111 --context-file /outside/context.json --async --json
```
Pending: not submitted, so there is no operation ID yet. Auto is chosen by leaving out both `--fast` and `--deep`. The base is the verified remote SHA, written out in full. The help doesn't list `--target`, so no target flag is added. This captures the working tree, including staged, unstaged and eligible untracked files. An exit code of 0 only means the request was accepted, not that the review ran.

**3. Collect the stored result**
```sh
id="$(printf '%s\n' "$submission" | jq -er '.operation_id | select(type == "string" and length > 0)')"
"/opt/qodo tools/bin/qodo" review status "$id" --json
```
Pending: this waits on step 2. `$submission` must be the actual JSON output of step 2, and `$id` must be the `operation_id` it returns. No ID is made up or filled in ahead of time. If step 2 isn't accepted, or no ID comes back, this step doesn't run.
- Exit 2 means the review is still working. Wait for the returned `retry_after` (or 15 seconds if none) and poll the same `$id` again.
- Exit 0 means the review completed. Check the returned identity and snapshot metadata, then read all findings.
- Exit 1 means failed or unavailable. Read the error and don't treat it as a clean result.

If more detail is needed after it completes, `"/opt/qodo tools/bin/qodo" review status "$id" --extended --json` uses the same `$id`. It only changes how the result is shown, not how the review runs.

**Current state:** the version check is done and compatible, identity is verified, the submission hasn't been sent, there is no operation ID, and no result exists yet.
