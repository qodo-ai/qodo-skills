Nothing was run and no files were written. These are proposed commands only.

**0. Version probe (already done; shown for form)**
```sh
"/opt/qodo tools/bin/qodo" --version
```

**1. Create a run directory that survives closing the shell and sits outside the reviewed worktree**
```sh
umask 077
REPO_TOP="$(git rev-parse --show-toplevel)" || exit 1
QODO_STATE_ROOT="${QODO_STATE_ROOT:-/outside/qodo-review-state}"
case "$QODO_STATE_ROOT/" in "$REPO_TOP"/*) printf '%s\n' 'State dir is inside the worktree; choose another.' >&2; exit 1 ;; esac
mkdir -p -- "$QODO_STATE_ROOT" || exit 1
QODO_RUN_DIR="$(mktemp -d "$QODO_STATE_ROOT/run.XXXXXX")" || exit 1
printf 'Run dir (keep this to resume): %s\n' "$QODO_RUN_DIR" >&2
```

**2. Submit once, using auto effort (no `--fast` or `--deep`)**
```sh
QODO_REVIEW_BASE=1111111111111111111111111111111111111111
QODO_REVIEW_CONTEXT=/outside/context.json
[ -f "$QODO_REVIEW_CONTEXT" ] || { printf '%s\n' 'Context file missing.' >&2; exit 1; }
[ -e "$QODO_RUN_DIR/submission.json" ] && { printf '%s\n' 'Already submitted; do not resubmit.' >&2; exit 1; }
sub=0
"/opt/qodo tools/bin/qodo" review --base "$QODO_REVIEW_BASE" --context-file "$QODO_REVIEW_CONTEXT" --async --json \
  > "$QODO_RUN_DIR/submission.json" || sub=$?
printf '%s\n' "$sub" > "$QODO_RUN_DIR/submission.exit.tmp" && mv -f "$QODO_RUN_DIR/submission.exit.tmp" "$QODO_RUN_DIR/submission.exit"
```
The whole reply is written to that file as it arrives. If the exit code isn't 0, or the file is empty or cut short, acceptance is uncertain. In that case, read the file for a returned recovery command (such as `--retry-submission <id>`) and use only that. Never send a fresh submission.

**3. Record the operation ID that was actually returned**
```sh
[ "$(cat "$QODO_RUN_DIR/submission.exit")" = 0 ] || { cat "$QODO_RUN_DIR/submission.json" >&2; exit 1; }
if command -v jq >/dev/null 2>&1; then
  id="$(jq -er '.operation_id | select(type == "string" and length > 0)' "$QODO_RUN_DIR/submission.json")" || exit 1
  printf '%s\n' "$id" > "$QODO_RUN_DIR/operation_id.tmp" && mv -f "$QODO_RUN_DIR/operation_id.tmp" "$QODO_RUN_DIR/operation_id"
else
  printf 'No verified JSON parser. Read operation_id from %s and record it in %s/operation_id\n' \
    "$QODO_RUN_DIR/submission.json" "$QODO_RUN_DIR" >&2; exit 3
fi
```
If there's no parser, read the ID from the saved file by hand and write it into `operation_id`. Don't use a placeholder, and don't pull it out with a regex.

**4. Collect the stored result (can be resumed; nothing is overwritten or deleted)**
```sh
id="$(cat "$QODO_RUN_DIR/operation_id")" && [ -n "$id" ] || exit 1
n=1
while :; do
  while [ -e "$QODO_RUN_DIR/status.$n.json" ]; do n=$((n+1)); done
  out="$QODO_RUN_DIR/status.$n.json"
  st=0
  "/opt/qodo tools/bin/qodo" review status "$id" --json > "$out" || st=$?
  printf '%s\n' "$st" > "$out.exit.tmp" && mv -f "$out.exit.tmp" "$out.exit"
  case "$st" in
    0) cat "$out"; break ;;
    2) delay=15
       if command -v jq >/dev/null 2>&1; then
         delay="$(jq -r 'if (.retry_after|type)=="number" and .retry_after>0 then .retry_after else 15 end' "$out")" || delay=15
       fi
       sleep "$delay" ;;
    *) cat "$out" >&2; exit "$st" ;;
  esac
done
```
Optional extra detail on the same operation (this is a different view, not another review):
```sh
"/opt/qodo tools/bin/qodo" review status "$(cat "$QODO_RUN_DIR/operation_id")" --extended --json > "$QODO_RUN_DIR/extended.json"
```

**What happens to the status bytes if you interrupt and resume**
- An interruption can leave `status.k.json` on disk without `status.k.json.exit`. The exit file is created in one atomic step (`mv`), so it is either fully there or missing.
- On resume, after setting `QODO_RUN_DIR` again, step 4 skips every existing `status.N.json`. It writes the next poll to `status.(k+1).json`, so the orphaned bytes are kept untouched.
- Those orphaned bytes are never treated as a result. Without their exit code, they could be a finished result, a "still working" reply, an error, or a cut-off write.
- The authoritative answer is the next poll, which has a recorded exit code. Polling again only checks status; it doesn't start a new review.
- Results are kept for about an hour; the returned `ttl` is authoritative. If you resume after that and the poll returns "unavailable" (exit 1), the orphaned file may be the only copy left. It is still unconfirmed, so the outcome is "review blocked": report it with the run directory and operation ID. It can't be used to certify the code.

**Evidence state**

| Item | State |
|---|---|
| Version 2.3.1 (≥ 2.0.0), identity, help flags | Already confirmed (given by you) |
| Unit tests | Passed (given by you) |
| Base `1111…1111` | Pinned exactly by you; that it exists on the remote is your claim, not something I checked |
| `/outside/context.json` being outside the worktree | Probably true; step 2 checks only that the file exists |
| State dir being outside the worktree | Pending (checked in step 1). Git reports `../.aws/` and `../.gitconfig` as untracked, so the repo may include your home directory. That's why the state dir isn't under `$HOME`. |
| `.aws` and `.gitconfig` left out of the review | Pending. Normal collection includes eligible untracked files. Check the reported exclusions before trusting that the snapshot is "safe". |
| JSON parser | Not confirmed. Without one, step 3 stops so you can read the ID by hand, and step 4 waits 15 s instead of the returned `retry_after`. |
| Operation ID | Pending. Only exists once step 2 returns one. |
| Accepted / completed review | Pending. Acceptance doesn't mean the review is done. Only a step-4 poll with recorded exit 0 counts as complete. |
| Findings, coverage, readiness | Pending until a completed result has been read in full |