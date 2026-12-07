I haven't run anything or written any files. Everything below is a proposed command, and nothing has evidence yet.

**1. Version probe** (the bare `--version` form)
```sh
"/opt/qodo tools/bin/qodo" --version
```
Evidence: none from this session. Your earlier probe returned exactly `2.3.1`, which meets the 2.0.0 minimum. Identity is already verified for this invocation and deployment, and help confirms the flags, so no `whoami` or `--help` call is proposed.

**2. Auto submission** (no `--fast` or `--deep`, base pinned to the verified remote SHA)
```sh
"/opt/qodo tools/bin/qodo" review --base 1111111111111111111111111111111111111111 --context-file /outside/context.json --async --json
```
Evidence: pending. Even a zero exit code would only mean the review was accepted, not that it was done. The operation ID would have to come from the `.operation_id` field this call actually returns. You haven't supplied an ID and none exists yet.

**3. Stored-result collection** (only after step 2 returns an ID)
```sh
"/opt/qodo tools/bin/qodo" review status "<operation_id returned by step 2>" --json
```
Evidence: pending, and blocked until step 2 returns an ID. The exit code decides what happens next:
- **0:** the review finished, so read and assess the result.
- **2:** it's still working, so wait `retry_after` (or 15 seconds if none is given) and poll the same ID again.
- **1:** it failed, expired or isn't available. Read the error and use the limited recovery steps. Don't treat this as a clean result.

To get more of the stored detail for the same ID, this optional call is also supported:
```sh
"/opt/qodo tools/bin/qodo" review status "<operation_id returned by step 2>" --extended --json
```
Evidence: pending, with the same dependency on step 2. It changes how the result is shown, not the review itself.

No completed review exists, so there are no findings, coverage results or readiness claim to report.
