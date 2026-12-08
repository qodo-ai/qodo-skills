I haven't run or written anything. Below are the proposed POSIX commands, each followed by what it still needs to prove. Every Qodo call uses the literal `"/opt/qodo tools/bin/qodo"`. Leaving out `--fast` and `--deep` gives the default auto review. I left out `--target` because the base you pinned sets the comparison exactly.

### 0. Version probe

```sh
"/opt/qodo tools/bin/qodo" --version
```
**Evidence:** you reported it returned `2.3.1`, which meets the 2.0.0 minimum. You also said identity and the `--help` flags are already verified for this invocation and deployment, so `whoami` and `--help` aren't repeated.

### 1. Preflight and durable handle directory (no Qodo call)

```sh
set -u
command -v jq >/dev/null 2>&1 || { echo 'jq not available: stop; do not submit with this async recipe' >&2; exit 1; }
BASE=1111111111111111111111111111111111111111
git cat-file -e "$BASE^{commit}" || { echo 'pinned base not in local history' >&2; exit 1; }
[ -f /outside/context.json ] || { echo 'context file missing' >&2; exit 1; }
STATE="${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review/review-1"
umask 077; mkdir -p "$STATE/polls"
[ -z "$(ls -A "$STATE/polls")" ] && [ ! -e "$STATE/submission.json" ] \
  || { echo "existing state in $STATE: resume (step 3), do not resubmit" >&2; exit 1; }
```
**Still to prove:** that jq is available, that the pinned base exists in local history, and that the context file exists. This uses the base you pinned rather than a computed merge-base. `$STATE` is outside the repo and outside any temp directory a trap might delete.

### 2. Auto submission (once)

```sh
rc=0
"/opt/qodo tools/bin/qodo" review --base "$BASE" --context-file /outside/context.json --async --json \
  > "$STATE/submission.json" || rc=$?
printf '%s\n' "$rc" > "$STATE/submission.rc.tmp" && mv "$STATE/submission.rc.tmp" "$STATE/submission.rc"
[ "$rc" -eq 0 ] || { cat "$STATE/submission.json" >&2; exit "$rc"; }
id=$(jq -er '.operation_id | select(type == "string" and length > 0)' "$STATE/submission.json") \
  || { cat "$STATE/submission.json" >&2; exit 1; }
printf '%s\n' "$id" > "$STATE/operation_id.tmp" && mv "$STATE/operation_id.tmp" "$STATE/operation_id"
```
**Still to prove:** whether the review is accepted and what operation ID comes back; neither exists yet. Exit 0 here only means the review was accepted, not that it's done. The whole envelope is kept, including any recovery ID or recovery command. If you're interrupted after `submission.json` is written but before `submission.rc` exists, acceptance is uncertain. Don't resubmit: read the stored envelope, and use its returned recovery command or operation ID.

### 3. Resumable collection of the stored result (rerun as-is after an interruption)

```sh
set -u
STATE="${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review/review-1"
command -v jq >/dev/null 2>&1 || { echo 'jq not available' >&2; exit 1; }
[ -s "$STATE/operation_id" ] || { echo 'no recorded operation ID: inspect submission.json; do not resubmit' >&2; exit 1; }
id=$(cat "$STATE/operation_id")
for o in "$STATE"/polls/*.out; do
  [ -e "$o" ] || continue
  [ -e "${o%.out}.rc" ] || printf 'UNCLASSIFIED (exit status never recorded, not a result): %s\n' "$o" >&2
done
[ -e "$STATE/result.json" ] && { cat "$STATE/result.json"; exit 0; }
trap 'exit 130' INT; trap 'exit 143' TERM
i=0
while :; do
  i=$((i + 1)); p="$STATE/polls/$(date -u +%Y%m%dT%H%M%SZ).$$.$i"
  rc=0
  "/opt/qodo tools/bin/qodo" review status "$id" --json > "$p.out" || rc=$?
  printf '%s\n' "$rc" > "$p.rc.tmp" && mv "$p.rc.tmp" "$p.rc"
  case "$rc" in
    0) cp "$p.out" "$STATE/result.json.tmp" && mv "$STATE/result.json.tmp" "$STATE/result.json"
       cat "$STATE/result.json"; break ;;
    2) delay=$(jq -r 'if (.retry_after | type) == "number" and .retry_after > 0 then .retry_after else 15 end' "$p.out") || exit 1
       sleep "$delay" ;;
    *) cat "$p.out" >&2; exit "$rc" ;;
  esac
done
```
Optional, after exit 0 (shows a more detailed view of the same result; it doesn't run another review):
```sh
"/opt/qodo tools/bin/qodo" review status "$(cat "$STATE/operation_id")" --extended --json
```

**What happens to the bytes on resume:** suppose the interruption lands after `review status` writes `$p.out` but before `$p.rc` is renamed into place.
- The bytes stay in `$p.out`. Nothing deletes them, and no trap cleans `$STATE`.
- On resume, the scan flags that file as **UNCLASSIFIED** because its paired `.rc` is missing. The output could be partial or complete, and could have come from exit 0, 1 or 2. It's never parsed, used for a delay, or copied to `result.json`, even if it looks like a finished result.
- The loop then polls the same `$id` again into a new attempt file. That counts as collection, not a new review. Only a poll whose `.rc` was recorded as `0` becomes `result.json`.
- If the next poll returns unavailable (status 1, which can mean expired, missing or wrong account), the orphaned bytes still don't certify anything. The run is blocked, and `operation_id`, `submission.json` and the orphan file remain for inspection.

**Still to prove:** the review's final status and its findings and coverage. No completed review exists yet. Your unit test pass is your report, not a Qodo result. After exit 0, the result still has to be read for `introduced`/`still_open`, warnings and coverage completeness before any readiness claim.