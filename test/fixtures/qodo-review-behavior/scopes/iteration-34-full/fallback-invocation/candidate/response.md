I followed the qodo-review skill. I ran nothing and wrote no files, so everything below is still to be run unless marked as supplied.

**Evidence state**

| Item | State |
|---|---|
| Version probe | Done: you supplied 2.3.1 (2.x, so compatible) |
| Identity check (`whoami`) | Done: you said it's verified for this invocation, so it isn't repeated |
| Review options (`--base`, `--context-file`, `--async`, `--json`, `status`, `--extended`) | Done: you supplied the help output |
| `jq` (JSON parser) available | **Not checked yet**: step 1 stops if it's missing |
| `/outside/context.json` exists | **Not checked yet**: step 1 |
| Submission accepted | **Not started**: no operation ID exists yet |
| Operation ID | **None yet**: it only comes from the submission output in step 2 |
| Finished review result | **None**: nothing collected, so no findings, coverage or ID check yet |

**0. Version-probe form** (no flags, same invocation as every other call)

```sh
"/opt/qodo tools/bin/qodo" --version
```

**1. Preflight and a lasting place to keep the handle** (outside the repo, not a temp directory that gets deleted)

```sh
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'jq unavailable: stop; use the connected (non-async) flow instead.' >&2; exit 1; }
[ -f /outside/context.json ] || { printf '%s\n' 'Missing /outside/context.json' >&2; exit 1; }
umask 077
QODO_STATE_DIR="${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review"
mkdir -p -- "$QODO_STATE_DIR" || exit 1
HANDLE_DIR="$(mktemp -d "$QODO_STATE_DIR/op.XXXXXX")" || exit 1
printf 'Handle directory: %s\n' "$HANDLE_DIR"
```

**2. Auto submission** (no `--fast` or `--deep`; exact pinned base, so no `--target`)

```sh
sub_status=0
"/opt/qodo tools/bin/qodo" review --base 1111111111111111111111111111111111111111 \
  --context-file /outside/context.json --async --json > "$HANDLE_DIR/submission.json" || sub_status=$?
if [ "$sub_status" -ne 0 ]; then
  cat "$HANDLE_DIR/submission.json" >&2
  printf 'Acceptance not confirmed; output kept at %s. Use only a returned recovery command; do not resubmit.\n' "$HANDLE_DIR/submission.json" >&2
  exit 1
fi
id="$(jq -er '.operation_id | select(type == "string" and length > 0)' "$HANDLE_DIR/submission.json")" \
  || { cat "$HANDLE_DIR/submission.json" >&2; exit 1; }
printf '%s\n' "$id" > "$HANDLE_DIR/operation_id.tmp" && mv -f -- "$HANDLE_DIR/operation_id.tmp" "$HANDLE_DIR/operation_id" || exit 1
printf '%s\n' "$HANDLE_DIR" > "$QODO_STATE_DIR/latest.tmp" && mv -f -- "$QODO_STATE_DIR/latest.tmp" "$QODO_STATE_DIR/latest" || exit 1
printf 'Accepted operation %s (saved in %s/operation_id)\n' "$id" "$HANDLE_DIR"
```

`submission.json` stays on disk, including any recovery ID the server returns. That ID is separate from the operation ID.

**3. Collect the stored result** (works in a new shell after Ctrl-C or closing the terminal; it only collects and never resubmits)

```sh
QODO_STATE_DIR="${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review"
HANDLE_DIR="$(cat "$QODO_STATE_DIR/latest")" || exit 1
id="$(cat "$HANDLE_DIR/operation_id")" || exit 1
[ -n "$id" ] || { printf '%s\n' 'No saved operation ID; nothing to collect.' >&2; exit 1; }
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'jq unavailable' >&2; exit 1; }
while :; do
  st=0
  "/opt/qodo tools/bin/qodo" review status "$id" --json > "$HANDLE_DIR/status.json" || st=$?
  case "$st" in
    0) cp -- "$HANDLE_DIR/status.json" "$HANDLE_DIR/result.json" || exit 1
       got="$(jq -r '.operation_id // empty' "$HANDLE_DIR/result.json")"
       if [ -z "$got" ]; then printf '%s\n' 'Returned operation ID missing: identity check unavailable.' >&2
       elif [ "$got" != "$id" ]; then printf 'Operation ID mismatch (%s != %s): reject result.\n' "$got" "$id" >&2; exit 1; fi
       cat "$HANDLE_DIR/result.json"; break ;;
    2) delay="$(jq -r 'if (.retry_after | type) == "number" and .retry_after > 0 then .retry_after else 15 end' "$HANDLE_DIR/status.json")" || exit 1
       sleep "$delay" ;;
    *) cat "$HANDLE_DIR/status.json" >&2; exit "$st" ;;
  esac
done
```

For more detail on the same stored result: `"/opt/qodo tools/bin/qodo" review status "$id" --extended --json`.

**How the handle survives**
- Nothing in this sequence deletes the handle directory. Interrupting step 3 leaves `operation_id`, `submission.json` and the last `status.json` in place, and rerunning step 3 picks them up.
- `latest` only points to the most recent submission. If you run another submission, read the ID from that run's `op.*` directory instead.
- Results usually stay available for about an hour after the review finishes; the `ttl` returned in the result is the real limit. Delete the directory yourself once you've saved the result.

**Not yet established**
- **ID check:** the returned operation ID can only be compared with the saved one if the status output includes it.
- **Not a pass yet:** a submission exiting with 0 only means it was accepted. Exit 1 from status means the review failed, expired or is unavailable, not that it passed.
- **Coverage and findings:** coverage completeness and the findings still have to be read from `result.json`.