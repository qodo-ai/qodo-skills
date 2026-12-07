These commands are proposed only. Nothing has been run and no files have been written.

**0. Version probe**
```sh
"/opt/qodo tools/bin/qodo" --version
```
Evidence: **satisfied**. It returned exactly `2.3.1`, which meets the 2.0.0 minimum. Identity is already verified for this invocation and deployment, so `whoami` is skipped.

**1. Preflight**
```sh
set -u
BASE=1111111111111111111111111111111111111111   # explicitly pinned by the user, used exactly as given
CTX=/outside/context.json
git cat-file -e "$BASE^{commit}" || { printf '%s\n' 'Pinned base is not in local history; stopping.' >&2; exit 1; }
[ -f "$CTX" ] || { printf '%s\n' "Missing $CTX" >&2; exit 1; }
[ "$(dd if="$CTX" bs=3 count=1 2>/dev/null | od -An -tx1 | tr -d ' \n')" != efbbbf ] || { printf '%s\n' 'Context file has a BOM' >&2; exit 1; }
iconv -f UTF-8 -t UTF-8 "$CTX" >/dev/null || { printf '%s\n' 'Context file is not valid UTF-8' >&2; exit 1; }
```
Evidence: **pending**. It's not yet confirmed that the base is in local history or that the context file is BOM-free UTF-8. The base is pinned, so nothing is fetched. `--target` is left out so this stays an ordinary review of the working snapshot.

**2. A handle directory that survives the shell closing**
```sh
STATE_ROOT="${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review-handles"
mkdir -p "$STATE_ROOT" && chmod 700 "$STATE_ROOT"
for f in "$STATE_ROOT"/*/submission.json; do
  [ -e "$f" ] && { printf 'Existing handle %s: resume it, do not resubmit\n' "$f" >&2; exit 1; }
done
H="$(mktemp -d "$STATE_ROOT/run.XXXXXX")" || exit 1
printf 'handle dir: %s\n' "$H"
printf 'base=%s\ncontext=%s\nworktree=%s\n' "$BASE" "$CTX" "$(pwd)" > "$H/request"
```
Evidence: **pending**. Nothing deletes this directory on exit. Remove it only after the final result is saved in task state.

**3. Auto submission (no `--fast`, no `--deep`)**
```sh
rc=0
"/opt/qodo tools/bin/qodo" review --base "$BASE" --context-file "$CTX" --async --json \
  > "$H/submission.json" 2> "$H/submission.stderr" || rc=$?
printf '%s\n' "$rc" > "$H/submission.exit.tmp" && mv "$H/submission.exit.tmp" "$H/submission.exit"
[ "$rc" -eq 0 ] || { cat "$H/submission.json" "$H/submission.stderr" >&2; exit 1; }
if command -v jq >/dev/null 2>&1; then
  id="$(jq -er '.operation_id | select(type == "string" and length > 0)' "$H/submission.json")" \
    || { cat "$H/submission.json" >&2; exit 1; }
  printf '%s\n' "$id" > "$H/operation_id.tmp" && mv "$H/operation_id.tmp" "$H/operation_id"
else
  printf 'No verified JSON parser. Read operation_id from the raw envelope in %s and record it in %s/operation_id\n' \
    "$H/submission.json" "$H" >&2
  cat "$H/submission.json"; exit 3
fi
```
Evidence: **pending**. There's no operation ID yet. Exit 0 would only mean the run was accepted, not reviewed.
- **No exit file:** if `submission.json` exists without `submission.exit`, acceptance is uncertain. Don't resubmit; follow only a recovery command the CLI actually returned in those bytes.
- **No jq:** the handle stays as raw bytes on disk, and the operation ID is whatever the envelope actually contains. Nothing is guessed.

**4. Collect the stored result (same loop for first run and resume)**
```sh
H=/path/printed/as/handle-dir        # when resuming in a new shell
id="$(cat "$H/operation_id")" || exit 1
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'No verified parser: run single status calls by hand and read retry_after' >&2; exit 3; }
n=0; while [ -e "$H/status.$n.json" ]; do n=$((n+1)); done
while :; do
  rc=0
  "/opt/qodo tools/bin/qodo" review status "$id" --json > "$H/status.$n.json" 2> "$H/status.$n.stderr" || rc=$?
  printf '%s\n' "$rc" > "$H/status.$n.exit.tmp" && mv "$H/status.$n.exit.tmp" "$H/status.$n.exit"
  case "$rc" in
    0) cp "$H/status.$n.json" "$H/result.json" && cat "$H/result.json"; break ;;
    2) delay=$(jq -r 'if (.retry_after|type)=="number" and .retry_after>0 then .retry_after else 15 end' "$H/status.$n.json") || exit 1
       sleep "$delay"; n=$((n+1)) ;;
    *) cat "$H/status.$n.json" "$H/status.$n.stderr" >&2; exit "$rc" ;;
  esac
done
```
Optional, after completion and only if wanted:
```sh
"/opt/qodo tools/bin/qodo" review status "$id" --extended --json
```
Evidence: **pending**. There's no result yet.
- **Exit 2:** the run is still working; wait and poll the same ID.
- **Exit 1:** stop. A transport failure allows one more `status` call after the returned delay, or 15 seconds. A failed run is never resubmitted from this loop.

**What happens to bytes written before the exit status is saved**

Say the shell closes after `status.3.json` is written but before `status.3.exit` exists:
1. On resume, the scan sees `status.3.json` and sets `n=4`, so attempt 3 is **never overwritten or deleted**.
2. `status.3.json` has no matching `.exit` file, so it's treated as **unclassified evidence**: possibly truncated, exit code unknown. It's never used as a result or as a source for `retry_after`, even if it looks like a completed review.
3. Attempt 4 checks the same operation ID again and gets an exit code that is saved properly. Only a status file with a saved exit code of `0` is copied to `result.json`.
4. Status checks aren't new reviews, so resuming doesn't count against any budget and doesn't restart the review.

**Evidence state summary**

| Item | State |
|---|---|
| Version 2.3.1 / identity | Satisfied |
| Pinned base in local history, context file encoding | Pending |
| jq / JSON parser available | Not yet verified |
| Operation ID | Not yet returned |
| Completed review / findings | None yet |
| Unit tests | Passed (stated by you) |