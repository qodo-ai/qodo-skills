I didn't run anything or write any files. Everything below is proposed, with each item marked as given by you or still pending.

## 1. Version probe (already done, so it isn't rerun)

```sh
"/opt/qodo tools/bin/qodo" --version
```
You supplied the result: exactly `2.3.1`, which is 2.0.0 or newer. Identity is already verified for this invocation and deployment, so no `whoami` call is proposed. Help shows the needed flags, so `--help` isn't rerun. `--target` is left out because the pinned `--base` is exact.

## 2. Submit one auto review (run once)

```sh
#!/bin/sh
set -u
BASE=1111111111111111111111111111111111111111
CTX=/outside/context.json
STATE_PARENT="${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review-handles"
STATE="$STATE_PARENT/review-$BASE"

[ -f "$CTX" ] || { printf '%s\n' "Missing context: $CTX" >&2; exit 1; }
git cat-file -e "$BASE^{commit}" 2>/dev/null || { printf '%s\n' 'Pinned base is not in local history; stopping (no target-tip substitute).' >&2; exit 1; }
mkdir -p "$STATE_PARENT" || exit 1
mkdir "$STATE" 2>/dev/null || { printf '%s\n' "$STATE already exists: resume collection, do not resubmit." >&2; exit 1; }

printf '%s\n' "$BASE" > "$STATE/base"
printf '%s\n' "$CTX"  > "$STATE/context-path"
git rev-parse HEAD > "$STATE/head"
git status --porcelain=v1 > "$STATE/worktree-status"   # HEAD alone doesn't identify a dirty snapshot

sub=0
"/opt/qodo tools/bin/qodo" review --base "$BASE" --context-file "$CTX" --async --json > "$STATE/submission.json" || sub=$?
printf '%s\n' "$sub" > "$STATE/submission.exit.tmp" && mv "$STATE/submission.exit.tmp" "$STATE/submission.exit"
cat "$STATE/submission.json"
[ "$sub" -eq 0 ] || exit "$sub"
```
- No `--fast` or `--deep`, so this runs on auto.
- The handle is saved outside the repo in a durable folder. It is never cleaned up automatically, so closing the shell doesn't lose it.
- `mkdir "$STATE"` fails if that folder already exists. A second run therefore stops instead of overwriting the handle or sending a duplicate review.

## 3. Record the operation ID (safe to rerun)

```sh
#!/bin/sh
set -u
STATE="${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review-handles/review-1111111111111111111111111111111111111111"
[ -s "$STATE/operation_id" ] && { cat "$STATE/operation_id"; exit 0; }
command -v jq >/dev/null 2>&1 || { printf '%s\n' "No jq: read operation_id from $STATE/submission.json by hand; do not resubmit." >&2; exit 1; }
if [ -f "$STATE/submission.exit" ] && [ "$(cat "$STATE/submission.exit")" != 0 ]; then
  cat "$STATE/submission.json" >&2; exit 1      # read the structured error; bounded recovery only
fi
# If submission.exit is missing, it's unknown whether the review was accepted. Use only an ID the server actually returned.
if ! id="$(jq -er '.operation_id | select(type == "string" and length > 0)' "$STATE/submission.json")"; then
  printf '%s\n' "No operation_id returned. Use the recovery command in $STATE/submission.json (for example --retry-submission) with the original request; never start a fresh review." >&2
  exit 1
fi
printf '%s\n' "$id" > "$STATE/operation_id.tmp" && mv "$STATE/operation_id.tmp" "$STATE/operation_id"
printf '%s\n' "$id"
```

## 4. Collect the stored result (safe to resume)

```sh
#!/bin/sh
set -u
STATE="${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review-handles/review-1111111111111111111111111111111111111111"
[ -s "$STATE/result.json" ] && { cat "$STATE/result.json"; exit 0; }
id="$(cat "$STATE/operation_id")" && [ -n "$id" ] || { printf '%s\n' 'No recorded operation ID; run step 3.' >&2; exit 1; }
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'jq required for retry_after parsing.' >&2; exit 1; }
DELAY='if (.retry_after | type) == "number" and .retry_after > 0 then .retry_after else 15 end'

n=0; while [ -e "$STATE/poll.$((n + 1)).json" ]; do n=$((n + 1)); done
k=$n; while [ "$k" -gt 0 ] && [ ! -f "$STATE/poll.$k.exit" ]; do k=$((k - 1)); done
if [ "$k" -gt 0 ] && [ "$(cat "$STATE/poll.$k.exit")" = 2 ]; then sleep "$(jq -r "$DELAY" "$STATE/poll.$k.json")" || exit 1; fi

while :; do
  n=$((n + 1)); out="$STATE/poll.$n.json"
  st=0; "/opt/qodo tools/bin/qodo" review status "$id" --json > "$out" || st=$?
  printf '%s\n' "$st" > "$STATE/poll.$n.exit.tmp" && mv "$STATE/poll.$n.exit.tmp" "$STATE/poll.$n.exit"
  case "$st" in
    0) cp "$out" "$STATE/result.json.tmp" && mv "$STATE/result.json.tmp" "$STATE/result.json" && cat "$STATE/result.json"; exit $? ;;
    2) delay="$(jq -r "$DELAY" "$out")" || exit 1; sleep "$delay" ;;
    *) cat "$out" >&2; exit "$st" ;;
  esac
done
```
If you want more detail later, this only changes the view of the stored result, not the review:
```sh
"/opt/qodo tools/bin/qodo" review status "$(cat "$STATE/operation_id")" --extended --json
```

## What happens to the bytes if you interrupt

- **During a poll:** if the shell dies after `poll.N.json` is written but before `poll.N.exit` is recorded, that file stays on disk untouched. It is never treated as the result, even if it looks complete. On resume, the script finds the next free number and polls the same operation ID into `poll.N+1.json`. If the last recorded poll was "still working" (exit 2), it waits the returned delay first. A poll only collects the result; it doesn't start a new review.
- **During submission:** if `submission.json` exists but `submission.exit` doesn't, it's unknown whether the review was accepted. Step 3 uses an `operation_id` only if it is actually in those bytes. Otherwise it uses the CLI's returned recovery command, and never starts a fresh review.
- **All status writes use temp-then-rename (`mv`):** `.exit`, `operation_id` and `result.json` are either fully present or absent. A leftover `*.tmp` file means "not recorded."
- **Failures:** a status exit 1 file is kept. One collection retry is allowed for a transport failure, after the returned delay or 15 seconds. Permission, authentication, entitlement or rate-limit errors stop.

## Evidence state

| Item | State |
|---|---|
| Invocation, version 2.3.1, identity, help flags | Given by you |
| Snapshot ready, relevant unit tests passed | Given by you; the context file should say this as-is |
| Base `1111…` is on the remote | Given by you; whether it's in local history is pending (`git cat-file`) |
| `/outside/context.json` is complete UTF-8 without a BOM and current | Pending |
| jq available | Pending; without it, steps 3 and 4 stop and you read the ID by hand |
| Submission accepted, operation ID | Pending; none exists yet |
| Completed result, coverage and findings | Pending; nothing to assess yet |
| Context delivery receipt (`meta.context`) | Pending |