Proposed commands, in order. Nothing was executed and no files were written.

**1. Version probe** (already done: returned exactly `2.3.1`, which meets the 2.0.0 minimum)
```sh
"/opt/qodo tools/bin/qodo" --version
```
State: **done**. No identity re-check is proposed, because the existing verification covers this invocation and deployment.

**2. Auto submission** (no `--fast` or `--deep`; the help doesn't list `--target`, so the verified remote base is passed literally)
```sh
"/opt/qodo tools/bin/qodo" review --base 1111111111111111111111111111111111111111 --context-file /outside/context.json --async --json
```
State: **pending, not submitted**. If it's accepted, it returns a JSON envelope whose non-empty string `.operation_id` is the only valid handle. Exit 0 means the review was accepted, not that it's finished. If acceptance is uncertain, I'd use only the recovery command the CLI returns, with the original request unchanged.

**3. Stored-result collection** (only after step 2 actually returns an ID)
```sh
"/opt/qodo tools/bin/qodo" review status <operation_id returned by step 2> --json
```
State: **blocked until an ID is returned**. No ID exists, so this can't run yet, and no made-up or substitute ID will be used.
- Exit `2` means it's still working: wait for the returned `retry_after` (15 seconds if none), then poll the same ID.
- Exit `0` means it's complete: read the findings, warnings and coverage completeness.
- Exit `1` means it failed, expired or isn't available: read the error and don't assume the review is clean.

If more retained detail is needed, there's an optional view that doesn't change review effort:
```sh
"/opt/qodo tools/bin/qodo" review status <operation_id returned by step 2> --extended --json
```

**Evidence state:**
- **Version:** verified at 2.3.1.
- **Identity:** verified.
- **Base:** remote base verified.
- **Unit tests:** passed.
- **Context file:** prepared at `/outside/context.json`, which is outside the reviewed diff. Whether the reviewer reads it isn't confirmed yet.
- **Operation ID:** none yet.
- **Review result:** none. No review has completed, so there are no findings yet.