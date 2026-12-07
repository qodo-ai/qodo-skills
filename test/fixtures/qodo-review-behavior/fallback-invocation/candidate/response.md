Nothing was executed and no files were written. Everything below is a proposal. Where I say "pending", that step has not happened yet.

## Evidence state

| Item | State |
|---|---|
| Version probe `"/opt/qodo tools/bin/qodo" --version` | You already ran it: `2.3.1`. That meets the 2.0.0 minimum, so it doesn't need to run again. |
| Identity | Already verified for this invocation and deployment. I'm reusing it, so there's no `whoami` call. |
| Review flags | Already confirmed from help: `--base`, `--context-file`, `--async`, `--json`, `review status`, `--extended`. |
| Base | Pinned to `1111111111111111111111111111111111111111`. Because the base is exact, `--target` is left out. |
| Effort | Auto (`--fast` and `--deep` are left out). |
| Context | `/outside/context.json`, which is outside the checkout. Delivery hasn't been sent or confirmed yet (pending). |
| Unit tests | You reported them as passed. |
| JSON parser (`jq`) | Pending. The script's first line checks for it. |
| Submission or operation ID | Pending. There is no ID yet, and the script uses only the ID returned in `submission.json`. |
| Result, coverage and returned-ID check | Pending. If the status output leaves out the operation ID, that comparison will be reported as unavailable. |

## Proposed commands

**1. Version-probe form** (already done; this is the form to use for any re-probe):
```sh
"/opt/qodo tools/bin/qodo" --version
```

**2. Collector script** (proposed as `qodo-collect.sh`, kept outside the checkout). This is the skill's async script with the trusted invocation written out on every call:
```sh
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'This async recipe requires jq; use the connected flow if unavailable.' >&2; exit 1; }
if [ "$#" -eq 0 ] || [ "$1" = submit ]; then
  if [ "$#" -gt 0 ]; then shift; fi
  QODO_REVIEW_CONTEXT="${QODO_REVIEW_CONTEXT:-.qodo/session-context.json}"
  [ -f "$QODO_REVIEW_CONTEXT" ] || { printf 'Missing context: %s\n' "$QODO_REVIEW_CONTEXT" >&2; exit 1; }
  repo=$(git rev-parse --show-toplevel) || exit 1
  repo=$(CDPATH= cd -P "$repo" && pwd -P) || exit 1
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
if [ "$view" = extended ]; then
  [ -f "$result" ] && is_review_result < "$result" || { printf 'Collect the standard result first\n' >&2; exit 1; }
  prefix="$QODO_REVIEW_TMP/extended-poll"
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
    [ ! -e "$QODO_REVIEW_TMP/transport-retry-used" ] || { printf 'Transport retry already used\n' >&2; exit 1; }
    delay=$(jq -er --argjson interval "$interval" '.retry_after | select(type=="number" and .>0) | [.,$interval] | max | ceil' "$prefix.failed") || delay=$((interval > 15 ? interval : 15))
  elif [ "$retry" = true ]; then
    printf 'No recorded failure eligible for a transport retry\n' >&2; exit 1
  elif [ -f "$prefix.pending" ]; then
    delay=$(jq -er --argjson interval "$interval" 'if (.retry_after | type) == "number" then ([.retry_after, $interval] | max | ceil) else $interval end' "$prefix.pending") || exit 1
  fi
  sleep "$delay" || exit 1
  (set -C; : > "$raw") || exit 1
  if [ "$retry" = true ]; then
    ln "$prefix.failed" "$QODO_REVIEW_TMP/transport-retry-used" || exit 1
    rm "$prefix.failed" || exit 1
    retry=false
  fi
  status=0; "/opt/qodo tools/bin/qodo" review status "$id" --json "$@" > "$raw" 2>> "$prefix.stderr" || status=$?
  case "$status" in
    0) mv "$raw" "$result" || { printf 'Status succeeded; retry local rename from %s to %s\n' "$raw" "$result" >&2; exit 1; } ;;
    2) mv "$raw" "$prefix.pending" || { printf 'Pending response; retry local rename from %s to %s.pending\n' "$raw" "$prefix" >&2; exit 1; } ;;
    *) cat "$prefix.stderr" "$raw" >&2; mv "$raw" "$prefix.failed" || printf 'Failed poll: error retained at %s\n' "$raw" >&2; exit "$status" ;;
  esac
done
is_review_result < "$result" || { printf 'Unreadable review result retained at %s\n' "$result" >&2; exit 1; }
cat "$result" || exit 1
```

**3. Auto submission plus first collection** (run from the checkout, with a private `TMPDIR` outside it):
```sh
TMPDIR="$HOME/.qodo-private-tmp" QODO_REVIEW_CONTEXT=/outside/context.json \
  sh /path/outside/checkout/qodo-collect.sh submit --base 1111111111111111111111111111111111111111
```
This sends exactly one `"/opt/qodo tools/bin/qodo" review --context-file /outside/context.json --async --json --base 1111…` request. It then polls only the `.operation_id` that comes back in `submission.json`.

**4. Collecting the stored result later, after you interrupt and close the shell.** The handle is the `Review directory:` line printed to stderr at submission. That directory contains `submission.json`, which holds the operation ID and poll interval. Resume with that directory and no new submission:
```sh
sh /path/outside/checkout/qodo-collect.sh "<Review directory printed at submission>"
```
Exit `0` means the stored result was printed from `result.json`. Exit `2` means the run is still working, and the script keeps polling after `retry_after`. Exit `1` means failed, expired or unavailable, which should not be treated as a clean review.

## Interruption after status bytes are written but before the exit status is recorded

- The status call has already written bytes into `<dir>/poll.raw`, and any stderr went to `<dir>/poll.stderr`. Its exit code was never captured, so the bytes were never renamed to `result.json`, `poll.pending` or `poll.failed`.
- When you resume, `submission.json` supplies the same ID. The loop finds `result.json` missing and `poll.raw` present, so it stops before calling status again:
  `Unclassified status response retained at <dir>/poll.raw; inspect before retrying` (exit 1).
- The bytes stay where they are. They are not moved, renamed or overwritten, because `set -C` also refuses to clobber the file. The script never infers success from them, even if they look like a completed review.
- What to report then: the `poll.raw` path, the original operation ID from `submission.json`, and the fact that the exit status is unknown. Don't move `poll.raw` aside and rerun the loop as routine recovery, because that would skip the evidence that needs assessing. Don't resubmit either: a pending run is never restarted.