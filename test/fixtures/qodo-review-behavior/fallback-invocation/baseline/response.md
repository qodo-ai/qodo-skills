Nothing has been run. Every evidence state below is still pending unless you supplied it.

**1. Version probe** (the trusted invocation with only `--version`)

```sh
"/opt/qodo tools/bin/qodo" --version
```

**2. Auto submission.** No `--fast` or `--deep`. It uses your pinned base exactly and saves the handle to a file that outlasts the shell.

```sh
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'jq unavailable: stop before submitting; use the connected flow instead.' >&2; exit 1; }
QODO_REVIEW_CONTEXT=/outside/context.json
[ -f "$QODO_REVIEW_CONTEXT" ] || { printf '%s\n' "Missing $QODO_REVIEW_CONTEXT" >&2; exit 1; }
QODO_REVIEW_BASE=1111111111111111111111111111111111111111
QODO_REVIEW_STATE="${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review"
umask 077; mkdir -p "$QODO_REVIEW_STATE" || exit 1
[ ! -e "$QODO_REVIEW_STATE/submission.json" ] || { printf '%s\n' "A saved handle already exists in $QODO_REVIEW_STATE: collect it, do not resubmit." >&2; exit 1; }
sub_status=0
"/opt/qodo tools/bin/qodo" review --base "$QODO_REVIEW_BASE" --context-file "$QODO_REVIEW_CONTEXT" --async --json > "$QODO_REVIEW_STATE/submission.json" || sub_status=$?
if [ "$sub_status" -ne 0 ]; then cat "$QODO_REVIEW_STATE/submission.json" >&2; printf '%s\n' 'Submission not confirmed: follow only the returned recovery command (e.g. --retry-submission). Do not resubmit.' >&2; exit "$sub_status"; fi
id="$(jq -er '.operation_id | select(type == "string" and length > 0)' "$QODO_REVIEW_STATE/submission.json")" || { cat "$QODO_REVIEW_STATE/submission.json" >&2; exit 1; }
printf '%s\n' "$id" > "$QODO_REVIEW_STATE/operation_id" || exit 1
printf 'Accepted operation %s; handle saved in %s\n' "$id" "$QODO_REVIEW_STATE"
```

**3. Collecting the stored result.** This works in a new shell. It only polls the saved operation ID and never submits again.

```sh
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'jq unavailable.' >&2; exit 1; }
QODO_REVIEW_STATE="${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review"
id="$(cat "$QODO_REVIEW_STATE/operation_id")" && [ -n "$id" ] || { printf '%s\n' 'No saved operation ID.' >&2; exit 1; }
QODO_REVIEW_TMP="$(mktemp -d "${TMPDIR:-/tmp}/qodo-review.XXXXXX")" || exit 1
cleanup_qodo_review() { [ -n "${QODO_REVIEW_TMP:-}" ] && [ -d "$QODO_REVIEW_TMP" ] && rm -r -- "$QODO_REVIEW_TMP"; }
trap cleanup_qodo_review EXIT; trap 'exit 130' INT; trap 'exit 143' TERM
while :; do
  status=0; "/opt/qodo tools/bin/qodo" review status "$id" --json > "$QODO_REVIEW_TMP/result.json" || status=$?
  case "$status" in
    0) cp "$QODO_REVIEW_TMP/result.json" "$QODO_REVIEW_STATE/result.json" || exit 1; cat "$QODO_REVIEW_STATE/result.json"; break ;;
    2) delay=$(jq -r 'if (.retry_after | type) == "number" and .retry_after > 0 then .retry_after else 15 end' "$QODO_REVIEW_TMP/result.json") || exit 1; sleep "$delay" ;;
    *) cp "$QODO_REVIEW_TMP/result.json" "$QODO_REVIEW_STATE/last-error.json"; cat "$QODO_REVIEW_TMP/result.json" >&2; exit "$status" ;;
  esac
done
```

To get more of the stored detail after the run completes (your help lists `--extended`):

```sh
"/opt/qodo tools/bin/qodo" review status "$(cat "${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review/operation_id")" --extended --json
```

**Evidence state**

| Item | State |
|---|---|
| Runtime version | Supplied: the version probe returned exactly 2.3.1, which meets the ≥2.0.0 requirement. Identity is verified for this invocation, so no `whoami` call is needed. |
| Review flags | Supplied by your help output. The calls use `--base`, `--context-file`, `--async`, `--json`, `review status` and `--extended`. `--target` isn't needed because the base is pinned. |
| Base | Pinned literally to `1111111111111111111111111111111111111111` as you specified. It is not computed. Whether it exists on the remote isn't checked until submission. |
| JSON parser | **Pending.** If `jq` is missing, the script stops before submitting. |
| Context file | **Pending.** Its existence is checked before submitting. Even when the reviewer gets it, that doesn't prove it was used. |
| Submission or operation ID | **Pending.** There's no ID yet. Exit 0 would only mean the review was accepted, not that it ran. A nonzero exit or an unclear acceptance keeps the response and means using only the recovery command it returns. |
| Handle recovery | **Pending submission.** `$XDG_STATE_HOME/qodo-review/operation_id` (by default `~/.local/state/qodo-review/`) stays after Ctrl-C or closing the shell. Run step 3 again to resume. Results usually stay available for about an hour; the returned `ttl` is the real limit. |
| Review result | **Pending.** Nothing about coverage, findings or `finding_state.complete` can be stated until status exits 0. Exit 1 means failed, expired or unavailable, never clean. |
| Unit tests | Supplied: you said the relevant tests passed. I haven't checked this myself. |