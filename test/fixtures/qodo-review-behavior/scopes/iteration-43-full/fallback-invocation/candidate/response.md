I haven't run or written anything. Below are the proposed commands and the evidence each one still needs.

**1. Version probe (already satisfied)**
```sh
"/opt/qodo tools/bin/qodo" --version
```
It returned exactly `2.3.1`, which meets the 2.0.0 minimum. Identity is already verified for this invocation and deployment, so there's no `whoami` call. `review --help` lists every flag used below.

**2. Submit once and collect (one POSIX script, proposed name `qodo-collect.sh`)**

Run it with no arguments to submit. Run it with the printed directory to resume. The `--base` value is the pinned SHA written out literally, so there's no `--target` and no target discovery. Auto effort means neither `--fast` nor `--deep`.

```sh
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'jq unavailable; use the connected flow instead' >&2; exit 1; }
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

```sh
sh qodo-collect.sh                          # submit once
sh qodo-collect.sh /path/printed/at/submit  # resume after closing the shell
```

**3. Getting the handle back after closing the shell**
- The handle lives in the review directory, not in shell variables. On resume, the script reads `id` and `interval` back from `$dir/submission.json`. It never picks a receipt by which file is newest and never resubmits.
- If `TMPDIR` might be cleaned up, point it at a retained private directory outside the repo before submitting.
- If you interrupt before `submission.raw` is renamed, resume stops with "No confirmed receipt". In that case, inspect `submission.raw` for an `operation_id` or a recovery command. Don't submit again.

**4. Status bytes written before the exit status was recorded**

Each poll writes to `poll.raw`. `set -C` means it can only be created fresh, never overwritten. If you interrupt between the status call writing `poll.raw` and the `mv` that classifies it, those bytes stay in `poll.raw` untouched. On resume, the loop sees that `poll.raw` exists and does three things:
- It does **not** poll, overwrite or truncate the file.
- It prints `Unclassified status response retained at <dir>/poll.raw; inspect before retrying`.
- It exits 1.

The exit code is lost, so you classify the bytes by hand:
```sh
d=/path/printed/at/submit
jq -es 'length == 1 and (.[0] | type == "object" and (.findings | type) == "array" and .error == null)' < "$d/poll.raw" >/dev/null \
  && mv "$d/poll.raw" "$d/result.json"   # a complete result: keep it and resume to print it
```
- **If it's a complete result:** move it to `result.json` as shown. When you resume, the script validates it and prints it without polling again.
- **If it's empty, partial, pending or an error:** rename it aside rather than deleting it, e.g. `mv "$d/poll.raw" "$d/poll.raw.interrupted.1"`. Then resume. The next poll goes into a fresh `poll.raw` for the same operation ID.

**5. Optional extended read in another shell**
```sh
id=$(jq -er '.operation_id | select(type == "string" and length > 0)' "$d/submission.json") || exit 1
"/opt/qodo tools/bin/qodo" review status "$id" --extended --json
```

**Pending evidence state**

| Item | State |
|---|---|
| Version 2.3.1 ≥ 2.0.0, identity, help flags | Satisfied (from your input) |
| JSON parser (`jq`) | **Not yet verified.** The first line of the script checks it. If it's missing, the script stops and you'd use the connected flow, not a different effort level. |
| Pinned remote base `1111…1111` | Given by you. Whether the remote actually has it is shown only once submission succeeds. |
| Context at `/outside/context.json` | Prepared. Whether it was delivered shows in `meta.context` after completion. |
| Submission accepted / operation ID | **Pending.** None exists yet, and only the returned `.operation_id` will be used. |
| Operation and snapshot identity check | **Pending.** If the status output leaves out the returned operation ID, I'll report that check as unavailable. |
| Completed review, coverage (`finding_state.complete`, `meta.coverage.complete`) and findings | **Pending.** Acceptance (exit 0) only means accepted, not reviewed. Results are kept for about the returned `ttl`. |