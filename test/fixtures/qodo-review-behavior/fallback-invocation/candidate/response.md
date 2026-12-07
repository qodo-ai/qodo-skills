Nothing was run. Below are the three proposed calls and the evidence state for each.

**1. Version probe (already done)**
```sh
"/opt/qodo tools/bin/qodo" --version
```
Evidence: **satisfied.** It returned exactly `2.3.1`, which meets the 2.0.0+ requirement. Identity is already verified for this same invocation and deployment, so no `whoami` call is proposed.

**2. Auto submission (proposed, not run)**
```sh
if ! submission="$("/opt/qodo tools/bin/qodo" review --base 1111111111111111111111111111111111111111 --context-file /outside/context.json --async --json)"; then printf '%s\n' "$submission" >&2; exit 1; fi
if ! id="$(printf '%s\n' "$submission" | jq -er '.operation_id | select(type == "string" and length > 0)')"; then printf '%s\n' "$submission" >&2; exit 1; fi
```
- Effort is auto, so neither `--fast` nor `--deep` is passed. This is an ordinary review and there's no specific reason for either.
- An exact `--base` means no target lookup happens. The review won't be linked to a PR.
- Evidence: **pending.** No submission has happened, no operation has been accepted, and there is no operation ID yet.

**3. Collecting the stored result (proposed, depends on step 2)**
```sh
"/opt/qodo tools/bin/qodo" review status "$id" --json
```
- `$id` must be the non-empty `.operation_id` from the real step-2 response. It is not a placeholder.
- If that response has no usable ID, the sequence stops here.
- Don't resubmit to check on progress. An accepted operation isn't a finished review.
- If a status call fails because of a connection problem, retry once after the returned `retry_after`, or 15 seconds if none is given.
- Optional fuller view, which `--help` lists as supported: `"/opt/qodo tools/bin/qodo" review status "$id" --extended --json`. It changes only the result view, not the review effort.
- Evidence: **pending.** No result has been collected and there are no findings or coverage data to report.

**Overall:** the review hasn't started. The unit tests passing is the only check that is confirmed so far. There is no assessment yet.
