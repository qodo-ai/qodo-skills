Nothing was run and no files were written. These are proposed commands only.

**1. Version probe** (already done, so no need to rerun)
```sh
"/opt/qodo tools/bin/qodo" --version
```
Evidence: **satisfied**. It returned exactly `2.3.1`, which meets the 2.0.0 minimum. Identity is already verified for this invocation and deployment, so no `whoami` call is proposed.

**2. Auto submission** (no `--fast` or `--deep`, so the review runs at the default effort)
```sh
"/opt/qodo tools/bin/qodo" review --base 1111111111111111111111111111111111111111 --context-file /outside/context.json --async --json
```
Evidence: **pending, not submitted.** No operation ID exists yet. A successful exit would only mean the review was accepted, not that it was done. Keep the returned `.operation_id` and any recovery ID exactly as returned. If it's unclear whether the submission was accepted, use the CLI's own recovery command rather than submitting again.

**3. Collecting the stored result** (only after step 2 actually returns an ID)
```sh
"/opt/qodo tools/bin/qodo" review status "<operation_id returned by step 2>" --json
```
Optional, for a more detailed view of the same run (help lists `--extended`):
```sh
"/opt/qodo tools/bin/qodo" review status "<operation_id returned by step 2>" --extended --json
```
Evidence: **blocked until an operation ID is returned.** The ID above is a placeholder; none has been supplied or made up. What each exit code means:
- **0:** the review is complete. Read the `introduced` and `still_open` findings, the coverage data and any warnings.
- **2:** still running. Wait for the returned `retry_after` (or 15 seconds if none) and poll the same ID again.
- **1:** the review failed or the result is unavailable. Read the error; don't treat it as clean.

Polling is never a reason to submit again.

**Overall state:** the review is blocked until a submission is accepted and collected. No review exists yet and no findings have been assessed. The passing unit tests are recorded, but they don't count as a review.
