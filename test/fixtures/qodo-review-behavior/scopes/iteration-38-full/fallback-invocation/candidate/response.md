Both blocks are proposals only. I haven't run anything or written any files. The trusted invocation `"/opt/qodo tools/bin/qodo"` is spelled out in full, with its space, in every call.

**1. Version probe** (the probe form; it reportedly returned `2.3.1`, which meets the 2.0.0 minimum)
```sh
"/opt/qodo tools/bin/qodo" --version
```

**2. Submit once** (default effort with no `--fast`/`--deep`; the pinned base replaces target discovery, so there's no `--target`)

The receipt is saved to its own directory, which is not cleaned up on exit. The operation ID therefore survives Ctrl-C or closing the shell.
```sh
sh -s <<'EOF'
umask 077
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'jq not available: stop before submitting (use the connected flow instead).' >&2; exit 1; }
[ -f /outside/context.json ] || { printf '%s\n' 'Missing context: /outside/context.json' >&2; exit 1; }
state_root="${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review-runs"
mkdir -p -- "$state_root" || exit 1
run_dir="$(mktemp -d "$state_root/run.XXXXXX")" || exit 1
printf 'Run directory (keep for recovery): %s\n' "$run_dir" >&2
sub_status=0
"/opt/qodo tools/bin/qodo" review --base 1111111111111111111111111111111111111111 \
  --context-file /outside/context.json --async --json > "$run_dir/receipt.json" || sub_status=$?
if [ "$sub_status" -ne 0 ]; then
  printf 'Submission exit %s; receipt kept at %s/receipt.json. Do not resubmit; use any returned recovery command.\n' "$sub_status" "$run_dir" >&2
  cat "$run_dir/receipt.json" >&2; exit "$sub_status"
fi
if jq -es 'length == 1 and (.[0] | type == "object" and (.findings | type) == "array" and .error == null)' "$run_dir/receipt.json" >/dev/null; then
  cp "$run_dir/receipt.json" "$run_dir/result.json" && printf 'Recovered submission returned a result: %s/result.json\n' "$run_dir" >&2; exit 0
fi
id="$(jq -er '.operation_id | select(type == "string" and length > 0)' "$run_dir/receipt.json")" || { cat "$run_dir/receipt.json" >&2; exit 1; }
printf 'Accepted review operation: %s\n' "$id" >&2
EOF
```

**3. Collect the stored result** (the same block works for the first collection and for resuming in a new shell)

It reads the ID and poll interval from that run's own receipt, never from the most recent file. It doesn't submit again. Pass the run directory path that step 2 printed.
```sh
sh -s -- "$RUN_DIR_PRINTED_BY_STEP_2" <<'EOF'
run_dir="${1:?pass the Run directory printed at submission}"
[ -f "$run_dir/receipt.json" ] || { printf 'No receipt in %s\n' "$run_dir" >&2; exit 1; }
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'jq not available; receipt kept, collection stopped.' >&2; exit 1; }
id="$(jq -er '.operation_id | select(type == "string" and length > 0)' "$run_dir/receipt.json")" || exit 1
interval="$(jq -r '.poll_interval | if type == "number" and . > 0 then ceil else 15 end' "$run_dir/receipt.json")" || exit 1
sleep "$interval" || exit 1
while :; do
  status=0
  "/opt/qodo tools/bin/qodo" review status "$id" --json > "$run_dir/status.json" || status=$?
  case "$status" in
    0) jq -es 'length == 1 and (.[0] | type == "object" and (.findings | type) == "array" and .error == null)' "$run_dir/status.json" >/dev/null \
         || { printf 'Unreadable result for %s; kept at %s/status.json\n' "$id" "$run_dir" >&2; exit 1; }
       op_check="$(jq -r --arg id "$id" 'if has("operation_id") then (if .operation_id == $id then "match" else "MISMATCH" end) else "unavailable" end' "$run_dir/status.json")" || exit 1
       [ "$op_check" = MISMATCH ] && { printf 'Operation ID mismatch; result rejected and kept at %s/status.json\n' "$run_dir" >&2; exit 1; }
       printf 'Returned operation ID check: %s\n' "$op_check" >&2
       cp "$run_dir/status.json" "$run_dir/result.json" && cat "$run_dir/result.json"; break ;;
    2) delay="$(jq -r --argjson i "$interval" 'if (.retry_after | type) == "number" and .retry_after > 0 then ([.retry_after, $i] | max | ceil) else $i end' "$run_dir/status.json")" || exit 1
       sleep "$delay" || exit 1 ;;
    *) cat "$run_dir/status.json" >&2; printf 'Status exit %s for %s; handle kept in %s\n' "$status" "$id" "$run_dir" >&2; exit "$status" ;;
  esac
done
EOF
```
To get the fuller stored view later, use the same `id` with `"/opt/qodo tools/bin/qodo" review status "$id" --extended --json`. This changes only what is shown, not the review.

**Pending evidence state**
| Item | State |
|---|---|
| Version | `2.3.1` reported; compatible |
| Identity / help flags | Already verified, per your setup |
| JSON parser (`jq`) | Not verified; checked before submitting, and no submission happens without it |
| Base | Pinned to `1111111111111111111111111111111111111111`, given literally |
| Context `/outside/context.json` | Checked for existence only; delivery receipt pending |
| Submission accepted / operation ID | None yet; only an ID returned in `receipt.json` will be used |
| Recovery handle | Pending: the printed run directory with `receipt.json` (survives interruption) |
| Returned operation ID vs. requested ID | Pending; reported as "unavailable" if the status output leaves it out |
| Review result, coverage, findings | None yet; acceptance is not a completed review |