Proposed commands follow. Nothing below has been run, and no files were written.

**1. Version probe** (the bare form, using the trusted invocation)
```sh
"/opt/qodo tools/bin/qodo" --version
```
Evidence state: **done.** It returned exactly `2.3.1`, which meets the 2.0.0 minimum. Identity is already verified for this invocation and deployment, so no `whoami` call is proposed. Help already advertises the flags used below.

**2. Auto submission and stored-result collection** (save as a POSIX script outside the repo and the reviewed diff, for example `qodo-collect.sh`. Run it with no arguments to submit once. Run it with the printed review directory as the only argument to resume.)
```sh
#!/bin/sh
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'jq unavailable; use the connected flow instead.' >&2; exit 1; }
case $# in
  0) QODO_REVIEW_CONTEXT=/outside/context.json
     [ -f "$QODO_REVIEW_CONTEXT" ] || { printf 'Missing context: %s\n' "$QODO_REVIEW_CONTEXT" >&2; exit 1; }
     QODO_REVIEW_TMP="$(mktemp -d "${TMPDIR:-/tmp}/qodo-review.XXXXXX")" || exit 1
     [ -n "$QODO_REVIEW_TMP" ] && [ -d "$QODO_REVIEW_TMP" ] || exit 1
     printf 'Review directory: %s\n' "$QODO_REVIEW_TMP" >&2 || exit 1
     "/opt/qodo tools/bin/qodo" review \
       --base 1111111111111111111111111111111111111111 \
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
  [ -e "$raw" ] && { printf 'Unclassified status response retained at %s; inspect before retrying\n' "$raw" >&2; exit 1; }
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
Proposed runs:
```sh
TMPDIR=<retained-private-dir> sh qodo-collect.sh                 # submit once
sh qodo-collect.sh <review-directory-printed-at-submission>     # resume collection
```

**3. Optional extended stored read** (from a new shell, using the ID read from the original receipt)
```sh
id=$(jq -er '.operation_id | select(type == "string" and length > 0)' "<review-directory>/submission.json") || exit 1
"/opt/qodo tools/bin/qodo" review status "$id" --extended --json > "<review-directory>/extended.json"
```

**Pending evidence state**
- **JSON parser:** not verified. The script's first line checks for `jq` and stops if it's missing. If it is missing, the fallback is a connected (non-async) run with the same base, context and auto effort, not a different async parser.
- **Submission:** not run. No operation ID exists yet, and no ID has been invented. The ID comes only from the nonempty `.operation_id` in `submission.json`. If the submission returns a review result directly, that receipt is the result and isn't polled.
- **Scope and effort:** working-tree review against the pinned base `1111…1111`. `--target` is left out because `--base` is exact. Auto effort, so neither `--fast` nor `--deep`.
- **Collection:** pending. Status exit 0 means a completed result to assess, 2 means wait for `retry_after` and poll the same ID, and 1 means read the error and follow bounded recovery. Never resubmit to poll.
- **Recovering the handle after closing the shell:** the handle is `<review-directory>/submission.json`, and the directory path is printed at submission. Set `TMPDIR` to a retained private location so the directory survives. If you interrupt during a status call, a `poll.raw` file may be left behind. The script will then stop until you inspect it, and won't overwrite it.
- **Result:** none yet. Coverage, findings and identity checks against the returned operation and snapshot are all unknown until a completed result is collected.