These are proposed commands only. I haven't run anything or written any files, and every result except the version probe is still pending. `Q` below stands for `"/opt/qodo tools/bin/qodo"`, but every command spells it out in full, with quotes.

### 0. Version probe (result already in: 2.3.1)
```sh
"/opt/qodo tools/bin/qodo" --version
```
Identity and `--help` are already verified for this invocation, so no `whoami` or help call is proposed.

### 1. Parser probe (pending)
```sh
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'No jq: stop after submission; operation_id must be read from the saved envelope by hand.' >&2; exit 1; }
```

### 2. Auto submission, run once (pending)
Auto effort means no `--fast` or `--deep`. The base is the exact pinned SHA you gave. Everything goes into a state directory that survives closing the shell, and the `mkdir` refuses to run if that directory already exists, which prevents a second submission.
```sh
STATE="${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review/base-1111111111111111111111111111111111111111"
mkdir -p -- "${STATE%/*}" && mkdir -- "$STATE" || { printf '%s\n' 'State exists: resume, do not resubmit.' >&2; exit 1; }
[ -f /outside/context.json ] || { printf '%s\n' 'Missing context file.' >&2; exit 1; }
rc=0
"/opt/qodo tools/bin/qodo" review --base 1111111111111111111111111111111111111111 --context-file /outside/context.json --async --json > "$STATE/submission.json" || rc=$?
printf '%s\n' "$rc" > "$STATE/submission.rc.tmp" && mv -- "$STATE/submission.rc.tmp" "$STATE/submission.rc"
```

### 3. Record the handle, only from the returned envelope (pending: needs steps 1 and 2)
```sh
[ "$(cat "$STATE/submission.rc" 2>/dev/null)" = 0 ] || { cat "$STATE/submission.json" >&2; exit 1; }
jq -er '.operation_id | select(type == "string" and length > 0)' "$STATE/submission.json" > "$STATE/operation_id.tmp" \
  && mv -- "$STATE/operation_id.tmp" "$STATE/operation_id" || { cat "$STATE/submission.json" >&2; exit 1; }
```
If `submission.rc` is missing, it's unknown whether the review was accepted. Don't resubmit. Read `submission.json` for an `operation_id`, or for the recovery command it returned (such as `--retry-submission <id>`).

### 4. Collect the stored result (same script for the first run and every resume; pending)
```sh
STATE="${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review/base-1111111111111111111111111111111111111111"
id="$(cat "$STATE/operation_id")" && [ -n "$id" ] || exit 1
for a in "$STATE"/poll.*; do
  [ -d "$a" ] || continue
  case "$a" in *.interrupted) continue ;; esac
  [ -f "$a/rc" ] || mv -- "$a" "$a.interrupted"
done
n=$(ls -d "$STATE"/poll.* 2>/dev/null | wc -l | tr -d ' ')
while :; do
  n=$((n + 1)); a="$STATE/poll.$n"; mkdir -- "$a" || exit 1
  rc=0; "/opt/qodo tools/bin/qodo" review status "$id" --json > "$a/out" || rc=$?
  printf '%s\n' "$rc" > "$a/rc.tmp" && mv -- "$a/rc.tmp" "$a/rc"
  case "$rc" in
    0) cat "$a/out"; break ;;
    2) delay=$(jq -r 'if (.retry_after | type) == "number" and .retry_after > 0 then .retry_after else 15 end' "$a/out") || exit 1
       sleep "$delay" ;;
    *) cat "$a/out" >&2; exit "$rc" ;;
  esac
done
```
The state directory is never cleaned up automatically, so the handle and all output stay on disk.

### What happens to the status bytes if you're interrupted before the exit status is recorded
- **Before resuming:** `poll.N/out` holds the status output (for example `{"status":"running","retry_after":20}`, or even a full result), but `poll.N/rc` doesn't exist.
- **On resume:** the cleanup loop renames that folder to `poll.N.interrupted`. The bytes are kept for inspection but are never parsed, shown as the result, or used for the delay. Without an exit code they could be partial, and exit 0 vs 2 vs 1 can't be determined.
- **Next step:** the script runs a fresh `review status` for the same stored operation ID into `poll.N+1`. A status check is not a new review and is never a resubmission.
- **If the run has expired or is unavailable (exit 1):** report it as blocked and keep `operation_id` and `submission.json`. Don't start a new review.

### Evidence state
| Item | State |
|---|---|
| Version 2.3.1, identity, help flags | Already confirmed |
| jq available | Pending (step 1) |
| Submission accepted (exit 0) | Pending |
| Operation ID | Pending; only the value returned in `submission.json` is used |
| Completed result, coverage, findings | Pending; nothing has been collected or assessed |