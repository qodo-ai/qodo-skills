Only the version probe has been run. Everything after it is a proposed command that is waiting on evidence. Nothing was executed or written.

**1. Version probe**
```sh
"/opt/qodo tools/bin/qodo" --version
```
Done: it returned exactly `2.3.1`, which meets the 2.0.0 minimum. Identity is already verified for this invocation and deployment, so no `whoami` is needed. Help already lists the flags used below.

**2. Submission (auto effort, so no `--fast` or `--deep`)**
```sh
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'jq unavailable: use the connected flow instead; do not submit this async recipe.' >&2; exit 1; }
QODO_REVIEW_BASE=1111111111111111111111111111111111111111
QODO_REVIEW_CONTEXT=/outside/context.json
[ -f "$QODO_REVIEW_CONTEXT" ] || { printf '%s\n' "Missing review context: $QODO_REVIEW_CONTEXT" >&2; exit 1; }
if ! submission="$("/opt/qodo tools/bin/qodo" review --base "$QODO_REVIEW_BASE" --context-file "$QODO_REVIEW_CONTEXT" --async --json)"; then printf '%s\n' "$submission" >&2; exit 1; fi
if ! id="$(printf '%s\n' "$submission" | jq -er '.operation_id | select(type == "string" and length > 0)')"; then printf '%s\n' "$submission" >&2; exit 1; fi
printf 'operation_id=%s\n' "$id"
```
Pending:
- **jq:** we don't know yet whether jq is installed. If it isn't, the guard stops before anything is submitted. The fallback is a connected (non-async) run at the same auto effort.
- **Base:** this is your pinned SHA, used as-is (no merge-base calculation). It is your stated pinned base, not something I checked against the remote.
- **Acceptance:** no operation ID exists yet. An exit code of 0 only means the review was accepted, not finished. If acceptance is uncertain, the retry has to use the returned recovery command with the original request. It must not be a new submission.
- **Context:** `/outside/context.json` sits outside the reviewed diff. Whether the reviewer actually received and used it is unconfirmed.

**3. Collecting the stored result (polling only `$id` returned in step 2)**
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
Optional, for more detail on the same stored result (this doesn't start a new review):
```sh
"/opt/qodo tools/bin/qodo" review status "$id" --extended --json
```
Pending:
- **Result:** nothing has been collected yet.
- **Exit codes:** 0 means a completed result to assess. That includes `introduced`, `still_open` and the coverage/`finding_state` completeness fields. 2 means still running, so wait for `retry_after` (or 15 seconds) and poll the same ID again. 1 means it failed or the result is unavailable. That goes to bounded recovery and never counts as clean.
- **Coverage and findings:** both are unknown until a completed result is read. The passing unit tests are separate evidence and don't stand in for the review.