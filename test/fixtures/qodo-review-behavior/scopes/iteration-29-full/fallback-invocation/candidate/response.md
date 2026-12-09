Nothing was run and no files were written. These are the proposed commands and the evidence each one is still waiting on. Every call uses the trusted invocation `"/opt/qodo tools/bin/qodo"`, space included.

**1. Version probe (unadorned)**
```sh
"/opt/qodo tools/bin/qodo" --version
```
- **Evidence:** you reported it returned exactly `2.3.1`. That meets the 2.0.0 minimum, so the review commands can go ahead.
- **Identity:** you said it's already verified for this invocation and deployment, so I wouldn't repeat `read whoami`.

**2. Auto-effort async submission**
```sh
"/opt/qodo tools/bin/qodo" review \
  --base 1111111111111111111111111111111111111111 \
  --context-file /outside/context.json \
  --async --json
```
- **Auto effort:** there's no `--fast` or `--deep`. This is an ordinary review with no request for a quick or thorough pass.
- **Base:** your verified remote base SHA is used directly, so no target lookup is needed.
- **Context file:** it sits outside the reviewed diff.
- **Pending:** the submission hasn't run yet, so no operation ID exists. If it exits 0, that only means the review was accepted, not finished. The operation ID must be read from the returned JSON's `.operation_id` (a non-empty string) and kept with the base, snapshot, scope and context.

**3. Collecting the stored result (only after step 2 returns an operation ID)**
```sh
"/opt/qodo tools/bin/qodo" review status <operation_id returned by step 2> --json
```
- **Pending:** this needs an ID that doesn't exist yet. Don't invent one, and don't use a run ID, review ID or PR URL in its place.
- **Exit codes:**
  - **0:** the review finished. Read the result, including warnings, `introduced`, `still_open`, `resolved` and `dismissed` findings, and the coverage and completeness fields.
  - **2:** it's still running or polling is throttled. Wait `retry_after` seconds (15 if none is given) and check the same ID again.
  - **1:** it failed, expired or is unavailable. Keep the error and follow the limited recovery steps. Never treat this as a passing review or start a new one.

Optional, for more retained detail on a finished result (your help output lists `--extended`):
```sh
"/opt/qodo tools/bin/qodo" review status <operation_id returned by step 2> --extended --json
```

**Overall state:** the version is compatible and identity is verified. Submission hasn't run, there's no operation ID, there's no result and no findings to assess. The review is still pending, not ready locally.
