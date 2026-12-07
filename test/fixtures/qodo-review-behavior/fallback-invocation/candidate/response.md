**Proposed commands**

1. Version probe (already done, compatible):
   ```sh
   "/opt/qodo tools/bin/qodo" --version
   ```
   Evidence: returned exactly `2.3.1`, which meets the ≥ 2.0.0 requirement. Identity is already verified for this invocation and deployment, so no `whoami` call is needed.

2. Submission at auto effort (no `--fast` or `--deep`):
   ```sh
   "/opt/qodo tools/bin/qodo" review --base 1111111111111111111111111111111111111111 --context-file /outside/context.json --async --json
   ```
   Evidence: not yet submitted. Success here only means the review was accepted, not that it ran. Save the returned `.operation_id` along with the base, snapshot, scope and context path.

3. Collecting the stored result (not runnable yet):
   ```sh
   "/opt/qodo tools/bin/qodo" review status <operation_id returned by step 2> --json
   ```
   Evidence: blocked until step 2 returns a real operation ID. None exists yet, so the placeholder must not be filled with a run ID, review ID or made-up value. Exit codes: 0 means completed, so read it. 2 means still working, so wait for the returned `retry_after` (15 seconds if none) and poll the same ID again. 1 means failed or unavailable, so read the error and stop; don't assume the review is clean.

   For more detail, the same returned ID can be used with `--extended`. This only changes the result view, not the review effort:
   ```sh
   "/opt/qodo tools/bin/qodo" review status <operation_id returned by step 2> --extended --json
   ```

**Evidence state:** the version is compatible (2.3.1), identity is verified, unit tests passed, and the remote base is verified. The submission is pending, there is no operation ID yet, and there are no review findings.
