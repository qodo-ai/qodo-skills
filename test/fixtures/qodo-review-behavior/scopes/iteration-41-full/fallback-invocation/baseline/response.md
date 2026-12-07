**Version probe** (already run; shown as the form to use)
```sh
"/opt/qodo tools/bin/qodo" --version
```
Evidence: **done**. It returned exactly `2.3.1`, which meets the ≥ 2.0.0 requirement. Identity is already verified for this invocation and deployment, and `review --help` shows the flags used below. No further preflight calls are proposed.

**1. Check for jq, then submit once (auto effort, so neither `--fast` nor `--deep`)**
```sh
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'jq unavailable: do not submit async; use the connected flow at the same effort.' >&2; exit 1; }
[ -f /outside/context.json ] || { printf '%s\n' 'Context file missing: /outside/context.json' >&2; exit 1; }
QODO_REVIEW_BASE=1111111111111111111111111111111111111111
QODO_REVIEW_STATE="${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review"
umask 077
mkdir -p "$QODO_REVIEW_STATE" || exit 1
set -C   # noclobber: never overwrite an earlier envelope or handle
sub_rc=0
"/opt/qodo tools/bin/qodo" review --base "$QODO_REVIEW_BASE" --context-file /outside/context.json --async --json \
  > "$QODO_REVIEW_STATE/submission.json" || sub_rc=$?
if [ "$sub_rc" -ne 0 ]; then
  cat "$QODO_REVIEW_STATE/submission.json" >&2
  printf '%s\n' 'Submission not confirmed. Use only the recovery command in this envelope; do not resubmit.' >&2
  exit "$sub_rc"
fi
id="$(jq -er '.operation_id | select(type == "string" and length > 0)' "$QODO_REVIEW_STATE/submission.json")" \
  || { cat "$QODO_REVIEW_STATE/submission.json" >&2; exit 1; }
printf '%s\n' "$id" > "$QODO_REVIEW_STATE/operation_id" || exit 1
printf 'Accepted operation: %s (saved in %s/operation_id)\n' "$id" "$QODO_REVIEW_STATE"
```

**2. Collect the stored result (safe to run again in a new shell after an interrupt)**
```sh
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'jq unavailable' >&2; exit 1; }
QODO_REVIEW_STATE="${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review"
id="$(cat "$QODO_REVIEW_STATE/operation_id")" && [ -n "$id" ] \
  || { printf '%s\n' 'No returned operation ID on record; nothing to collect.' >&2; exit 1; }
QODO_REVIEW_TMP="$(mktemp -d "${TMPDIR:-/tmp}/qodo-review.XXXXXX")" || exit 1
cleanup_qodo_review() { [ -n "${QODO_REVIEW_TMP:-}" ] && [ -d "$QODO_REVIEW_TMP" ] && rm -r -- "$QODO_REVIEW_TMP"; }
trap cleanup_qodo_review EXIT; trap 'exit 130' INT; trap 'exit 143' TERM
while :; do
  status=0
  "/opt/qodo tools/bin/qodo" review status "$id" --json > "$QODO_REVIEW_TMP/result.json" || status=$?
  case "$status" in
    0) cp "$QODO_REVIEW_TMP/result.json" "$QODO_REVIEW_STATE/result.$id.json" || exit 1
       cat "$QODO_REVIEW_TMP/result.json"; break ;;
    2) delay=$(jq -r 'if (.retry_after | type) == "number" and .retry_after > 0 then .retry_after else 15 end' "$QODO_REVIEW_TMP/result.json") || exit 1
       sleep "$delay" ;;
    *) cp "$QODO_REVIEW_TMP/result.json" "$QODO_REVIEW_STATE/failure.$id.json" 2>/dev/null
       cat "$QODO_REVIEW_TMP/result.json" >&2; exit "$status" ;;
  esac
done
```
Optional, after a completed result: `"/opt/qodo tools/bin/qodo" review status "$id" --extended --json`. This gives a more detailed view of the same run. It doesn't start a new review.

**Evidence state**

| Item | State |
|---|---|
| Version 2.3.1 (≥ 2.0.0) | Done |
| Identity for this invocation and deployment | Done (given) |
| Review flags in help | Done (given) |
| Relevant unit tests | Passed (given) |
| Base `1111…1111` | Pinned (given). Passed exactly as given; `--target` is left out so it can't change the base |
| Context `/outside/context.json` | Prepared (given). Step 1 checks the file exists; that it was delivered and read by the reviewer is unconfirmed |
| jq available | **Pending.** If it's missing, step 1 stops before submitting |
| Submission accepted | **Pending** |
| Operation ID | **Pending.** None exists yet. Step 2 only uses the ID that step 1 actually saves |
| Review result, coverage and findings | **Pending.** Nothing has been assessed |

To get the handle back after an interrupt, read `${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review/operation_id`. The full submission envelope is saved next to it as `submission.json`, so a recovery command is kept even if acceptance was uncertain. Then run step 2 again; it doesn't submit a new review. Stored results usually stay available for about an hour after completion, but the `ttl` the CLI returns is the real limit.