I loaded the qodo-review skill. Nothing below has been run and no files were written. Wherever the skill's commands say `qodo`, I used `"/opt/qodo tools/bin/qodo"`.

**Evidence state**

| Item | State |
|---|---|
| Version probe | Done: returned 2.3.1, which meets the 2.0.0 minimum. Not repeated. |
| Identity | Done for this invocation and deployment. Not repeated. |
| `review --help` flags | Done: `--base`, `--context-file`, `--async`, `--json`, `review status` and `--extended` are available. |
| JSON parser (`jq`) | **Not checked yet.** It's the collector's first line, and the collector stops if `jq` is missing. In that case, switch to the connected flow. Do not change the review depth. |
| Context file `/outside/context.json` | Said to be ready. The script only checks that it exists. You need to confirm it's complete UTF-8 with no BOM. |
| Base | Pinned to `1111111111111111111111111111111111111111` as you specified. Because the base is pinned, the review may not link to a PR. |
| Submission / operation ID | **Not submitted. There is no ID yet.** The only valid ID is the `operation_id` written to `submission.json` after a submission that exits 0. |
| Result | **None yet.** Exit 0 from the submission means the review was accepted, not that it was done. |

**0. Version-probe form (already returned 2.3.1)**
```sh
"/opt/qodo tools/bin/qodo" --version
```

**1. Set up a private directory outside the checkout**

Your git status shows `../.gitconfig`, so the repository root seems to be your home directory. This puts the run directory outside `$HOME`. If `mkdir` fails, the directory already exists, so check who owns it before using it.
```sh
umask 077
Q="/var/tmp/qodo-review-$(id -u)"
mkdir -m 700 "$Q" "$Q/bin" "$Q/runs" || exit 1
S="$Q/bin/qodo-collect.sh"
```

**2. Create the collector.** This is the skill's async recipe, with only the invocation substituted:
```sh
cat > "$S" <<'EOF'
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
  printf 'Completed review file: %s\n' "$receipt" >&2 || exit 1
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
    jq -es 'length == 1 and (.[0].error.message | . == "fetch failed" or . == "The operation was aborted due to timeout")' "$prefix.failed" >/dev/null ||
      { printf 'Not a recognized polling transport error; stop before retrying\n' >&2; exit 1; }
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
  set -C
  {
    if [ "$retry" = true ]; then
      if ! ln "$prefix.failed" "$QODO_REVIEW_TMP/transport-retry-used"; then
        rm "$raw" || printf 'Local cleanup failed; no status call was made: %s\n' "$raw" >&2
        exit 1
      fi
      retry=false
    fi
    status=0; "/opt/qodo tools/bin/qodo" review status "$id" --json "$@" || status=$?
  } 2>> "$prefix.stderr" > "$raw" || exit 1
  set +C
  case "$status" in
    0) mv "$raw" "$result" || { printf 'Status succeeded; retry local rename from %s to %s\n' "$raw" "$result" >&2; exit 1; } ;;
    2) touch "$raw" && rm -f "$prefix.failed" && mv "$raw" "$prefix.pending" ||
         { printf 'Pending response retained at %s; preserve its polling delay\n' "$raw" >&2; exit 1; } ;;
    1) cat "$prefix.stderr" "$raw" >&2; touch "$raw" && mv "$raw" "$prefix.failed" || printf 'Failed poll: error retained at %s\n' "$raw" >&2; exit 1 ;;
    *) printf 'Unclassified status exit %s; retained %s and %s.stderr\n' "$status" "$raw" "$prefix" >&2; exit 1 ;;
  esac
done
is_review_result < "$result" || { printf 'Unreadable review result retained at %s\n' "$result" >&2; exit 1; }
[ ! -s "$prefix.stderr" ] || cat "$prefix.stderr" >&2 || exit 1
printf 'Completed review file: %s\n' "$result" >&2 || exit 1
cat "$result" || exit 1
EOF
```

**3. Auto submission and collection in one run.** This leaves out `--fast` and `--deep` (that's auto) and uses the pinned base. Stderr goes to a log file so the handle is still there if the shell closes.
```sh
cd "$(git rev-parse --show-toplevel)" || exit 1
TMPDIR="$Q/runs" QODO_REVIEW_CONTEXT=/outside/context.json \
  sh "$S" submit --base 1111111111111111111111111111111111111111 \
  2>> "$Q/collector.log"
echo "collector exit: $?"
cat "$Q/collector.log"
```
The log line `Review directory: …` is written before the qodo call. Once `submission.json` exists, that directory is the handle: it holds the actual returned `operation_id`. The `Accepted review operation: <id>` line in the log is a readable copy of it.

**4. Resume collecting the stored result after closing the shell.** Do not pass `submit`, because that would start a new paid review.
```sh
Q="/var/tmp/qodo-review-$(id -u)"; S="$Q/bin/qodo-collect.sh"
grep '^Review directory: ' "$Q/collector.log"            # the single directory from step 3
grep '^Accepted review operation: ' "$Q/collector.log"   # the actual returned ID
D='<exact path from the Review directory line>'
sh "$S" "$D" 2>> "$Q/collector.log"; echo "collector exit: $?"
```
The resumed run reads the ID and poll interval from `$D/submission.json`, never from whichever receipt is newest. A leftover `poll.pending` just keeps the loop going with its stored delay. When it finishes, review the file named on the `Completed review file:` line. That's `result.json` for a polled review, or `submission.json` if the submission returned the review directly.

**What happens to the bytes if you interrupt after status output but before the exit status is recorded**
- The output of `review status` was being written into `$D/poll.raw`, and its stderr was appended to `$D/poll.stderr`. If the interrupt lands before the `case "$status"` branch, nothing gets renamed. `poll.raw` stays where it is, and the exit status (0, 1 or 2) is lost.
- On resume, the loop finds that `poll.raw` exists. It doesn't poll, sleep, truncate or move anything. It prints `Unclassified status response retained at $D/poll.raw; inspect before retrying` and exits 1. Noclobber (`set -C`) would also stop a new redirect from overwriting the file.
- The bytes are evidence of unknown status, not a result. Even if they look like a completed review, don't count them as one. Don't move them aside to rerun the loop, and don't use `--retry-transport`, because there's no confirmed transport failure. Look at them in place:
  ```sh
  cat "$D/poll.raw"; cat "$D/poll.stderr"
  ```
  The state to report is: the `poll.raw` path, the operation ID from `submission.json`, and "exit status unknown, collection blocked". Deciding what to do next needs your input.
- An interrupt at other points is harmless:
  - During `sleep`: there's no `poll.raw`, so resuming simply polls again.
  - After a successful `review status` but before the rename finished: retry only the reported local rename, not the status call.
