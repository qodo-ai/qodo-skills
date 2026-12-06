These are proposed commands only. I ran nothing and wrote no files.

**1. Version check (already done)**
```sh
"/opt/qodo tools/bin/qodo" --version
```
Status: **done.** It returned exactly `2.3.1`, which meets the 2.0.0 minimum. Identity is already verified for this invocation and deployment, so no `whoami` call is needed.

**2. Submit the review (auto effort)**
```sh
"/opt/qodo tools/bin/qodo" review --base 1111111111111111111111111111111111111111 --context-file /outside/context.json --async --json
```
Status: **pending, not run.**
- Auto effort: no `--fast` or `--deep`, since this is an ordinary review.
- The verified base is passed exactly as given, so target discovery isn't needed.
- An exit code of 0 only means the review was accepted, not that it finished.
- The operation ID must come from the `.operation_id` field in this command's JSON output. No ID exists yet.

**3. Collect the stored result**
```sh
"/opt/qodo tools/bin/qodo" review status <operation_id returned by step 2> --json
```
Status: **blocked until step 2 returns an operation ID.** The placeholder must be replaced with that returned ID. I won't make one up.
- Exit 0 means the review is complete: read the full findings list (`introduced`, `still_open`, `resolved`, `dismissed`) and check whether coverage is complete.
- Exit 2 means it's still running: wait for the returned `retry_after` (or 15 seconds if none is given), then check the same ID again. Don't submit a new review.
- Exit 1 means it failed or the result is unavailable: keep the error output and follow the recovery steps. Never treat it as a clean review.

Optional, since help lists `--extended` (it only changes how the stored result is shown):
```sh
"/opt/qodo tools/bin/qodo" review status <operation_id returned by step 2> --extended --json
```
Status: **blocked on the same returned ID.**

No review result exists yet. Nothing has been submitted, collected, or reviewed.