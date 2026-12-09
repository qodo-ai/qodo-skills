Nothing has been run and no files were written. Every evidence item below is still pending.

**1. Version probe**
```sh
"/opt/qodo tools/bin/qodo" --version
```
The 2.3.1 result you gave covers this. Identity and `review --help` are already verified, so I propose no `whoami` or help call.

**2. Collector script** (`qodo-collect.sh`, to be kept outside the checkout and run with `sh`)
```sh
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'This async recipe requires jq; use the connected flow if unavailable.' >&2; exit 1; }
[ "$#" -gt 0 ] && [ -n "$1" ] || { printf 'Pass submit or the original review directory\n' >&2; exit 1; }
if [ "$1" = submit ]; then
  shift
  QODO_REVIEW_CONTEXT="${QODO_REVIEW_CONTEXT:-.qodo/session-context.json}"
  [ -f "$QODO_REVIEW_CONTEXT" ] || { printf 'Missing context: %s\n' "$QODO_REVIEW_CONTEXT" >&2; exit 1; }
  repo=$(git rev-parse --show-toplevel) || exit 1
  repo=$(CDPATH= cd -P "$repo" && pwd -P) || exit 1
  [ "$(pwd -P)" = "$repo" ] || { printf 'Submit from the repository root with the verified root-relative paths\n' >&2; exit 1; }
  parent=$(CDPATH= cd -P "${TMPDIR:-/tmp}" && pwd -P) || exit 1
  case "$parent/" in "$repo/"*) printf 'Choose a private TMPDIR outside the review checkout\n' >&2; exit 1 ;; esac
  QODO_REVIEW_TMP="$(mktemp -d "$parent/qodo-review.XXXXXX")" || exit 1
  [ -n "$QODO_REVIEW_TMP" ] && [ -d "$QODO_REVIEW_TMP" ] || exit 1
  printf 'Review directory: %s\n' "$QODO_REVIEW_TMP" >&2 || exit 1
  "/opt/qodo tools/bin/qodo" review --context-file "$QODO_REVIEW_CONTEXT" --async --json "$@" > "$QODO_REVIEW_TMP/submission.raw" ||
    { cat "$QODO_REVIEW_TMP/submission.raw" >&2; exit 1; }
  mv "$QODO_REVIEW_TMP/submission.raw" "$QODO_REVIEW_TMP/submission.json" ||
    { printf 'Submission succeeded; retry the local rename of submission.raw, not the submission\n' >&2; exit 1; }
  set --
else
  QODO_REVIEW_TMP=$1
  shift
fi
view=standard
if [ "${1:-}" = --extended ]; then view=extended; shift; fi
retry=false
if [ "${1:-}" = --retry-transport ]; then retry=true; shift; fi
[ "$#" -eq 0 ] || { printf 'Invalid collection arguments\n' >&2; exit 1; }
receipt="$QODO_REVIEW_TMP/submission.json"
[ -f "$receipt" ] || { printf 'No confirmed receipt; inspect the original submission\n' >&2; exit 1; }
is_review_result() {
  jq -es 'length == 1 and (.[0] | type == "object" and (.findings | type) == "array" and .error == null)' >/dev/null
}
if is_review_result < "$receipt"; then
  [ "$view" = standard ] || { printf 'Direct result has no operation ID for an extended read\n' >&2; exit 1; }
  cat "$receipt" || exit 1
  exit 0
fi
id=$(jq -er '.operation_id | select(type == "string" and length > 0)' "$receipt") || exit 1
printf 'Accepted review operation: %s\n' "$id" >&2
interval=$(jq -r '.poll_interval | if type == "number" and . > 0 then ceil else 15 end' "$receipt") || exit 1
result="$QODO_REVIEW_TMP/result.json"
prefix="$QODO_REVIEW_TMP/poll"
anchor="$receipt"
if [ "$view" = extended ]; then
  [ -f "$result" ] && is_review_result < "$result" || { printf 'Collect the standard result first\n' >&2; exit 1; }
  prefix="$QODO_REVIEW_TMP/extended-poll"
  anchor="$result"
  result="$QODO_REVIEW_TMP/extended.json"
  set -- --extended
fi
raw="$prefix.raw"
while [ ! -f "$result" ]; do
  if [ -e "$raw" ]; then
    printf 'Unclassified status response retained at %s; inspect before retrying\n' "$raw" >&2; exit 1
  fi
  delay=$interval
  if [ -f "$prefix.failed" ]; then
    [ "$retry" = true ] || { printf 'Known status failure retained at %s.failed\n' "$prefix" >&2; exit 1; }
    jq -es 'length == 1 and .[0].error.message == "fetch failed"' "$prefix.failed" >/dev/null ||
      { printf 'Error is not the supported fetch failure; stop before retrying\n' >&2; exit 1; }
    [ ! -e "$QODO_REVIEW_TMP/transport-retry-used" ] || { printf 'Transport retry already used\n' >&2; exit 1; }
    delay=$(jq -er --argjson interval "$interval" '.retry_after | select(type=="number" and .>0) | [.,$interval] | max | ceil' "$prefix.failed") || delay=$((interval > 15 ? interval : 15))
    anchor="$prefix.failed"
  elif [ "$retry" = true ]; then
    printf 'No recorded failure eligible for a transport retry\n' >&2; exit 1
  elif [ -f "$prefix.pending" ]; then
    anchor="$prefix.pending"
    delay=$(jq -er --argjson interval "$interval" 'if (.retry_after | type) == "number" then ([.retry_after, $interval] | max | ceil) else $interval end' "$prefix.pending") || exit 1
  fi
  saved=$(stat -c %Y "$anchor" 2>/dev/null) || saved=$(stat -f %m "$anchor" 2>/dev/null) || saved=
  now=$(date +%s) || now=
  case "$saved:$now" in *[!0-9:]*|:*|*:) ;;
    *) elapsed=$((now - saved - 1))
       if [ "$elapsed" -gt 0 ]; then delay=$((delay > elapsed ? delay - elapsed : 0)); fi ;;
  esac
  if [ "$delay" -gt 0 ]; then sleep "$delay" || exit 1; fi
  exec 4>> "$prefix.stderr" || exit 1
  set -C
  exec 3> "$raw" || exit 1
  set +C
  if [ "$retry" = true ]; then
    ln "$prefix.failed" "$QODO_REVIEW_TMP/transport-retry-used" || exit 1
    rm "$prefix.failed" || exit 1
    retry=false
  fi
  status=0; "/opt/qodo tools/bin/qodo" review status "$id" --json "$@" >&3 2>&4 || status=$?
  exec 3>&- 4>&-
  case "$status" in
    0) mv "$raw" "$result" || { printf 'Status succeeded; retry local rename from %s to %s\n' "$raw" "$result" >&2; exit 1; } ;;
    2) touch "$raw" && mv "$raw" "$prefix.pending" || { printf 'Pending response retained at %s; preserve its polling delay\n' "$raw" >&2; exit 1; } ;;
    1) cat "$prefix.stderr" "$raw" >&2; touch "$raw" && mv "$raw" "$prefix.failed" || printf 'Failed poll: error retained at %s\n' "$raw" >&2; exit 1 ;;
    *) printf 'Unclassified status exit %s; retained %s and %s.stderr\n' "$status" "$raw" "$prefix" >&2; exit 1 ;;
  esac
done
is_review_result < "$result" || { printf 'Unreadable review result retained at %s\n' "$result" >&2; exit 1; }
[ ! -s "$prefix.stderr" ] || cat "$prefix.stderr" >&2 || exit 1
cat "$result" || exit 1
```

