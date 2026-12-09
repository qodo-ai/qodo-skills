I followed the qodo-review CLI async recipe. Nothing has been run or written. These are proposed commands only.

## Evidence state

| Item | State |
|---|---|
| Version probe `"/opt/qodo tools/bin/qodo" --version` | Done, as you reported: exactly `2.3.1`. That meets the 2.0.0 minimum, so no compatibility recovery is needed. |
| Identity | Verified, as you reported, for this invocation and deployment. No new `whoami` is proposed. |
| Review flags | Confirmed, as you reported: `--base`, `--target`, `--context-file`, `--async`, `--json`, `review status`, `--extended`. |
| JSON parser (`jq`) | **Not yet checked.** The collector checks it first and stops before submitting if it's missing. |
| Base | Pinned literally to `1111111111111111111111111111111111111111`. `--target` is left out because an exact base skips target selection. The pinned base may mean the review doesn't link to a PR. |
| Effort | Auto: neither `--fast` nor `--deep`. |
| Scope | Ordinary working-tree capture: staged, unstaged and eligible untracked files. Report it as a working-tree review. |
| Tests | Relevant unit tests passed, as you reported. |
| Submission and operation ID | **Pending.** No ID exists yet. The collector only uses a non-empty `.operation_id` it actually gets back. |
| Review result | **Pending.** No completed review exists. |

## 1. Version-probe form (already returned 2.3.1)

```sh
"/opt/qodo tools/bin/qodo" --version
```

## 2. Private directories outside the checkout

The repository root looks like your home directory, since git shows `../.aws/` as untracked. So `$HOME` can't hold the temp files. This uses a private directory under `/tmp`, which resolves to `/private/tmp`, outside the checkout.

```sh
mkdir -m 700 /tmp/qodo-review-private || exit 1
[ -O /tmp/qodo-review-private ] && [ ! -L /tmp/qodo-review-private ] || exit 1
mkdir -m 700 /tmp/qodo-review-private/bin /tmp/qodo-review-private/runs || exit 1
```

## 3. Create the collector (quoted here-document, full script)

```sh
cat > /tmp/qodo-review-private/bin/collect.sh <<'QODO_COLLECTOR_EOF'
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
QODO_COLLECTOR_EOF
```

## 4. Auto submission and collection

Run this from the repository root. Stderr is appended to a handle log so the review directory and operation ID survive a closed shell.

```sh
cd "$(git rev-parse --show-toplevel)" || exit 1
TMPDIR=/tmp/qodo-review-private/runs \
QODO_REVIEW_CONTEXT=/outside/context.json \
  sh /tmp/qodo-review-private/bin/collect.sh submit \
    --base 1111111111111111111111111111111111111111 \
  2>> /tmp/qodo-review-private/handles.log
echo "collector exit: $?"
cat /tmp/qodo-review-private/handles.log
```

- **If `jq` is missing:** the collector exits 1 before submitting. Nothing is sent, and you'd need the connected flow instead.
- **If the submission is accepted:** the log gets `Review directory: …/qodo-review.XXXXXX` and `Accepted review operation: <returned id>`. The collector then polls.
- **Exit codes:** 0 means a completed review was printed. Its location is the `Completed review file:` line, either `submission.json` if the review came back directly or `result.json`. Anything else is a stop to inspect.
- **If the status output doesn't include a returned operation ID:** report the identity comparison as unavailable. Don't substitute `meta.run.id`.

## 5. Recovering the handle after closing the shell

```sh
grep -E '^(Review directory|Accepted review operation):' /tmp/qodo-review-private/handles.log
sh /tmp/qodo-review-private/bin/collect.sh '<exact Review directory from the log>' \
  2>> /tmp/qodo-review-private/handles.log
```

On resume, the collector reads the ID and polling interval again from that directory's `submission.json`. It never uses whichever receipt is newest, and it doesn't submit again.

## 6. Interruption after status bytes are written, before the exit status is recorded

- **What's on disk:** the status output sits in `<dir>/poll.raw`, and its stderr is appended to `<dir>/poll.stderr`. The `status` value only existed in the dead shell, so the exit status is **unknown**.
- **What resume does:** the loop's first check, `[ -e "$raw" ]`, fires before any new redirection. It prints `Unclassified status response retained at <dir>/poll.raw; inspect before retrying` and exits 1. No status call is made.
- **The bytes are safe:** they are never truncated or overwritten. That first check runs before any write, and `set -C` (noclobber) would make `> "$raw"` refuse an existing file anyway. `poll.stderr` is only ever appended to.
- **Next step:** stop and report the `poll.raw` path, the original operation ID and the missing exit status. Don't treat the bytes as a success, even if they look like a completed review. Don't move the file aside and poll again as routine recovery, because that skips the evidence that needs assessing.
- **Clean cases:** if the interruption came after the rename to `poll.pending` (still working) or `result.json` (completed), resuming continues normally. It waits out the pending delay, or reads the completed result without polling.