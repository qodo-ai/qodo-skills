Nothing below has been run and no files were written. The trusted invocation is written out in full, with its space, on every call. No operation ID exists yet. Each script reads the ID from what the submission actually returns.

**1. Version probe (unadorned form)**
```sh
"/opt/qodo tools/bin/qodo" --version
```

**2. Auto submission.** No `--fast` or `--deep` flag, so it uses auto. The base is the pinned SHA, written literally.
```sh
RUN="${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review/base-1111111"   # durable; never auto-deleted
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'jq unavailable: stop before submitting (no parser for the returned ID).' >&2; exit 1; }
[ -f /outside/context.json ] || { printf '%s\n' 'Missing /outside/context.json' >&2; exit 1; }
mkdir -p "$RUN" || exit 1
( set -C; : > "$RUN/submission.json" ) 2>/dev/null || { printf '%s\n' 'Already submitted: run the collector, do not resubmit.' >&2; exit 1; }
rc=0
"/opt/qodo tools/bin/qodo" review --base 1111111111111111111111111111111111111111 \
  --context-file /outside/context.json --async --json >| "$RUN/submission.json" 2> "$RUN/submission.err" || rc=$?
printf '%s\n' "$rc" > "$RUN/submission.rc.tmp" && mv "$RUN/submission.rc.tmp" "$RUN/submission.rc" || exit 1
[ "$rc" -eq 0 ] || { cat "$RUN/submission.json" "$RUN/submission.err" >&2; exit "$rc"; }
id="$(jq -er '.operation_id | select(type == "string" and length > 0)' "$RUN/submission.json")" || { cat "$RUN/submission.json" >&2; exit 1; }
printf '%s\n' "$id" > "$RUN/operation_id.tmp" && mv "$RUN/operation_id.tmp" "$RUN/operation_id"
```

**3. Collect the stored result.** The same script also resumes after an interruption or a closed shell.
```sh
RUN="${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review/base-1111111"
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'jq unavailable' >&2; exit 1; }
[ -s "$RUN/result.json" ] && { cat "$RUN/result.json"; exit 0; }
if [ -s "$RUN/operation_id" ]; then id="$(cat "$RUN/operation_id")"
elif [ "$(cat "$RUN/submission.rc" 2>/dev/null)" = 0 ]; then
  id="$(jq -er '.operation_id | select(type == "string" and length > 0)' "$RUN/submission.json")" || exit 1
  printf '%s\n' "$id" > "$RUN/operation_id.tmp" && mv "$RUN/operation_id.tmp" "$RUN/operation_id"
else
  printf '%s\n' 'Acceptance unconfirmed: inspect submission.json/.err for a returned recovery command; do not resubmit.' >&2; exit 1
fi
trap 'exit 130' INT; trap 'exit 143' TERM
n=1
while [ -e "$RUN/poll.$n.json" ]; do
  [ -e "$RUN/poll.$n.rc" ] || printf 'poll.%s.json has no recorded exit status: kept, not interpreted\n' "$n" >&2
  n=$((n + 1))
done
while :; do
  f="$RUN/poll.$n"; rc=0
  "/opt/qodo tools/bin/qodo" review status "$id" --json > "$f.json" 2> "$f.err" || rc=$?
  printf '%s\n' "$rc" > "$f.rc.tmp" && mv "$f.rc.tmp" "$f.rc" || exit 1
  case "$rc" in
    0) cp "$f.json" "$RUN/result.json.tmp" && mv "$RUN/result.json.tmp" "$RUN/result.json" && cat "$RUN/result.json"; break ;;
    2) delay="$(jq -r 'if (.retry_after|type)=="number" and .retry_after>0 then .retry_after else 15 end' "$f.json")" || exit 1
       sleep "$delay" ;;
    *) cat "$f.json" "$f.err" >&2; exit "$rc" ;;
  esac
  n=$((n + 1))
done
```
Optional, only after exit code 0 (your help lists `--extended`): `"/opt/qodo tools/bin/qodo" review status "$id" --extended --json`

**Recovering the handle after closing the shell:** the returned ID is saved in `$RUN/operation_id`, written in full and then renamed into place. The raw submission reply is kept too. Run script 3 again with the same `$RUN` and it continues polling that same ID. It never sends a new review, and a status poll doesn't count as another review.

**What happens to the status bytes if you interrupt after they're written but before the exit code is saved:** the output sits in `poll.N.json` with no `poll.N.rc` beside it. When you resume:
- The file stays on disk unchanged. It isn't deleted, overwritten, parsed or shown as a result.
- It isn't treated as finished, still running or failed, even if it looks like a complete result. Without its exit code it can't confirm anything.
- The collector prints a notice, skips to attempt N+1 and polls the same operation ID again. Only a poll with a saved exit code of 0 is copied to `result.json`.

**Evidence state**

| Item | State |
|---|---|
| Version 2.3.1 (2.0.0 or newer required) | Confirmed |
| Identity for this invocation and deployment | Confirmed |
| Needed flags in help | Confirmed |
| Unit tests | Passed (you stated this) |
| Base `1111…1111` on the remote | You stated it's pinned; I use it literally, not a merge-base |
| JSON parser (`jq`) | Pending. Script 2 stops before submitting if it's missing |
| Submission accepted and operation ID returned | Pending |
| Review result, findings, coverage and `finding_state.complete` | Pending. No review exists yet |
| Retry after a confirmed failure or uncertain acceptance | Only by the separate recovery steps. Script 3 stops on exit 1 and never resubmits |