I haven't run any of these. Nothing has been submitted, so there is no operation ID or review result yet.

**1. Version probe (the form used)**
```sh
"/opt/qodo tools/bin/qodo" --version
```

**2. Submit once, auto effort (run once as a script with `sh`)**
```sh
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'jq unavailable: stop; use the connected flow instead' >&2; exit 1; }
mkdir -p "$HOME/.qodo-review-runs" || exit 1
RUN_DIR="$(mktemp -d "$HOME/.qodo-review-runs/run.XXXXXX")" || exit 1
printf 'RUN_DIR=%s\n' "$RUN_DIR" >&2
rc=0
"/opt/qodo tools/bin/qodo" review \
  --base 1111111111111111111111111111111111111111 \
  --context-file /outside/context.json \
  --async --json > "$RUN_DIR/submission.json" || rc=$?
if [ "$rc" -ne 0 ]; then
  cat "$RUN_DIR/submission.json" >&2
  printf 'Submission exit %s; receipt kept at %s/submission.json. Do not resubmit; use any returned recovery command.\n' "$rc" "$RUN_DIR" >&2
  exit "$rc"
fi
is_review_result() { jq -es 'length == 1 and (.[0] | type == "object" and (.findings | type) == "array" and .error == null)' >/dev/null; }
if is_review_result < "$RUN_DIR/submission.json"; then
  printf '%s\n' "$RUN_DIR/submission.json" > "$RUN_DIR/COMPLETE" || exit 1
  cat "$RUN_DIR/submission.json" || exit 1
  exit 0
fi
id="$(jq -er '.operation_id | select(type == "string" and length > 0)' "$RUN_DIR/submission.json")" \
  || { cat "$RUN_DIR/submission.json" >&2; exit 1; }
printf 'Accepted operation %s; receipt %s/submission.json\n' "$id" "$RUN_DIR" >&2
```

**3. Collect the stored result, and resume after an interrupt (run with `sh <script> "$RUN_DIR"`)**
```sh
RUN_DIR="${1:?pass the RUN_DIR printed at submission}"
command -v jq >/dev/null 2>&1 || exit 1
is_review_result() { jq -es 'length == 1 and (.[0] | type == "object" and (.findings | type) == "array" and .error == null)' >/dev/null; }
if [ -f "$RUN_DIR/COMPLETE" ]; then
  done_file="$(cat "$RUN_DIR/COMPLETE")" || exit 1
  if is_review_result < "$done_file"; then cat "$done_file" || exit 1; exit 0; fi
  printf 'Completion marker present but %s does not validate; kept, not polling\n' "$done_file" >&2; exit 1
fi
id="$(jq -er '.operation_id | select(type == "string" and length > 0)' "$RUN_DIR/submission.json")" || exit 1
interval="$(jq -r '.poll_interval | if type == "number" and . > 0 then ceil else 15 end' "$RUN_DIR/submission.json")" || exit 1
sleep "$interval" || exit 1
n=0
while :; do
  n=$((n + 1)); out="$RUN_DIR/status-$n.json"
  while [ -e "$out" ]; do n=$((n + 1)); out="$RUN_DIR/status-$n.json"; done
  rc=0; "/opt/qodo tools/bin/qodo" review status "$id" --json > "$out" || rc=$?
  case "$rc" in
    0) is_review_result < "$out" || { printf 'Unreadable result for %s kept at %s\n' "$id" "$out" >&2; exit 1; }
       printf '%s\n' "$out" > "$RUN_DIR/COMPLETE" || { printf 'Marker save failed; result kept at %s\n' "$out" >&2; exit 1; }
       cat "$out" || { printf 'Could not print the result; kept at %s\n' "$out" >&2; exit 1; }
       break ;;
    2) delay="$(jq -r --argjson interval "$interval" 'if (.retry_after | type) == "number" and .retry_after > 0 then ([.retry_after, $interval] | max | ceil) else $interval end' "$out")" || exit 1
       sleep "$delay" || exit 1 ;;
    *) cat "$out" >&2; printf 'Status exit %s for %s; kept at %s\n' "$rc" "$id" "$out" >&2; exit "$rc" ;;
  esac
done
```

**Optional, after completion:**
```sh
"/opt/qodo tools/bin/qodo" review status "$id" --extended --json > "$RUN_DIR/extended.json"
```

| Item | Evidence state |
|---|---|
| Version | You supplied it: the probe returned 2.3.1, which meets the 2.0.0 minimum |
| Identity, help and flags | You supplied them as verified for this invocation and deployment; no `whoami` call is proposed |
| Parser (`jq`) | Pending. If it's missing, both scripts stop before submitting or polling |
| Base | Pinned to `1111111111111111111111111111111111111111`. `--target` is left out, so the review may not link to a PR |
| Effort | Auto (no `--fast` or `--deep`) |
| Context | `/outside/context.json` is attached. Whether the reviewer actually reads it is unknown |
| Snapshot | Working-tree review. You said it's ready; nothing has checked it against the repository |
| Tests | You report the relevant unit tests passed. They are author-reported, not re-checked |
| Operation ID | Pending. It comes only from `submission.json` and is saved before polling starts |
| Recovering the handle | Pending. `RUN_DIR` is printed at submission and kept: no cleanup trap, and each status poll writes a new file. To resume, pass `RUN_DIR` to step 3; it reads the ID from the original receipt and never resubmits |
| Result | Pending. Only a status exit 0 with a valid result counts as complete. Exit 2 means still working. Any other exit is kept and reported, not treated as a pass |
| Retries | Not automatic. A status transport failure allows one manual retry of `review status` with the same ID, after the returned delay or 15 seconds |
| Returned operation ID check | Pending. If the status output doesn't include an operation ID, I'll report that check as unavailable |