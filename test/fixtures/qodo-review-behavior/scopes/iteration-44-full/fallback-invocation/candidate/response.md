You asked for commands only, so nothing below has been run or written.

**1. Version probe (already done)**
```sh
"/opt/qodo tools/bin/qodo" --version
```
State: **verified**. It returned 2.3.1, which meets the 2.0.0 minimum. Identity and help flags are verified for this invocation, so no `whoami` or `--help` call is proposed.

**2. One-time setup (proposed)**
```sh
command -v jq >/dev/null 2>&1 && echo jq-present || echo jq-absent
mkdir -m 700 "$HOME/.qodo-review-runs"
```
- jq: **pending**. If it's absent, stop the async path and use the connected flow instead. Don't parse the JSON by hand.
- The run folder is outside the repo, so it survives closing the shell. Keep only this run in it.

**3. Submit-and-collect script (proposed `qodo-collect.sh`, kept outside the repo)**
```sh
#!/bin/sh
# No arguments: submit once. One argument: resume that run directory.
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'jq unavailable; use the connected flow, not async.' >&2; exit 1; }
case $# in
  0) QODO_REVIEW_CONTEXT=/outside/context.json
     [ -f "$QODO_REVIEW_CONTEXT" ] || { printf 'Missing context: %s\n' "$QODO_REVIEW_CONTEXT" >&2; exit 1; }
     QODO_REVIEW_TMP="$(mktemp -d "${TMPDIR:?set TMPDIR to the retained run dir}/qodo-review.XXXXXX")" || exit 1
     [ -n "$QODO_REVIEW_TMP" ] && [ -d "$QODO_REVIEW_TMP" ] || exit 1
     printf 'Review directory: %s\n' "$QODO_REVIEW_TMP" >&2 || exit 1
     "/opt/qodo tools/bin/qodo" review --base 1111111111111111111111111111111111111111 \
       --context-file "$QODO_REVIEW_CONTEXT" --async --json > "$QODO_REVIEW_TMP/submission.raw" ||
       { cat "$QODO_REVIEW_TMP/submission.raw" >&2; exit 1; }
     mv "$QODO_REVIEW_TMP/submission.raw" "$QODO_REVIEW_TMP/submission.json" || exit 1 ;;
  1) QODO_REVIEW_TMP=$1 ;;
  *) printf 'Expected no arguments or the original review directory\n' >&2; exit 1 ;;
esac
receipt="$QODO_REVIEW_TMP/submission.json"
[ -f "$receipt" ] || { printf 'No confirmed receipt; inspect the original submission\n' >&2; exit 1; }
is_review_result() {
  jq -es 'length == 1 and (.[0] | type == "object" and (.findings | type) == "array" and .error == null)' >/dev/null
}
if is_review_result < "$receipt"; then cat "$receipt" || exit 1; exit 0; fi
id=$(jq -er '.operation_id | select(type == "string" and length > 0)' "$receipt") || exit 1
printf 'Accepted review operation: %s\n' "$id" >&2
interval=$(jq -r '.poll_interval | if type == "number" and . > 0 then ceil else 15 end' "$receipt") || exit 1
result="$QODO_REVIEW_TMP/result.json"
raw="$QODO_REVIEW_TMP/poll.raw"
while [ ! -f "$result" ]; do
  if [ -e "$raw" ]; then
    printf 'Unclassified status response retained at %s; inspect before retrying\n' "$raw" >&2; exit 1
  fi
  delay=$interval
  if [ -f "$QODO_REVIEW_TMP/pending.json" ]; then
    delay=$(jq -er --argjson interval "$interval" 'if (.retry_after | type) == "number" then ([.retry_after, $interval] | max | ceil) else $interval end' "$QODO_REVIEW_TMP/pending.json") || exit 1
  fi
  sleep "$delay" || exit 1
  (set -C; : > "$raw") || exit 1
  status=0; "/opt/qodo tools/bin/qodo" review status "$id" --json > "$raw" || status=$?
  case "$status" in
    0) mv "$raw" "$result" || exit 1 ;;
    2) mv "$raw" "$QODO_REVIEW_TMP/pending.json" || exit 1 ;;
    *) cat "$raw" >&2; exit "$status" ;;
  esac
done
is_review_result < "$result" || { printf 'Unreadable review result retained at %s\n' "$result" >&2; exit 1; }
cat "$result" || exit 1
```
- Auto effort: there's no `--fast` or `--deep`. The exact `--base` means target discovery is skipped, so there's no `--target`.

**4. Run it**
```sh
TMPDIR="$HOME/.qodo-review-runs" sh /path/outside/repo/qodo-collect.sh          # submit once
sh /path/outside/repo/qodo-collect.sh "$HOME/.qodo-review-runs/qodo-review.XXXXXX"   # resume: printed directory
```
**Getting the handle back after closing the shell:** the handle is the printed run folder. Inside it, `submission.json` holds the real `.operation_id`. If you lose the printed path, the folder is the only `qodo-review.*` in `$HOME/.qodo-review-runs`. If there are several, match by the operation ID. Never pick one because it's the newest.

**5. If you're interrupted after status output is written but before the exit status is recorded**
- At that point `poll.raw` holds the bytes, and the script is killed before its `case` runs.
- When you resume, the script reads the operation ID and interval back from `submission.json`. It sees that `poll.raw` exists, prints `Unclassified status response retained at …/poll.raw; inspect before retrying`, and exits 1.
- The bytes stay exactly as they were. They aren't truncated, overwritten, moved or treated as a result. The `set -C` check also blocks any overwrite.
- The exit status is lost, and the file may be cut off partway. So don't treat it as a completed review, even if it looks like JSON with findings.
- Manual recovery (proposed):
  ```sh
  cat "$DIR/poll.raw"
  [ ! -e "$DIR/poll.unclassified.1" ] && mv "$DIR/poll.raw" "$DIR/poll.unclassified.1"
  sh /path/outside/repo/qodo-collect.sh "$DIR"
  ```
  This checks the same operation again into a fresh file. Nothing is resubmitted.
- If the new status check says the run is unavailable (results normally expire about an hour after completion), the review is blocked. Report the operation ID and the kept bytes, and don't resubmit automatically.
- Other interruption points are safe:
  - Killed after the result was saved: resuming validates and prints `result.json`.
  - Killed while waiting between checks: resuming continues as normal.
  - `submission.raw` exists but there's no `submission.json`: an operation may exist. Inspect it, and use the recovery command it returned instead of resubmitting.

**Evidence state**

| Item | State |
|---|---|
| Version 2.3.1, identity, help flags | Verified (given) |
| Remote base `1111…1111` is fetchable | You stated it; not checked here |
| jq available | Pending |
| Submission accepted and `.operation_id` | Pending. No ID exists yet |
| Context delivery (`meta.context.*`) | Pending until the result arrives |
| Completed result, coverage, findings | Pending. No review exists |
| Returned operation ID matches the requested one | Pending. The status output may not show it; if so, report it as unavailable |
| Optional extended details (`"/opt/qodo tools/bin/qodo" review status "$id" --extended --json`) | Not needed for normal collection |