## 0. Version probe

```sh
"/opt/qodo tools/bin/qodo" --version
```

## 1. Preflight and submission (one shell)

```sh
set -u; umask 077
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'jq unavailable: stop before submitting; the operation ID cannot be extracted safely.' >&2; exit 1; }
QODO_REVIEW_BASE=1111111111111111111111111111111111111111
QODO_REVIEW_CONTEXT=/outside/context.json
[ -f "$QODO_REVIEW_CONTEXT" ] || { printf '%s\n' "Missing $QODO_REVIEW_CONTEXT" >&2; exit 1; }
STATE="${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review/this-task"
mkdir -p "$STATE" || exit 1
# Never resubmit once a submission has been attempted
if [ -e "$STATE/submission.json" ] || [ -s "$STATE/operation_id" ]; then
  printf '%s\n' "Prior submission exists in $STATE; collect or recover it instead." >&2; exit 1
fi
sub_rc=0
"/opt/qodo tools/bin/qodo" review --base "$QODO_REVIEW_BASE" --context-file "$QODO_REVIEW_CONTEXT" --async --json > "$STATE/submission.json" || sub_rc=$?
printf '%s\n' "$sub_rc" > "$STATE/submission.rc.tmp" && mv "$STATE/submission.rc.tmp" "$STATE/submission.rc"
[ "$sub_rc" -eq 0 ] || { cat "$STATE/submission.json" >&2; exit "$sub_rc"; }
id="$(jq -er '.operation_id | select(type == "string" and length > 0)' "$STATE/submission.json")" || { cat "$STATE/submission.json" >&2; exit 1; }
printf '%s\n' "$id" > "$STATE/operation_id.tmp" && mv "$STATE/operation_id.tmp" "$STATE/operation_id"
```

- The command has no `--fast` or `--deep` flag, so it runs at auto effort. The base is your pinned SHA, used exactly.
- If you resume and `submission.json` exists but `operation_id` doesn't, don't submit again:
  - If `submission.rc` is `0`, run only the `jq` line and the line after it.
  - If `submission.rc` is missing or isn't `0`, acceptance is uncertain or failed. Use only the recovery command or ID returned in `submission.json` (for example `--retry-submission <id>`), with the original request.

## 2. Collect the stored result (works in a new shell)

```sh
set -u; umask 077
STATE="${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review/this-task"
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'jq unavailable' >&2; exit 1; }
id="$(cat "$STATE/operation_id")" && [ -n "$id" ] || { printf '%s\n' 'No returned operation ID recorded.' >&2; exit 1; }
for f in "$STATE"/result.rc0.json "$STATE"/failure.rc*.json; do
  [ -e "$f" ] && { printf '%s\n' "Already recorded: $f" >&2; cat "$f"; exit 0; }
done
# Bytes from an interrupted poll whose exit status was never recorded
[ -e "$STATE/poll.out" ] && mv "$STATE/poll.out" "$STATE/poll.orphan.$$"
trap 'exit 130' INT; trap 'exit 143' TERM
while :; do
  rc=0
  "/opt/qodo tools/bin/qodo" review status "$id" --json > "$STATE/poll.out" || rc=$?
  case "$rc" in
    0) mv "$STATE/poll.out" "$STATE/result.rc0.json" && cat "$STATE/result.rc0.json"; exit $? ;;
    2) mv "$STATE/poll.out" "$STATE/pending.rc2.json" || exit 1
       delay="$(jq -r 'if (.retry_after|type)=="number" and .retry_after>0 then .retry_after else 15 end' "$STATE/pending.rc2.json")" || exit 1
       sleep "$delay" ;;
    *) mv "$STATE/poll.out" "$STATE/failure.rc$rc.json"; cat "$STATE/failure.rc$rc.json" >&2; exit "$rc" ;;
  esac
done
```

Optional, once `result.rc0.json` exists, for a more detailed view of the same result:

```sh
"/opt/qodo tools/bin/qodo" review status "$(cat "$STATE/operation_id")" --extended --json
```

## What happens to the bytes after an interrupt

- **Where they are:** Status output only goes to `poll.out`. It only gets classified by one `mv` that puts the exit status in the file name (`result.rc0`, `pending.rc2`, `failure.rcN`). So output written before the exit status was recorded is still sitting in `poll.out`.
- **On resume:** The collector renames it to `poll.orphan.<pid>` and never parses it as a result, even if it looks complete. It's kept only as a diagnostic. Then it polls the same saved operation ID again. That's a status poll, not a new review or submission.
- **If retention has expired:** The new poll returns `1` (unavailable), which goes to `failure.rc1.json`. The review is then blocked. The orphan bytes don't count as a result.
- **A failure file stops later resumes.** A transport failure allows one more collection try, but only if you deliberately move that failure file aside.
- **Your handle** is `$STATE/operation_id`, plus `submission.json` for any recovery ID.

## Evidence state

| Item | State |
|---|---|
| Version 2.3.1 from the trusted invocation (meets the 2.0.0 minimum) | Supplied, not re-run |
| Identity and review flags in help | Supplied as verified |
| Whether `jq` is available | **Pending.** If missing, stop before submitting |
| `/outside/context.json` exists and is complete UTF-8 without a BOM | Pending |
| Pinned base exists on the remote | Taken from you, not checked |
| Submission accepted / operation ID | **Pending.** None exists yet |
| Context actually used by the reviewer | Pending. Being sent isn't proof it was read |
| Completed result, coverage, `finding_state.complete` | **Pending** |
| Findings (`introduced`, `still_open`, `resolved`, `dismissed`) | Pending |
| Unit tests | Passed, as you stated |
| Local readiness | Can't be claimed until a completed result has been assessed |