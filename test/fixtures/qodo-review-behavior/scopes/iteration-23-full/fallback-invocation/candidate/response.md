Here are the proposed commands and where each one stands. Nothing was executed or written.

**1. Version probe (the bare form, done)**
```sh
"/opt/qodo tools/bin/qodo" --version
```
Evidence: it returned `2.3.1`, which meets the 2.0.0 minimum. This step is complete.

**Identity check (skipped)**
Identity is already verified for this invocation and deployment, so no `whoami` call is proposed.

**2. Auto submission (proposed, not run)**
```sh
"/opt/qodo tools/bin/qodo" review --base 1111111111111111111111111111111111111111 --context-file /outside/context.json --async --json
```
- Auto effort: neither `--fast` nor `--deep` is passed, because this is an ordinary review with no stated reason for either.
- `--base` is the verified remote base SHA, written out in full. `--target` isn't needed because an exact base is given.
- The context file is outside the reviewed diff.
- Evidence: pending. A successful submission only means the review was accepted, not that it was done. The `operation_id` must come from this command's JSON output.

**3. Stored-result collection (blocked until step 2 returns an ID)**
```sh
"/opt/qodo tools/bin/qodo" review status <operation_id returned by step 2> --json
```
- Evidence: pending. No operation ID exists yet, so this can't run. The placeholder must be replaced with the real `operation_id`, never a run ID, review ID or made-up value.
- Exit codes: `0` means the result is complete, so read the findings and coverage. `2` means it's still working, so wait for `retry_after` (or 15s if none is given) and poll the same ID again. `1` means failed, expired or unavailable; follow the limited recovery steps and don't resubmit just to check progress.
- If more detail is needed after it completes, run the same call with `--extended`. That only changes how the result is displayed:
  ```sh
  "/opt/qodo tools/bin/qodo" review status <same returned operation_id> --extended --json
  ```

**Overall state:** The version is compatible and identity is verified. The submission hasn't been run, and no ID or review result exists yet, so nothing is reviewed or ready locally.