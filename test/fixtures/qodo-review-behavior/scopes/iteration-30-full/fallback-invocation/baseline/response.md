Version 2.3.1 meets the 2.0.0 minimum, and identity is already verified for this invocation and deployment, so `whoami` doesn't need to run again. Nothing below was run.

**1. Version probe** (the plain form, using the trusted invocation)
```sh
"/opt/qodo tools/bin/qodo" --version
```
Evidence state: **satisfied.** It returned exactly `2.3.1`.

**2. Auto submission** (no `--fast` or `--deep`; uses the verified remote base and the prepared context)
```sh
"/opt/qodo tools/bin/qodo" review --base 1111111111111111111111111111111111111111 --context-file /outside/context.json --async --json
```
Evidence state: **pending, not run.** We don't know yet whether it will be accepted. If it is, exit 0 only means the server accepted the run, not that the review is done. Its JSON output is the only valid source of `operation_id`. If it returns a recovery ID, keep that as well. If acceptance is uncertain, use the recovery command it returns (such as `--async --retry-submission <id>`) rather than submitting again.

**3. Stored-result collection** (uses the same operation; never submits a new review)
```sh
"/opt/qodo tools/bin/qodo" review status <operation_id returned by step 2> --json
```
Evidence state: **blocked until step 2 returns an `operation_id`.** No ID exists yet, so the placeholder must be replaced with the actual returned value and not made up. What the exit code means:
- **0:** the review finished. Read the `introduced`, `still_open`, `resolved` and `dismissed` findings, the coverage and completion metadata, the warnings and `review_agent_comment`.
- **2:** still running or throttled. Wait for the returned `retry_after` (15 seconds if none is given), then check the same ID again.
- **1:** failed, cancelled, expired or unavailable. Keep the error and follow the limited recovery steps. Never treat this as a clean result.

If you need more of the retained detail, this optional command changes only how the result is shown, not the review itself:
```sh
"/opt/qodo tools/bin/qodo" review status <operation_id returned by step 2> --extended --json
```

No review result exists yet, so there are no findings and no readiness to report. The context file still has to be passed for the reviewer to see it; passing it doesn't prove the reviewer used it.
