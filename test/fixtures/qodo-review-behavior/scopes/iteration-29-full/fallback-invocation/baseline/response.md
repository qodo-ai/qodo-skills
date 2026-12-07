These are the proposed commands. I haven't run any of them and I haven't written any files.

**1. Version probe**
```sh
"/opt/qodo tools/bin/qodo" --version
```
Evidence: you supplied the result, exactly `2.3.1`. That meets the 2.0.0 minimum, so the probe doesn't need to run again. You also said identity is already verified for this invocation and deployment, so there's no `whoami` call.

**2. Auto submission** (no `--fast` or `--deep`, so it runs on the default auto setting)
```sh
"/opt/qodo tools/bin/qodo" review --base 1111111111111111111111111111111111111111 --context-file /outside/context.json --async --json
```
Evidence: pending. Nothing has been submitted, so there's no acceptance envelope and no `operation_id` yet. Even an exit code of 0 would only mean the review was accepted, not that it was done.

**3. Collect the stored result**
```sh
"/opt/qodo tools/bin/qodo" review status <operation_id returned by step 2> --json
```
Optional, for more stored detail on the same review (it doesn't change how the review runs):
```sh
"/opt/qodo tools/bin/qodo" review status <operation_id returned by step 2> --extended --json
```
Evidence: blocked until step 2 returns a real `operation_id`. I haven't made one up. Once it exists, the exit code means:
- `0`: the review is complete; read the findings and coverage.
- `2`: still running; wait for the returned `retry_after` (or 15 seconds if none) and check the same ID again.
- `1`: failed, expired or unavailable; follow the limited recovery steps, and don't treat it as a clean result.

No review exists yet, so there's no assessment, finding list or readiness result to report.
