I haven't run anything or written any files. Everything below is a proposal, and each step is marked with how much evidence it has so far.

## 1. Version probe

```sh
"/opt/qodo tools/bin/qodo" --version
```

**Evidence:** you reported this returned `2.3.1`, which meets the 2.0.0 minimum. Identity and help are verified for this invocation and deployment, so no `whoami` or `--help` call is needed.

## 2. Submit once and collect (POSIX script)

- **Run once with no arguments** to submit. It prints the review directory, which is your recovery handle.
- **To resume** after interrupting it or closing the shell, run it again with that directory as the only argument.
- **Keep the directory:** point `TMPDIR` at a private location that won't be cleaned up, so the directory survives a closed shell.

```sh
#!/bin/sh
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'This async recipe requires jq; use the connected flow if unavailable.' >&2; exit 1; }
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
  *) printf 'Expected no arguments, or the original review directory\n' >&2; exit 1 ;;
esac
receipt="$QODO_REVIEW_TMP/submission.json"
[ -f "$receipt" ] || { printf 'No confirmed receipt; inspect the original submission\n' >&2; exit 1; }
is_review_result() {
  jq -es 'length == 1 and (.[0] | type == "object" and (.findings | type) == "array" and .error == null)' >/dev/null
}
if is_review_result < "$receipt"; then
  cat "$receipt" || exit 1
  exit 0
fi
id=$(jq -er '.operation_id | select(type == "string" and length > 0)' "$receipt") || exit 1
printf 'Accepted review operation: %s\n' "$id" >&2
interval=$(jq -r '.poll_interval | if type == "number" and . > 0 then ceil else 15 end' "$receipt") || exit 1
result="$QODO_REVIEW_TMP/result.json"
raw="$QODO_REVIEW_TMP/poll.raw"
while [ ! -f "$result" ]; do
  if [ -e "$raw" ]; then
    printf 'Unclassified status response retained at %s (operation %s); exit status unknown, inspect before retrying\n' "$raw" "$id" >&2; exit 1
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

- **Effort:** auto, because the script passes neither `--fast` nor `--deep`.
- **Base:** your pinned SHA, passed literally with `--base`. `--target` is left out because an exact base skips target selection.
- **No resubmission:** `review status` uses only the `.operation_id` read from `submission.json`. The script never submits again to poll, and it never picks a receipt by how recent it is.

## 3. Resuming after an interruption

The handle is the printed directory. It holds `submission.json`, which contains the operation ID and poll interval. Resuming reads the ID from that file, not from anything in the closed shell.

What happens on resume depends on which files are in that directory:

| State when interrupted | What the resumed script does |
|---|---|
| `result.json` exists | Validates and prints it. No new poll. |
| Only `pending.json` exists | Waits for `retry_after` (or the interval), then polls the same ID again. |
| `poll.raw` exists (status output was written, but its exit status was never recorded) | Stops with exit 1 and reports the `poll.raw` path, the original ID and that the status is unknown. The bytes are left in place, not moved, deleted or overwritten. `set -C` and the existence check stop a new poll from truncating them. You inspect them by hand before any collection retry. |
| `submission.raw` exists but there is no `submission.json` | Stops with "No confirmed receipt". An operation may exist, so this needs the returned recovery path, not a new submission. |

## Evidence state

| Item | State |
|---|---|
| Runtime 2.3.1, identity, help flags | Supplied by you; accepted |
| Unit tests | Passed (as you stated) |
| jq availability | Not yet verified. The first line of the script checks it and stops if jq is missing. |
| `/outside/context.json` being valid UTF-8 with no BOM | Not yet verified |
| That the reviewer actually used the context | Not yet verified |
| Submission accepted and operation ID | Not available yet. No ID exists until a real receipt returns one. |
| Whether the status output's operation ID matches the one requested | Not available yet. If the status output leaves the ID out, I'll report that check as unavailable. |
| Review result, coverage and findings | Not available yet |