Nothing was run and no files were written. Qodo hasn't returned an operation ID or a review yet, so every command that needs one reads it from the saved submission receipt instead of a typed-in value.

## Commands that are already covered

```sh
"/opt/qodo tools/bin/qodo" --version
```
This was already run and returned exactly 2.3.1, which meets the 2.0.0 minimum. Identity is already verified for this invocation and deployment, so `read whoami` doesn't need to run again. The flags used below (`--base`, `--context-file`, `--async`, `--json`, `review status`, `--extended`) all appear in the help you described.

## Submit once, then collect the stored result

To submit, run the script with no arguments. To resume, run it with the review directory it printed as the only argument. Set `TMPDIR` to a private directory that survives closing the shell, not `/tmp` or a shared `.qodo/review.*` path. Also keep a copy of the `Review directory:` line, because that directory is the handle you'll need to recover the run.

```sh
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'jq unavailable; use the connected flow instead.' >&2; exit 1; }
case $# in
  0) QODO_REVIEW_CONTEXT=/outside/context.json
     [ -f "$QODO_REVIEW_CONTEXT" ] || { printf 'Missing context: %s\n' "$QODO_REVIEW_CONTEXT" >&2; exit 1; }
     QODO_REVIEW_TMP="$(mktemp -d "${TMPDIR:-/tmp}/qodo-review.XXXXXX")" || exit 1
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

This uses the default (auto) effort, so there's no `--fast` or `--deep`. There's also no `--target`, because the exact pinned base already decides what gets compared.

To read more detail later from another shell, use the ID from the original receipt. Shell variables from the script won't carry over:
```sh
id=$(jq -er '.operation_id | select(type == "string" and length > 0)' "<review-dir>/submission.json") &&
"/opt/qodo tools/bin/qodo" review status "$id" --extended --json
```

## What happens to the bytes if you interrupt after status output is written

- **Where they are:** they stay in `<review-dir>/poll.raw`. They were never moved to `result.json` or `pending.json`, because the script hadn't recorded the exit status yet.
- **When you resume** with `sh script.sh <review-dir>`: the script first rebuilds the ID and interval from `submission.json`, never from whichever file is newest. It then finds `poll.raw` and stops with exit 1: "Unclassified status response retained…". The `set -C` guard means a new poll can't overwrite or truncate those bytes, so nothing is lost or silently treated as a result.
- **How you classify them by hand** (the exit code is gone, so only the content can tell you):
  - If `is_review_result < poll.raw` passes, it's a complete result. Move it with `mv poll.raw result.json` and run the resume again. The script then validates it and prints it without polling.
  - If it's valid JSON showing the review is still working, with no error, move it with `mv poll.raw pending.json` and resume. The `retry_after` delay is still respected.
  - If it's truncated, unparseable or an error envelope, keep it under a new name (for example `poll.interrupted.1`) as evidence and read any error first. Then resume, which polls the same operation into a fresh `poll.raw`. Never resubmit just to poll.
- **If the interruption happened during submission instead** (before `submission.raw` was renamed to `submission.json`), resume stops with "No confirmed receipt". The run may still have been accepted, so don't submit again. Inspect `submission.raw` and use the recovery command it returns with the original request.

## Pending evidence

| Item | State |
|---|---|
| Version 2.3.1 | Already returned; compatible |
| Identity | Verified earlier; reused |
| Help flags | Confirmed |
| Unit tests | Passed, as you reported |
| `jq` available | **Pending**: the script's first line checks this; if it's missing, use the connected flow |
| Context delivery from `/outside/context.json` | **Pending**: a receipt won't prove the reviewer used it |
| Operation accepted, and its ID | **Pending**: none returned yet |
| Completed result, identities and coverage | **Pending**: none exists yet |
| Returned operation ID matching the requested one | **Pending**; if the status output leaves it out, report the match as unavailable |
| Results kept after completion | About one hour; the returned `ttl` is authoritative |