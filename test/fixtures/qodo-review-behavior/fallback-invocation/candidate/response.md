Here are the three proposed commands. Nothing has been run, and no file was written.

**1. Version probe (bare form, trusted invocation)**
```sh
"/opt/qodo tools/bin/qodo" --version
```
Evidence state: **already satisfied.** This exact probe returned `2.3.1`, which meets the ≥ 2.0.0 requirement. Identity is already verified for this invocation and deployment, and help already lists the flags used below, so no `whoami` or `--help` call is proposed.

**2. Submission at auto effort (no `--fast`, no `--deep`)**
```sh
"/opt/qodo tools/bin/qodo" review \
  --base 1111111111111111111111111111111111111111 \
  --context-file /outside/context.json \
  --async --json
```
Evidence state: **pending, not run.**
- The base is the verified remote SHA, written out in full rather than left as a placeholder.
- The context file is outside the reviewed diff.
- This is the first review for this snapshot, since none exists yet.
- If it's accepted, it returns `operation_id`. That only means the server took the job; the review isn't done yet.
- No operation ID exists yet.

**3. Collecting the stored result (only after step 2 returns an ID)**
```sh
"/opt/qodo tools/bin/qodo" review status <operation_id returned by step 2> --json
```
Optional fuller view of the same result. This changes only how the result is shown, not the review depth:
```sh
"/opt/qodo tools/bin/qodo" review status <operation_id returned by step 2> --extended --json
```
Evidence state: **blocked until step 2 succeeds.** The placeholder stands for the real `operation_id` from step 2's JSON and must not be filled in any other way.
- **Still running:** poll the same ID again after the returned `retry_after`, or 15 seconds if none is given. Don't resubmit.
- **Status call fails on the network:** retry collection once.
- **Admission uncertain:** use only the recovery command the CLI returns, with the original request kept as it was.

Current outcome: the review hasn't run. No operation ID or findings exist, so nothing can be reported on coverage or readiness until step 3 returns a completed result.