I didn't run anything or write any files. Everything below is a proposal, and no review result exists yet.

**Evidence state**

| Item | State |
|---|---|
| Version probe | You reported `2.3.1`, which meets the 2.0.0 minimum. I didn't run it again. |
| Identity and help flags | You reported both as verified. No `whoami` or `--help` call is proposed. |
| JSON parser (`jq`) | **Not checked yet.** The collector's first line checks for it and stops if it's missing. |
| Submission and operation ID | **None yet.** The ID will exist only after `submission.json` holds a real `.operation_id`. |
| Review result, coverage, whether context was delivered | **None yet.** These come from the completed result, including `meta.context`. |
| Comparison | Pinned base `1111111111111111111111111111111111111111` with `--base` and no `--target`. The review may not link to a PR. |
| Effort | Auto (neither `--fast` nor `--deep`). |

**1. Version probe (bare form)**
```sh
"/opt/qodo tools/bin/qodo" --version
```

**2. Private run directory and collector script, both outside the checkout**
```sh
umask 077
mkdir -m 700 /outside/qodo-run-1 /outside/qodo-run-1/tmp || exit 1
cat > /outside/qodo-run-1/collect.sh <<'EOF'
#!/bin/sh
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

**3. Submit with auto effort and the pinned base, then collect (run from the repository root)**
```sh
TMPDIR=/outside/qodo-run-1/tmp QODO_REVIEW_CONTEXT=/outside/context.json \
  sh /outside/qodo-run-1/collect.sh submit \
  --base 1111111111111111111111111111111111111111 \
  2>>/outside/qodo-run-1/collector.log
```
Watch progress from another terminal with `tail -f /outside/qodo-run-1/collector.log`. This calls `review status` only with the `.operation_id` from the real receipt.

**4. Recover the handle after closing the shell**

Because `TMPDIR` is private to this run, it contains only one `qodo-review.*` directory, so you don't have to pick one by date. The log also records it.
```sh
grep -E '^(Review directory|Accepted review operation):' /outside/qodo-run-1/collector.log
ls -d /outside/qodo-run-1/tmp/qodo-review.*
```
The ID and polling interval always come from that directory's `submission.json`.

**5. Resume collection**
```sh
sh /outside/qodo-run-1/collect.sh /outside/qodo-run-1/tmp/qodo-review.XXXXXX \
  2>>/outside/qodo-run-1/collector.log
```
Replace `XXXXXX` with the directory name from step 4.

- If `result.json` already exists, the script skips polling and prints it.
- If only `poll.pending` exists, it waits out the rest of the saved delay and polls the same ID again.

**What happens to the status bytes after an interruption**

Suppose the interruption comes after `review status` has written to `poll.raw` but before the script saves the exit code (`status=$?`) and sorts the file.

- **The file stays where it is.** It isn't renamed to `pending`, `failed` or `result.json`, and nothing deletes it. It may be complete or cut off partway.
- **Resuming doesn't touch it.** The script checks for `poll.raw` before it waits or calls status. It finds the file, prints `Unclassified status response retained at …/poll.raw; inspect before retrying` and exits with code 1.
- **No new status call happens,** so the bytes are never overwritten. As a second safeguard, `set -C` stops the shell from overwriting an existing file.
- **The exit status is still unknown.** Even if `poll.raw` looks like a completed review, it doesn't count as one. Don't rename or delete it and loop again, because that would discard the only copy of that response. Read it next to `poll.stderr`, and report its path, the original operation ID and the missing exit status.

Collection is blocked until you've looked at `poll.raw` and decided how to continue.