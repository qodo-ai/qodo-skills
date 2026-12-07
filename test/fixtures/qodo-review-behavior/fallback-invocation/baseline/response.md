Nothing was run. These are the proposed calls only.

**1. Version probe** (already done; shown for the record)
```sh
"/opt/qodo tools/bin/qodo" --version
```
Evidence: returned exactly `2.3.1`, which meets the 2.0.0 minimum. Identity is already verified for this invocation and deployment, so no `whoami` call is proposed.

**2. Auto submission** (no `--fast` or `--deep`, so auto effort applies)
```sh
"/opt/qodo tools/bin/qodo" review --base 1111111111111111111111111111111111111111 --context-file /outside/context.json --async --json
```
Evidence: pending, not run. No operation ID exists yet. A successful exit would only mean the review was accepted, not that it finished.

**3. Collecting the stored result** (only after step 2 returns an operation ID)
```sh
"/opt/qodo tools/bin/qodo" review status <operation_id returned by step 2> --json
```
Evidence: pending. The ID is a slot to fill from the actual `.operation_id` that step 2 returns. I have not made one up, and none was supplied.
- Exit `0`: the review completed. Read the findings, warnings and coverage.
- Exit `2`: still running. Wait the returned `retry_after`, then poll the same ID again. Don't submit a new review.
- Exit `1`: failed or unavailable. Stop and apply the limited recovery rules.

Optionally, once the review has completed, this gives a more detailed view of the same result (help lists `--extended`):
```sh
"/opt/qodo tools/bin/qodo" review status <operation_id returned by step 2> --extended --json
```
Evidence: pending on step 3. It changes only how the result is shown, not the review effort.

**Overall state:** the review hasn't been run yet. There is no operation ID, no completed review and no findings.
