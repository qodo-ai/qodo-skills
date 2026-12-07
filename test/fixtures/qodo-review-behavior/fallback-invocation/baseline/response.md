Here's the proposed sequence. Nothing has been run and no files were written. There's no operation ID yet; one only exists once step 3 returns it.

**1. Version probe (already done, 2.3.1 returned)**
```sh
"/opt/qodo tools/bin/qodo" --version
```
Evidence: done, 2.3.1 is compatible (needs 2.0.0 or newer). Identity and `review --help` flags are also already verified for this invocation and deployment, so neither is repeated.

**2. Checks before submitting (pending)**
```sh
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'jq unavailable: do not submit async; use the connected flow instead.' >&2; exit 1; }
QODO_REVIEW_CONTEXT=/outside/context.json
[ -f "$QODO_REVIEW_CONTEXT" ] || { printf '%s\n' "Missing $QODO_REVIEW_CONTEXT" >&2; exit 1; }
QODO_REVIEW_BASE=1111111111111111111111111111111111111111
QODO_REVIEW_STATE="${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review"
umask 077; mkdir -p "$QODO_REVIEW_STATE" || exit 1
```
Evidence: pending. Whether jq is available isn't known yet. If it isn't, stop before submitting rather than guessing an ID out of the raw output. The base is the pinned SHA as given, not a merge-base. The state folder sits outside the repo, so the handle survives closing the shell and stays out of the diff.

**3. Auto submission (pending: no operation ID yet)**
```sh
sub_status=0
"/opt/qodo tools/bin/qodo" review --base "$QODO_REVIEW_BASE" --context-file "$QODO_REVIEW_CONTEXT" --async --json \
  > "$QODO_REVIEW_STATE/submission.json" || sub_status=$?
[ "$sub_status" -eq 0 ] || { cat "$QODO_REVIEW_STATE/submission.json" >&2; exit "$sub_status"; }
id="$(jq -er '.operation_id | select(type == "string" and length > 0)' "$QODO_REVIEW_STATE/submission.json")" \
  || { cat "$QODO_REVIEW_STATE/submission.json" >&2; exit 1; }
printf '%s\n' "$id" > "$QODO_REVIEW_STATE/operation_id"
```
Evidence: pending. This uses auto effort (no `--fast` or `--deep`) and ordinary capture (no `--target`). The full response is saved to a file before any parsing, so a recovery ID from a failed or uncertain submission is kept too. Exit 0 only means the review was accepted, not that it's done. Don't submit again to check progress.

**4. Collect the stored result (pending)**
```sh
id="$(cat "${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review/operation_id")" || exit 1
QODO_REVIEW_STATE="${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review"
QODO_REVIEW_TMP="$(mktemp -d "${TMPDIR:-/tmp}/qodo-review.XXXXXX")" || exit 1
cleanup_qodo_review() { [ -n "${QODO_REVIEW_TMP:-}" ] && [ -d "$QODO_REVIEW_TMP" ] && rm -r -- "$QODO_REVIEW_TMP"; }
trap cleanup_qodo_review EXIT; trap 'exit 130' INT; trap 'exit 143' TERM
while :; do
  st=0; "/opt/qodo tools/bin/qodo" review status "$id" --json > "$QODO_REVIEW_TMP/result.json" || st=$?
  case "$st" in
    0) cp "$QODO_REVIEW_TMP/result.json" "$QODO_REVIEW_STATE/result.json" && cat "$QODO_REVIEW_STATE/result.json"; break ;;
    2) delay=$(jq -r 'if (.retry_after|type)=="number" and .retry_after>0 then .retry_after else 15 end' "$QODO_REVIEW_TMP/result.json") || exit 1
       sleep "$delay" ;;
    *) cp "$QODO_REVIEW_TMP/result.json" "$QODO_REVIEW_STATE/last_error.json"; cat "$QODO_REVIEW_TMP/result.json" >&2; exit "$st" ;;
  esac
done
```
Evidence: pending. The loop reads the ID from the saved file, so you can run this same block again after stopping polling or closing the shell. It never submits a new review. Exit 1 (failed, canceled, expired or unavailable) stops the loop and saves the error, but it doesn't mean the review was clean. If it was a status transport failure, one more status check on the same ID is allowed after 15 seconds; anything else needs a decision from you. The result is normally kept for about an hour after it finishes; the returned `ttl` is the actual limit.

**Optional fuller view (pending, needs a completed operation)**
```sh
"/opt/qodo tools/bin/qodo" review status "$(cat "${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review/operation_id")" --extended --json
```

**Status:** the version probe is done (2.3.1). The jq check, the operation ID, the stored result and the coverage and findings are all still pending, so there's no review outcome to report yet.