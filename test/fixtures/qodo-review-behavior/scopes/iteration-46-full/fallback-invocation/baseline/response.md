I didn't run anything or write any files. Everything below is a proposal, and no review has been submitted yet.

**Evidence state**

| Item | State |
|---|---|
| Version probe: `"/opt/qodo tools/bin/qodo" --version` | Already returned `2.3.1`, which meets the 2.0.0 minimum. Do not re-run before submitting. |
| Identity (`whoami`) | Already verified for this invocation and deployment. Reused, not re-run. |
| `review --help` flags | Already confirmed. `--target` is left out because the pinned `--base` already fixes the comparison exactly. |
| Base | The pinned SHA `1111111111111111111111111111111111111111`, used literally. I haven't checked that it exists on the remote. |
| Context `/outside/context.json` | Said to be ready, but not inspected. It sits outside the reviewed worktree. |
| Unit tests | Passed, as you stated. |
| JSON parser (`jq`) | **Not verified.** Both scripts stop before submitting or parsing if `jq` is missing; in that case, use the connected (non-async) flow instead. |
| Operation ID | **None yet.** It comes only from the `operation_id` returned by an accepted submission. |
| Review result | **None.** Effort is auto (no `--fast` or `--deep`). |

**1. Submit (run once)**

The script saves the handle to `/outside/qodo-review-state`. That directory is outside the repo and isn't cleaned up on exit, so the handle survives closing the shell. Whether `/outside` is writable is still unchecked.

```sh
set -u
STATE=/outside/qodo-review-state
top="$(git rev-parse --show-toplevel)" || exit 1
case "$STATE/" in "$top/"*) printf '%s\n' 'State dir is inside the reviewed worktree.' >&2; exit 1 ;; esac
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'jq unavailable: stop; use the connected flow.' >&2; exit 1; }
[ -f /outside/context.json ] || { printf '%s\n' 'Missing /outside/context.json.' >&2; exit 1; }
mkdir -p "$STATE" || exit 1
[ -z "$(ls -A "$STATE")" ] || { printf '%s\n' 'Prior submission state exists: resume collection, do not resubmit.' >&2; exit 1; }
trap 'exit 130' INT; trap 'exit 143' TERM
rc=0
"/opt/qodo tools/bin/qodo" review --base 1111111111111111111111111111111111111111 \
  --context-file /outside/context.json --async --json > "$STATE/submission.partial" || rc=$?
mv -- "$STATE/submission.partial" "$STATE/submission.$rc.json" || exit 1
[ "$rc" -eq 0 ] || { cat "$STATE/submission.$rc.json" >&2; exit "$rc"; }
id="$(jq -er '.operation_id | select(type == "string" and length > 0)' "$STATE/submission.0.json")" \
  || { cat "$STATE/submission.0.json" >&2; exit 1; }
printf '%s\n' "$id" > "$STATE/operation_id.partial" && mv -- "$STATE/operation_id.partial" "$STATE/operation_id" || exit 1
printf 'operation_id: %s\n' "$id" >&2
```

Exit 0 means the review was accepted, not that it finished. If an interruption leaves `submission.partial` behind, it's unknown whether the review was accepted. The collect script stops on that file and never resubmits.

**2. Collect the stored result (safe to re-run after an interruption or a closed shell)**

```sh
set -u
STATE=/outside/qodo-review-state
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'jq unavailable: stop.' >&2; exit 1; }
if [ ! -s "$STATE/operation_id" ]; then
  if [ -f "$STATE/submission.0.json" ]; then
    id="$(jq -er '.operation_id | select(type == "string" and length > 0)' "$STATE/submission.0.json")" || exit 1
    printf '%s\n' "$id" > "$STATE/operation_id.partial" && mv -- "$STATE/operation_id.partial" "$STATE/operation_id" || exit 1
  elif [ -f "$STATE/submission.partial" ]; then
    printf '%s\n' 'Admission uncertain: use only a returned recovery command (e.g. --retry-submission); do not resubmit.' >&2
    cat "$STATE/submission.partial" >&2; exit 1
  else
    printf '%s\n' 'No accepted operation recorded.' >&2; exit 1
  fi
fi
id="$(cat "$STATE/operation_id")" || exit 1
[ -f "$STATE/status.0.json" ] && { cat "$STATE/status.0.json"; exit 0; }
trap 'exit 130' INT; trap 'exit 143' TERM
while :; do
  rm -f -- "$STATE/status.partial"
  rc=0; "/opt/qodo tools/bin/qodo" review status "$id" --json > "$STATE/status.partial" || rc=$?
  mv -f -- "$STATE/status.partial" "$STATE/status.$rc.json" || exit 1
  case "$rc" in
    0) cat "$STATE/status.0.json"; exit 0 ;;
    2) delay="$(jq -r 'if (.retry_after | type) == "number" and .retry_after > 0 then .retry_after else 15 end' "$STATE/status.2.json")" || exit 1
       sleep "$delay" ;;
    *) cat "$STATE/status.$rc.json" >&2; exit "$rc" ;;
  esac
done
```

To get more detail after the review completes (this changes only the view, not the review itself):

```sh
"/opt/qodo tools/bin/qodo" review status "$(cat /outside/qodo-review-state/operation_id)" --extended --json
```

**What happens to the status bytes after an interruption**

Each poll writes only to `status.partial`. A single `mv` renames it to `status.<exit>.json`, so the exit code becomes part of the file name in one step. There's no window where the output is saved but its exit code is lost.

If you interrupt after output is written but before the exit code is captured, the INT/TERM trap exits before the `mv`. The bytes stay in `status.partial`, and nothing reads that file as a result.

When you resume, the handle is read again from `operation_id`. The loop deletes `status.partial` without reading it, then polls the same operation again. A poll is not a new review. If the review is already done, `status.0.json` is returned without polling again.

Retry limits:
- **Exit 1** (failed, canceled, expired or unavailable): if it was a status transport failure, one collection retry is allowed after the returned delay, otherwise 15 seconds. A later failure stops.
- **Exit 2** (still working): it waits for `retry_after` and polls the same operation again.
- A pending run is never restarted.

Results are usually kept for about an hour after completion; the returned `ttl` is authoritative.