Commands proposed only; nothing has been run.

**1. Version probe (already done)**
```sh
"/opt/qodo tools/bin/qodo" --version
```
Evidence: returned exactly `2.3.1`, which meets the 2.0.0 minimum. Identity is verified for this invocation and deployment, so no new `whoami` call is needed. Help confirms the needed flags.

**2. Submission: auto effort (no `--fast`/`--deep`), pinned base, run under `sh`**
```sh
sh -c '
command -v jq >/dev/null 2>&1 || { printf "%s\n" "jq unavailable: stop and use connected flow" >&2; exit 1; }
[ -f /outside/context.json ] || { printf "%s\n" "missing /outside/context.json" >&2; exit 1; }
umask 077
hdir="${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review"
mkdir -p "$hdir" || exit 1
handle="$(mktemp "$hdir/op.XXXXXX")" || exit 1
rc=0
submission="$("/opt/qodo tools/bin/qodo" review --base 1111111111111111111111111111111111111111 --context-file /outside/context.json --async --json)" || rc=$?
printf "%s\n" "$submission" > "$handle.submission.json"
[ "$rc" -eq 0 ] || { printf "%s\n" "$submission" >&2; printf "Submission envelope kept: %s\n" "$handle.submission.json" >&2; exit "$rc"; }
id="$(printf "%s\n" "$submission" | jq -er ".operation_id | select(type == \"string\" and length > 0)")" || { printf "%s\n" "$submission" >&2; exit 1; }
printf "%s\n" "$id" > "$handle"
printf "Accepted operation: %s\nHandle file: %s\n" "$id" "$handle"
'
```

**3. Collecting the stored result (works on first run and after reopening a shell)**
```sh
sh -c '
handle="$1"
id="$(cat "$handle")" && [ -n "$id" ] || { printf "%s\n" "no operation ID in $handle" >&2; exit 1; }
tmp="$(mktemp -d "${TMPDIR:-/tmp}/qodo-review.XXXXXX")" || exit 1
trap "[ -d \"$tmp\" ] && rm -r -- \"$tmp\"" EXIT; trap "exit 130" INT; trap "exit 143" TERM
while :; do
  rc=0; "/opt/qodo tools/bin/qodo" review status "$id" --json > "$tmp/result.json" || rc=$?
  case "$rc" in
    0) cp "$tmp/result.json" "$handle.result.json" && cat "$handle.result.json"; break ;;
    2) delay=$(jq -r "if (.retry_after | type) == \"number\" and .retry_after > 0 then .retry_after else 15 end" "$tmp/result.json") || exit 1
       sleep "$delay" ;;
    *) cp "$tmp/result.json" "$handle.failure.json"; cat "$tmp/result.json" >&2; exit "$rc" ;;
  esac
done
' sh "<handle file printed by step 2>"
```
Optional extended view, once a result exists:
```sh
"/opt/qodo tools/bin/qodo" review status "$(cat "<handle file>")" --extended --json
```

**Recovering after an interrupt or closed shell:** the operation ID is saved outside the temp directory, so the cleanup trap can't delete it. To find it again, run `ls "${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review/"`, then rerun step 3 with that file. Don't submit again to resume polling.

**Evidence state**

| Item | State |
|---|---|
| Version 2.3.1 / identity / help flags | Verified |
| Snapshot ready, unit tests passed, context prepared | Stated by you; I haven't checked them |
| Base `1111…1111` | Pinned explicitly; with `--base` and no `--target`, the review may not link to a PR |
| jq available | Unverified. Step 2 stops if it's missing, and then the connected flow is the fallback |
| Operation ID | Pending. None exists until step 2 returns a non-empty `.operation_id` |
| Submission accepted | Pending. Exit 0 would mean accepted, not reviewed |
| Review result / findings / coverage | Pending. Only status exit 0 gives a completed result; 2 means still working; 1 means failed, expired or unavailable, never clean |
| Operation-ID match in result | Unknown until the result shows whether the status output includes the operation ID |
| Result retention | Pending. Collect within the returned `ttl` (about 1 hour after completion) |