I haven't run any of these. Every call uses the trusted invocation, space included.

**1. Version probe**: done, returned `2.3.1` (2.0.0 or newer is required). Identity is already verified for this invocation and deployment.
```sh
"/opt/qodo tools/bin/qodo" --version
```

**2. Auto submission**: not run yet. No `--fast` or `--deep`, so the review runs on auto. It uses the verified remote base and the prepared context file.
```sh
"/opt/qodo tools/bin/qodo" review --base 1111111111111111111111111111111111111111 --context-file /outside/context.json --async --json
```
- **Still unknown:** whether the review is accepted, its `operation_id`, and the snapshot it records. An exit code of 0 only means the review was accepted, not that it finished.
- **Already known:** the relevant unit tests passed, and the base and context are set.
- **Unconfirmed:** that the reviewer actually read the context.

**3. Collect the stored result**: blocked until step 2 returns an operation ID.
```sh
"/opt/qodo tools/bin/qodo" review status <operation_id returned by step 2> --json
```
- **Still unknown:** no operation ID exists yet, so this can't run. It must use the ID that step 2 actually returns. Don't invent one, and don't submit a new review to check progress.
- **Exit codes:**
  - 0 means the review finished; read the findings and coverage.
  - 2 means it's still running; wait for the returned `retry_after` (or 15 seconds if none) and check the same ID again.
  - 1 means it failed or the result is unavailable; follow the limited recovery steps, and don't treat it as a clean review.
- **Optional, for more detail on the result:**
  ```sh
  "/opt/qodo tools/bin/qodo" review status <operation_id returned by step 2> --extended --json
  ```

**Overall:** pending. There's no review result, so there are no findings to report and the change can't yet be called ready.
