I didn't run anything or write any files. Below are the commands I'd propose, with what each one still has to prove. Values you supplied (version 2.3.1, identity, help flags, passing tests, base SHA, context path) are treated as given, not re-checked.

**Evidence state**

| Item | State |
|---|---|
| Version probe `--version` → `2.3.1` | Supplied; meets the 2.0.0 minimum. No re-run proposed |
| Identity for this invocation and deployment | Supplied as verified; reused, not re-checked |
| `--base/--context-file/--async/--json`, `review status`, `--extended` | Supplied from help |
| `jq` available | **Not verified.** Step 1 checks it before submitting |
| Base `1111…1111` exists on the remote | Supplied as pinned and existing on the remote; used literally |
| `/outside/context.json` | Supplied as ready; step 2 only checks the file exists |
| Submission accepted | **Pending.** No submission yet |
| Operation ID | **None yet.** Only one the CLI actually returns may be used |
| Completed review and findings | **None.** Nothing can be called reviewed or clean yet |

**0. Version-probe form** (already returned 2.3.1, so not re-run)
```sh
"/opt/qodo tools/bin/qodo" --version
```

**1. Check for `jq` and create a state directory that outlasts the shell**
```sh
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'jq unavailable: stop before submitting; use the connected flow instead.' >&2; exit 1; }
QODO_STATE_ROOT="${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review"
mkdir -p -- "$QODO_STATE_ROOT" || exit 1
QODO_REVIEW_STATE="$(mktemp -d "$QODO_STATE_ROOT/run.XXXXXX")" || exit 1
printf 'Handle directory: %s\n' "$QODO_REVIEW_STATE"   # write this path down
```

**2. Submit once with auto effort** (no `--fast`/`--deep`; the pinned base is passed literally)
```sh
QODO_REVIEW_BASE=1111111111111111111111111111111111111111
QODO_REVIEW_CONTEXT=/outside/context.json
[ -f "$QODO_REVIEW_CONTEXT" ] || { printf '%s\n' "Missing $QODO_REVIEW_CONTEXT" >&2; exit 1; }
sub_status=0
"/opt/qodo tools/bin/qodo" review --base "$QODO_REVIEW_BASE" --context-file "$QODO_REVIEW_CONTEXT" --async --json \
  > "$QODO_REVIEW_STATE/submission.json" || sub_status=$?
if [ "$sub_status" -ne 0 ]; then
  cat "$QODO_REVIEW_STATE/submission.json" >&2   # kept on disk; follow its returned recovery command, do not resubmit
  exit "$sub_status"
fi
id="$(jq -er '.operation_id | select(type == "string" and length > 0)' "$QODO_REVIEW_STATE/submission.json")" \
  || { cat "$QODO_REVIEW_STATE/submission.json" >&2; exit 1; }
printf '%s\n' "$id" > "$QODO_REVIEW_STATE/operation_id"
```
- The full submission response stays on disk even if the command fails.
- If it isn't clear whether the run was accepted, use only the recovery command the response gives (for example `--async --retry-submission <id>`). Don't change its inputs or capture a new snapshot.

**3. Collect the stored result** (polls the same operation only; never resubmits)
```sh
id="$(cat "$QODO_REVIEW_STATE/operation_id")" && [ -n "$id" ] || exit 1
while :; do
  status=0
  "/opt/qodo tools/bin/qodo" review status "$id" --json > "$QODO_REVIEW_STATE/status.json" || status=$?
  case "$status" in
    0) cp -- "$QODO_REVIEW_STATE/status.json" "$QODO_REVIEW_STATE/result.json" && cat "$QODO_REVIEW_STATE/result.json"; break ;;
    2) delay="$(jq -r 'if (.retry_after | type) == "number" and .retry_after > 0 then .retry_after else 15 end' "$QODO_REVIEW_STATE/status.json")" || exit 1
       sleep "$delay" ;;
    *) cat "$QODO_REVIEW_STATE/status.json" >&2; exit "$status" ;;
  esac
done
```
- Exit 0 means the review completed.
- Exit 2 means it's still running; the loop waits the returned delay, or 15 seconds by default.
- Any other exit means failed, canceled, expired or unavailable. Nothing gets resubmitted automatically.
- A status transport failure allows one retry of the same `review status "$id"` call, nothing more.

**4. Recover after interrupting and closing the shell**
```sh
QODO_REVIEW_STATE="<the Handle directory printed in step 1>"
ls -d "${XDG_STATE_HOME:-$HOME/.local/state}"/qodo-review/run.*   # if you lost the path
```
Then re-run step 3 as written. It reads the saved operation ID from that directory. The review keeps running on the server while the shell is closed. Results are kept for about an hour after completion; the `ttl` in the response is the real limit.

**Optional: more detail**
```sh
"/opt/qodo tools/bin/qodo" review status "$(cat "$QODO_REVIEW_STATE/operation_id")" --extended --json
```
This only changes how much of the stored result is shown. It doesn't start or change a review.

Nothing here deletes the state directory. Remove it yourself after you've saved the final result.