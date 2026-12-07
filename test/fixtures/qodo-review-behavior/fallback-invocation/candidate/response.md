Here is the proposed sequence. I haven't run anything or written any files.

**0. Version probe.** Already done: it returned exactly `2.3.1`, which meets the 2.0.0 minimum. Identity and help are also already confirmed for this invocation.

```sh
"/opt/qodo tools/bin/qodo" --version
```

**1. Check for jq and submit once.** This uses auto effort (no `--fast` or `--deep`), the pinned base, and runs in the background. The raw response and the operation ID are saved in a run directory that stays after the shell closes. The script prints that directory's path, so keep it.

```sh
set -u
umask 077
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'jq unavailable: stop the async path; use the connected flow instead.' >&2; exit 1; }
CTX=/outside/context.json
[ -f "$CTX" ] || { printf 'Missing context: %s\n' "$CTX" >&2; exit 1; }
STATE_ROOT="${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review"
mkdir -p "$STATE_ROOT" || exit 1
RUN_DIR="$(mktemp -d "$STATE_ROOT/run.XXXXXX")" || exit 1
printf 'Run state (retain this path): %s\n' "$RUN_DIR"
sub_status=0
"/opt/qodo tools/bin/qodo" review --base 1111111111111111111111111111111111111111 \
  --context-file "$CTX" --async --json > "$RUN_DIR/submission.json" || sub_status=$?
if [ "$sub_status" -ne 0 ]; then
  cat "$RUN_DIR/submission.json" >&2
  printf 'Submission exited %s; envelope retained at %s/submission.json. Do not resubmit; follow any returned recovery command.\n' "$sub_status" "$RUN_DIR" >&2
  exit 1
fi
id="$(jq -er '.operation_id | select(type == "string" and length > 0)' "$RUN_DIR/submission.json")" || {
  cat "$RUN_DIR/submission.json" >&2; printf '%s\n' 'No nonempty operation_id returned.' >&2; exit 1; }
printf '%s\n' "$id" > "$RUN_DIR/operation_id" || exit 1
printf 'Accepted review operation: %s\n' "$id"
```

**2. Collect the stored result.** Run this right after step 1. To resume in a new shell, set `RUN_DIR` to the printed path (or pick the newest with `ls -t "${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review"`). This step never submits again.

```sh
set -u
: "${RUN_DIR:?set RUN_DIR to the retained run-state path}"
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'jq unavailable' >&2; exit 1; }
id="$(cat "$RUN_DIR/operation_id")" && [ -n "$id" ] || { printf '%s\n' 'No retained operation ID' >&2; exit 1; }
while :; do
  status=0
  "/opt/qodo tools/bin/qodo" review status "$id" --json > "$RUN_DIR/status.json" || status=$?
  case "$status" in
    0) mv "$RUN_DIR/status.json" "$RUN_DIR/result.json" && cat "$RUN_DIR/result.json" || exit 1
       break ;;
    2) delay=$(jq -r 'if (.retry_after | type) == "number" and .retry_after > 0 then ((.retry_after + 0.999) | floor) else 15 end' "$RUN_DIR/status.json") || exit 1
       sleep "$delay" ;;
    *) cat "$RUN_DIR/status.json" >&2
       printf 'Status exited %s; envelope retained at %s/status.json\n' "$status" "$RUN_DIR" >&2
       exit "$status" ;;
  esac
done
```

**Optional: the more detailed view** of the same stored result. It doesn't change effort or run anything new.

```sh
"/opt/qodo tools/bin/qodo" review status "$(cat "$RUN_DIR/operation_id")" --extended --json
```

**Pending evidence:**
- **jq:** not yet checked. If it's missing, step 1 stops before submitting.
- **Submission:** not run, so it's unknown whether it would be accepted. If the submit call fails, its response is kept in `submission.json`. Use any recovery command it returns; don't submit again.
- **Operation ID:** none exists yet. Step 2 only uses the ID that step 1 actually receives and saves to `$RUN_DIR/operation_id`.
- **Result:** none yet. Exit 0 means the review completed. Exit 2 means it's still working, so the loop waits the returned delay and checks again. Exit 1 means it failed, expired or isn't available; that's a stop, not a pass. If the failure was a network or connection error, you get one more status check after the delay.
- **Retention:** results are kept for about an hour after completion, and the returned `ttl` field gives the actual time. Step 2 has to run inside that window.
- **Identity check:** if the status result doesn't echo the operation ID back, it can't be matched to the request. I'd report that as unverified rather than use a run ID or review ID in its place.
- **Coverage and findings:** these stay pending until a completed `result.json` exists and has been read.