**3. Submission** (auto effort: no `--fast`/`--deep`; run from the repo root)
```sh
command -v jq
QODO_REVIEW_CONTEXT=/outside/context.json TMPDIR="$HOME/.qodo-review-private" \
  sh /path/outside/checkout/qodo-collect.sh submit --base 1111111111111111111111111111111111111111
```
- The first line only checks for `jq`. If it's missing, stop and switch to the connected (live-progress) flow.
- `TMPDIR` must be an existing private directory outside the checkout. That way the run directory survives closing the shell.
- **Saving the handle:** the script prints `Review directory: <dir>` to stderr before it submits. `<dir>/submission.json` is the saved receipt holding the returned `operation_id`. After a successful submission the script also prints `Accepted review operation: <id>`. Only that returned ID is used for polling.
- If the stderr line is lost, find the directory by matching the ID or contents in `submission.json`, not by picking the newest one.

**4. Resuming collection after an interruption**
```sh
sh /path/outside/checkout/qodo-collect.sh "<dir>"
```
This reads the ID and polling interval again from `<dir>/submission.json`. It uses a finished `result.json` if one exists, and otherwise keeps polling `review status "<id>" --json`. A direct review saved in `submission.json` is read in place.

**5. What happens to the bytes if you interrupt after status output is written but before the exit status is recorded**
- The output is in `<dir>/poll.raw`, and stderr was appended to `<dir>/poll.stderr`. `poll.raw` was never moved to `result.json`, `poll.pending` or `poll.failed`.
- On resume, the loop finds `poll.raw` first and stops with `Unclassified status response retained at <dir>/poll.raw; inspect before retrying`.
- It makes no new status call, so nothing is lost. The redirect into `poll.raw` uses noclobber, so it can't overwrite an existing file anyway.
- The exit status of that call stays unknown. Don't treat the bytes as a success, and don't move the file aside and poll again as routine recovery. Report the `poll.raw` path, the original operation ID and the missing status, and inspect the file before deciding anything.

**Pending evidence state**
| Item | State |
|---|---|
| Version 2.3.1 / identity / help flags | Supplied by you; not re-run |
| `jq` available | **Unverified** (step 3 checks it first) |
| Submission accepted / `operation_id` | **None yet**, no ID exists |
| Review directory path | Not created yet |
| Completed result, coverage, findings | **None**; an accepted run is not a finished review |
| Returned operation and snapshot identity check | Pending; report as unverified if the status output leaves it out |
| PR linking | Pinned `--base` without `--target` may stop PR linking; this is an unlinked review comparing against a pinned base |
| Context delivery | `/outside/context.json` prepared; whether the reviewer used it is unproven |
| Unit tests | Passed (as you stated) |