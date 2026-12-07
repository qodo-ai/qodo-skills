Nothing has been run and no files were written. No operation ID, result or findings exist yet.

**1. Version probe** (shown as requested; it already returned `2.3.1`, which meets the 2.0.0 minimum):
```sh
"/opt/qodo tools/bin/qodo" --version
```

**2. Check for a JSON parser, then submit once at auto effort.** Run this with `sh`, not pasted into your login shell, because its `exit` calls would close that shell.
```sh
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'jq unavailable: stop, do not submit async; use the connected flow instead.' >&2; exit 1; }
[ -f /outside/context.json ] || { printf '%s\n' 'Missing context: /outside/context.json' >&2; exit 1; }
# Durable per-run directory. There is deliberately no cleanup trap, so it survives closing the shell.
QODO_RUN_DIR="$(mktemp -d "$HOME/qodo-review-run.XXXXXX")" || exit 1
printf 'Run directory (record this): %s\n' "$QODO_RUN_DIR" >&2
rc=0
"/opt/qodo tools/bin/qodo" review --base 1111111111111111111111111111111111111111 \
  --context-file /outside/context.json --async --json > "$QODO_RUN_DIR/submission.json" || rc=$?
if [ "$rc" -ne 0 ]; then cat "$QODO_RUN_DIR/submission.json" >&2; printf 'Receipt kept at %s/submission.json\n' "$QODO_RUN_DIR" >&2; exit "$rc"; fi
if jq -es 'length == 1 and (.[0] | type == "object" and (.findings | type) == "array" and .error == null)' "$QODO_RUN_DIR/submission.json" >/dev/null; then
  cat "$QODO_RUN_DIR/submission.json" || exit 1; exit 0   # a recovered submission returned the result itself
fi
id="$(jq -er '.operation_id | select(type == "string" and length > 0)' "$QODO_RUN_DIR/submission.json")" || { cat "$QODO_RUN_DIR/submission.json" >&2; exit 1; }
printf 'Accepted review operation: %s (receipt: %s/submission.json)\n' "$id" "$QODO_RUN_DIR" >&2
```

**3. Collect the stored result.** Use this both right after step 2 and to resume after an interrupt or a closed shell. To resume, set `QODO_RUN_DIR` to the path that step 2 printed. Don't pick a directory just because it's the newest one.
```sh
QODO_RUN_DIR="${QODO_RUN_DIR:?set to the run directory printed at submission}"
id="$(jq -er '.operation_id | select(type == "string" and length > 0)' "$QODO_RUN_DIR/submission.json")" || exit 1
interval="$(jq -r '.poll_interval | if type == "number" and . > 0 then ceil else 15 end' "$QODO_RUN_DIR/submission.json")" || exit 1
while :; do
  sleep "$interval" || exit 1
  st=0; "/opt/qodo tools/bin/qodo" review status "$id" --json > "$QODO_RUN_DIR/status.json" || st=$?
  case "$st" in
    0) jq -es 'length == 1 and (.[0] | type == "object" and (.findings | type) == "array" and .error == null)' "$QODO_RUN_DIR/status.json" >/dev/null \
         || { printf 'Unreadable result for %s; kept at %s/status.json\n' "$id" "$QODO_RUN_DIR" >&2; exit 1; }
       cat "$QODO_RUN_DIR/status.json" || { printf 'Could not print the result; kept at %s/status.json\n' "$QODO_RUN_DIR" >&2; exit 1; }
       break ;;
    2) d="$(jq -r --argjson i "$interval" 'if (.retry_after | type) == "number" and .retry_after > 0 then ([.retry_after, $i] | max | ceil) else $i end' "$QODO_RUN_DIR/status.json")" || exit 1
       sleep "$d" || exit 1 ;;
    *) cat "$QODO_RUN_DIR/status.json" >&2; exit "$st" ;;
  esac
done
```
If you want more retained detail, add this optional view after completion. It doesn't change effort or execution, and your help output lists the flag:
```sh
"/opt/qodo tools/bin/qodo" review status "$id" --extended --json
```

**What's confirmed and what's still pending**
- **Confirmed by you:** the version is `2.3.1` (compatible), identity is verified for this invocation, help lists the needed flags, the snapshot is ready, relevant tests passed, and the base is pinned. Because the base is pinned, the commands use `--base` and leave out `--target`.
- **Pending:** whether `jq` is on PATH. If it isn't, the sequence stops before submitting.
- **Pending:** whether `/outside/context.json` is current, complete UTF-8 without a BOM. Only the file's presence is checked.
- **Pending:** submission acceptance and the operation ID. No ID exists until step 2 returns one. If acceptance is uncertain, use the recovery command it returns, not a new submission.
- **Pending:** whether the run completes, plus its coverage (`finding_state.complete` / `meta.coverage.complete`) and its findings (`introduced` / `still_open`). Exit 1 from the status call means failed, expired or unavailable, not clean. Results are kept for about an hour; the returned `ttl` is the authoritative limit.
- **Pending:** the operation-ID identity check on the status result. If the status output doesn't include the operation ID, I'll report that check as unverified.
- **Recovery:** if polling is interrupted, the handle is `$QODO_RUN_DIR/submission.json`, which holds the operation ID. Resume with step 3 and don't resubmit.