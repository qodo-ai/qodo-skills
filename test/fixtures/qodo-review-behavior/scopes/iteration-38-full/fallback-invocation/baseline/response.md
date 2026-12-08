Nothing below has been run. These are proposed commands only.

**1. Version probe** (the bare form, using the trusted invocation)

```sh
"/opt/qodo tools/bin/qodo" --version
```

**2. Auto submission** (run as one POSIX `sh` script; it saves the handle to disk)

```sh
umask 077
QODO_STATE="${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review"
mkdir -p "$QODO_STATE" || exit 1
# Refuse to overwrite an existing handle (one active review per task)
[ ! -e "$QODO_STATE/submission.json" ] || { printf '%s\n' "Existing submission in $QODO_STATE; collect it instead." >&2; exit 1; }
QODO_REVIEW_BASE=1111111111111111111111111111111111111111   # explicitly pinned by user
QODO_REVIEW_CONTEXT=/outside/context.json
[ -f "$QODO_REVIEW_CONTEXT" ] || { printf '%s\n' "Missing $QODO_REVIEW_CONTEXT" >&2; exit 1; }
printf '%s\n' "$QODO_REVIEW_BASE" > "$QODO_STATE/base"
sub_status=0
"/opt/qodo tools/bin/qodo" review --base "$QODO_REVIEW_BASE" --context-file "$QODO_REVIEW_CONTEXT" --async --json \
  > "$QODO_STATE/submission.json" || sub_status=$?
# The raw output is kept even on failure; it may contain a submission-recovery ID
if [ "$sub_status" -ne 0 ]; then cat "$QODO_STATE/submission.json" >&2; exit "$sub_status"; fi
if command -v jq >/dev/null 2>&1; then
  id="$(jq -er '.operation_id | select(type == "string" and length > 0)' "$QODO_STATE/submission.json")" \
    || { cat "$QODO_STATE/submission.json" >&2; exit 1; }
  printf '%s\n' "$id" > "$QODO_STATE/operation_id"
  printf 'Accepted (not yet reviewed): %s\n' "$id"
else
  printf '%s\n' "jq unavailable: copy operation_id from $QODO_STATE/submission.json into $QODO_STATE/operation_id" >&2
  cat "$QODO_STATE/submission.json"; exit 1
fi
```

- There is no `--fast` or `--deep`, so the review runs in auto mode.
- There is no `--target`, because the exact base you pinned defines the comparison.

**3. Collecting the stored result** (separate script; works from a new shell)

```sh
QODO_STATE="${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review"
id="$(cat "$QODO_STATE/operation_id" 2>/dev/null)"
[ -n "$id" ] || { printf '%s\n' "No recorded operation ID in $QODO_STATE" >&2; exit 1; }
while :; do
  status=0
  "/opt/qodo tools/bin/qodo" review status "$id" --json > "$QODO_STATE/status.tmp" || status=$?
  case "$status" in
    0) mv "$QODO_STATE/status.tmp" "$QODO_STATE/result.json" && cat "$QODO_STATE/result.json"; break ;;
    2) delay=15
       if command -v jq >/dev/null 2>&1; then
         delay="$(jq -r 'if (.retry_after|type)=="number" and .retry_after>0 then .retry_after else 15 end' "$QODO_STATE/status.tmp")" || delay=15
       fi
       case "$delay" in ''|*[!0-9.]*) delay=15 ;; esac
       sleep "$delay" ;;
    *) mv "$QODO_STATE/status.tmp" "$QODO_STATE/failure.json"; cat "$QODO_STATE/failure.json" >&2; exit "$status" ;;
  esac
done
```

**Optional:** once the review is complete, this gives a more detailed view of the same result:

```sh
"/opt/qodo tools/bin/qodo" review status "$(cat "${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review/operation_id")" --extended --json
```

**Recovering after an interruption:** the operation ID is saved in `$QODO_STATE/operation_id`, and the raw submission output is in `submission.json`. If you stop polling and close the shell, run script 3 again. It polls the same operation and never submits a new review. Results normally stay available for about an hour after completion; the `ttl` field in the response is the real limit.

**Evidence state**

| Item | State |
|---|---|
| Version | Probe proposed. You reported an earlier result of exactly 2.3.1, which meets the 2.0.0 minimum. Not re-checked here. |
| Identity | You reported it verified for this invocation and deployment, so no `whoami` is proposed. |
| Help flags | You reported support for `--base`, `--context-file`, `--async`, `--json`, `review status` and `--extended`. |
| Unit tests | You reported that the relevant tests passed. |
| Base | `1111111111111111111111111111111111111111`, used exactly as given. I haven't checked that it exists on the remote. |
| Context file | `/outside/context.json` is outside the reviewed diff. I haven't checked that it exists or is valid UTF-8 without a BOM. |
| JSON parser | Not verified. If jq is missing, script 2 saves the output and stops so you can copy the ID by hand. Script 3 then waits the default 15 seconds between polls. |
| Operation ID | None yet. It will exist only after a real accepted submission. |
| Review result / findings | None. Pending. |
| Local readiness | Not established. |