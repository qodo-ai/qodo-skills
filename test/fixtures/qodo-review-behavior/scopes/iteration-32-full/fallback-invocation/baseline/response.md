These are proposed commands only. I haven't run anything or written any files. The invocation is always the quoted trusted path, which keeps the space intact. Review depth is left on auto, so neither `--fast` nor `--deep` is passed.

**1. Version probe** (form only; it already returned `2.3.1`, so it doesn't need to be run again)
```sh
"/opt/qodo tools/bin/qodo" --version
```
Status: **done.** 2.3.1 meets the 2.x minimum. Identity is already verified for this invocation and deployment, so there's no `whoami` step.

**2. Auto submission**
```sh
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'jq unavailable: cannot safely extract operation ID; stop for connected flow.' >&2; exit 1; }
QODO_REVIEW_BASE=1111111111111111111111111111111111111111
QODO_REVIEW_CONTEXT=/outside/context.json
[ -f "$QODO_REVIEW_CONTEXT" ] || { printf '%s\n' "Missing $QODO_REVIEW_CONTEXT" >&2; exit 1; }
if ! submission="$("/opt/qodo tools/bin/qodo" review --base "$QODO_REVIEW_BASE" --context-file "$QODO_REVIEW_CONTEXT" --async --json)"; then printf '%s\n' "$submission" >&2; exit 1; fi
if ! id="$(printf '%s\n' "$submission" | jq -er '.operation_id | select(type == "string" and length > 0)')"; then printf '%s\n' "$submission" >&2; exit 1; fi
printf 'operation_id=%s\n' "$id"
```
Status: **pending.**
- It isn't known yet whether a JSON parser is installed. The script checks for `jq` first and stops if it's missing, rather than guessing at the ID with text matching.
- Exit 0 from the submission means the review was accepted, not that it finished.
- If acceptance is uncertain, the next step is the recovery command the CLI returns, using the same request. It must not be resubmitted.

**3. Collecting the stored result** (only with an ID that step 2 actually returned)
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
If more retained detail is needed, this is supported by the help output:
```sh
"/opt/qodo tools/bin/qodo" review status "$id" --extended --json
```
Status: **pending.** No operation ID exists yet and no review has completed.
- Exit `2` means wait for the returned `retry_after` (or 15 seconds if none is given), then poll the same operation again.
- Exit `1` means a failure. Read the error and follow the limited recovery steps. Don't assume the review came back clean, and don't restart it.

**Evidence state:**

| Item | State |
|---|---|
| Version 2.3.1 | Verified |
| Identity | Verified |
| Base SHA | Verified (remote) |
| Unit tests | Passed |
| Context file | Prepared; not yet sent |
| `jq` available | Not verified |
| Operation ID | None yet |
| Review result, findings, coverage | Pending |
