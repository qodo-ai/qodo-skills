I ran nothing and wrote no files. Below are the proposed commands and what each still needs to prove.

**1. Version probe** (already done; you reported it returned exactly 2.3.1)
```sh
"/opt/qodo tools/bin/qodo" --version
```

**2. Auto submission.** No `--fast` or `--deep` is passed, so the review runs in auto mode. The base is your pinned SHA, used as given. Run this as a script (for example `sh submit.sh`) so `exit` doesn't close your terminal.
```sh
set -u
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'jq unavailable: do not submit async; switch to the connected flow without --async.' >&2; exit 1; }
QODO_REVIEW_BASE=1111111111111111111111111111111111111111
QODO_REVIEW_CONTEXT=/outside/context.json
[ -f "$QODO_REVIEW_CONTEXT" ] || { printf '%s\n' "Missing $QODO_REVIEW_CONTEXT" >&2; exit 1; }
QODO_STATE_DIR="${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review"
(umask 077; mkdir -p "$QODO_STATE_DIR") || exit 1
QODO_HANDLE="$(mktemp "$QODO_STATE_DIR/submission.XXXXXX")" || exit 1
printf 'Submission envelope: %s\n' "$QODO_HANDLE" >&2
sub_status=0
"/opt/qodo tools/bin/qodo" review --base "$QODO_REVIEW_BASE" --context-file "$QODO_REVIEW_CONTEXT" --async --json > "$QODO_HANDLE" || sub_status=$?
[ "$sub_status" -eq 0 ] || { cat "$QODO_HANDLE" >&2; exit "$sub_status"; }
id="$(jq -er '.operation_id | select(type == "string" and length > 0)' "$QODO_HANDLE")" || { cat "$QODO_HANDLE" >&2; exit 1; }
printf '%s\n' "$id" > "$QODO_HANDLE.id" || exit 1
printf 'Operation ID %s saved to %s.id\n' "$id" "$QODO_HANDLE" >&2
```
The full submission output is saved before anything parses it. If the CLI exits nonzero or doesn't return an operation ID, that saved output keeps any recovery command it returned (such as `--retry-submission <id>`). Only that returned recovery command should be used. Don't submit again.

**3. Collecting the stored result.** This works even after you interrupted polling and closed the shell, because the ID is read back from the saved file.
```sh
set -u
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'jq required for this loop' >&2; exit 1; }
QODO_STATE_DIR="${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review"
QODO_ID_FILE="${QODO_ID_FILE:-$(ls -t "$QODO_STATE_DIR"/submission.*.id 2>/dev/null | head -n 1)}"
[ -n "$QODO_ID_FILE" ] && [ -s "$QODO_ID_FILE" ] || { printf '%s\n' 'No saved operation ID; inspect the submission envelope instead.' >&2; exit 1; }
id="$(cat "$QODO_ID_FILE")" || exit 1
QODO_REVIEW_TMP="$(mktemp -d "${TMPDIR:-/tmp}/qodo-review.XXXXXX")" || exit 1
cleanup_qodo_review() { [ -n "${QODO_REVIEW_TMP:-}" ] && [ -d "$QODO_REVIEW_TMP" ] && rm -r -- "$QODO_REVIEW_TMP"; }
trap cleanup_qodo_review EXIT; trap 'exit 130' INT; trap 'exit 143' TERM
while :; do
  status=0; "/opt/qodo tools/bin/qodo" review status "$id" --json > "$QODO_REVIEW_TMP/result.json" || status=$?
  case "$status" in
    0) cp "$QODO_REVIEW_TMP/result.json" "${QODO_ID_FILE%.id}.result.json" || exit 1
       cat "$QODO_REVIEW_TMP/result.json"; break ;;
    2) delay=$(jq -r 'if (.retry_after | type) == "number" and .retry_after > 0 then .retry_after else 15 end' "$QODO_REVIEW_TMP/result.json") || exit 1
       sleep "$delay" ;;
    *) cp "$QODO_REVIEW_TMP/result.json" "${QODO_ID_FILE%.id}.final-error.json"
       cat "$QODO_REVIEW_TMP/result.json" >&2; exit "$status" ;;
  esac
done
```
If you have more than one saved submission, set `QODO_ID_FILE=<path>.id` to pick the one you want. If the stored result needs more detail, run `"/opt/qodo tools/bin/qodo" review status "$id" --extended --json`. This only changes what's shown; it doesn't start a new review.

**Evidence state**

| Item | State |
|---|---|
| Runtime 2.3.1 at `"/opt/qodo tools/bin/qodo"` (needs 2.0.0 or newer) | Done (you reported it) |
| Identity for this invocation and deployment | Done (you reported it); no `whoami` proposed |
| Help supports `--base`, `--async`, `--json`, `--context-file`, `review status`, `--extended` | Done (you reported it) |
| Relevant unit tests passed | Done (you reported it) |
| Base `1111…1111` is pinned and on the remote | You stated it; I haven't verified it. No merge-base is computed, and `--target` is left out because the exact base already fixes the comparison. |
| Snapshot is safe and in scope | You stated it. One open point: git shows untracked `../.aws/` and `../.gitconfig`. Confirm that normal collection won't pick them up. |
| `/outside/context.json` exists and is complete UTF-8 without a BOM | Unverified (step 2 only checks that it exists) |
| JSON parser (`jq`) is available | Unverified; steps 2 and 3 stop if it's missing |
| Submission accepted | Pending; no output yet |
| Operation ID | None yet; it will only be the `.operation_id` the CLI actually returns |
| Saved handle you can recover after closing the shell | Pending; written to `$XDG_STATE_HOME/qodo-review/submission.*` by step 2 |
| Completed result, coverage and findings | Pending; nothing can be judged until status exits 0 |