These are the proposed commands only. Nothing has been run and no files were written.

**1. Version probe (already done, returned exactly `2.3.1`)**
```sh
"/opt/qodo tools/bin/qodo" --version
```
Status: done. 2.3.1 meets the 2.0.0 minimum. Identity is already verified for this invocation and deployment, so no `whoami` call is proposed. The flags this needs are confirmed by help.

**2. Auto submission (ordinary review: neither `--fast` nor `--deep`)**
```sh
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'jq unavailable: do not submit async; use the connected flow instead.' >&2; exit 1; }
QODO_REVIEW_CONTEXT=/outside/context.json
[ -f "$QODO_REVIEW_CONTEXT" ] || { printf '%s\n' "Missing context file: $QODO_REVIEW_CONTEXT" >&2; exit 1; }
QODO_REVIEW_BASE=1111111111111111111111111111111111111111
if ! submission="$("/opt/qodo tools/bin/qodo" review --base "$QODO_REVIEW_BASE" --context-file "$QODO_REVIEW_CONTEXT" --async --json)"; then printf '%s\n' "$submission" >&2; exit 1; fi
if ! id="$(printf '%s\n' "$submission" | jq -er '.operation_id | select(type == "string" and length > 0)')"; then printf '%s\n' "$submission" >&2; exit 1; fi
printf 'operation_id=%s\n' "$id"
```
Status: not submitted.
- It's still unknown whether a JSON parser is available. The first line stops before submission if `jq` is missing, so nothing is sent unless the ID can be parsed safely.
- No operation ID exists yet. `$id` is set only from the ID the submission actually returns.
- Exit 0 from the submission only means the review was accepted, not that it ran. If acceptance is uncertain, the next step is the CLI's returned recovery command with this same request, not a new submission.

**3. Collect the stored result (uses the returned `$id` only)**
```sh
QODO_REVIEW_TMP="$(mktemp -d "${TMPDIR:-/tmp}/qodo-review.XXXXXX")"
cleanup_qodo_review() { [ -n "${QODO_REVIEW_TMP:-}" ] && [ -d "$QODO_REVIEW_TMP" ] && rm -r -- "$QODO_REVIEW_TMP"; }
trap cleanup_qodo_review EXIT; trap 'exit 130' INT; trap 'exit 143' TERM
while :; do
  status=0; "/opt/qodo tools/bin/qodo" review status "$id" --json > "$QODO_REVIEW_TMP/result.json" || status=$?
  case "$status" in
    0) cat "$QODO_REVIEW_TMP/result.json" || exit 1; break ;;
    2) delay=$(jq -r 'if (.retry_after | type) == "number" and .retry_after > 0 then .retry_after else 15 end' "$QODO_REVIEW_TMP/result.json") || exit 1
       sleep "$delay" ;;
    *) cat "$QODO_REVIEW_TMP/result.json" >&2; exit "$status" ;;
  esac
done
```
Optional, for more detail after completion:
```sh
"/opt/qodo tools/bin/qodo" review status "$id" --extended --json
```
Status: pending, with no result yet.
- Exit 0 gives the completed result. That result needs to be kept before the temporary directory is deleted.
- Exit 2 means still working: wait `retry_after` (or 15 seconds), then check the same ID again.
- Exit 1 means failed, expired or unavailable. Follow bounded recovery and never treat it as clean.
- None of these checks submits a new review.

**Evidence state**
- **Verified:** CLI version 2.3.1, identity, help flags, base `1111…1111`, snapshot ready, relevant unit tests passed.
- **Unverified:** whether `jq` is available, and whether `/outside/context.json` exists and is valid UTF-8 without a BOM.
- **Pending:** the operation ID, completion, coverage and complete findings, and the stored result.
