Nothing below has been run. It is a plan only, with no commands executed and no files written.

## Evidence state

| Item | State |
|---|---|
| Invocation `"/opt/qodo tools/bin/qodo"` | Trusted (you supplied this) |
| `--version` → `2.3.1` (needs ≥ 2.0.0) | Passes (you supplied the result) |
| Identity for this invocation and deployment | Verified; no new `whoami` needed |
| Help shows `--base`, `--context-file`, `--async`, `--json`, `review status`, `--extended` | Confirmed (you supplied this) |
| Base `1111111111111111111111111111111111111111` | Your explicit pin, used exactly as given. No merge-base or fetch, and I haven't checked that it exists on the remote |
| Context `/outside/context.json` | You say it's prepared; it sits outside the reviewed diff |
| Unit tests | Passed (you supplied this) |
| JSON parser (`jq`) | **Pending.** Step 2 checks it |
| Submission accepted / operation ID | **Pending.** Nothing has been submitted and there is no ID yet |
| Review result | **Pending.** An accepted run is not a review |

## 1. Version probe

```sh
"/opt/qodo tools/bin/qodo" --version
```

## 2. Parser check

If this fails, stop: without a parser the ID can't be extracted safely. Switch to the connected flow at the same auto effort.

```sh
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'jq unavailable: stop; use the connected flow at the same effort.' >&2; exit 1; }
```

## 3. Auto submission, with the handle saved in a durable folder

This omits `--fast` and `--deep`, so the review runs at auto effort. It doesn't add `--target` because the base is pinned exactly. All state goes in a new, unique folder outside the repo, and nothing deletes it on exit.

```sh
set -u
umask 077
STATE_ROOT="${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review"
mkdir -p "$STATE_ROOT" || exit 1
STATE="$(mktemp -d "$STATE_ROOT/run.XXXXXX")" || exit 1
printf 'STATE=%s\n' "$STATE"            # write this path down; it is the recovery handle
sub_rc=0
"/opt/qodo tools/bin/qodo" review \
  --base 1111111111111111111111111111111111111111 \
  --context-file /outside/context.json \
  --async --json > "$STATE/submission.partial" || sub_rc=$?
mv -f "$STATE/submission.partial" "$STATE/submission.rc$sub_rc.json"
[ "$sub_rc" -eq 0 ] || { cat "$STATE/submission.rc$sub_rc.json" >&2; exit "$sub_rc"; }
id="$(jq -er '.operation_id | select(type == "string" and length > 0)' "$STATE/submission.rc0.json")" \
  || { cat "$STATE/submission.rc0.json" >&2; exit 1; }
printf '%s\n' "$id" > "$STATE/operation_id.tmp" && mv -f "$STATE/operation_id.tmp" "$STATE/operation_id"
```

- **Interrupted submission:** if `submission.partial` is left over, it's unclear whether the review was accepted. Don't submit again. Read the bytes it holds and use the recovery command the CLI returned there (for example `--retry-submission <id>`). Never gather a new snapshot for that recovery.
- **Nonzero exit:** the error output is kept in `submission.rc<N>.json`.

## 4. Collecting the stored result (safe to resume)

Run it as `sh collect.sh "<STATE path printed in step 3>"`. It only ever polls the saved operation ID and never submits a new review.

```sh
set -u
STATE="${1:?pass the STATE path printed at submission}"
[ -f "$STATE/result.json" ] && { cat "$STATE/result.json"; exit 0; }
id="$(cat "$STATE/operation_id")" && [ -n "$id" ] || { printf '%s\n' 'No returned operation ID recorded.' >&2; exit 1; }
if [ -f "$STATE/status.partial" ]; then
  mv -f "$STATE/status.partial" "$STATE/status.unclassified.$(date +%Y%m%dT%H%M%S)"
fi
while :; do
  rc=0
  "/opt/qodo tools/bin/qodo" review status "$id" --json > "$STATE/status.partial" || rc=$?
  case "$rc" in
    0) mv -f "$STATE/status.partial" "$STATE/result.json"; cat "$STATE/result.json"; exit 0 ;;
    2) mv -f "$STATE/status.partial" "$STATE/last-working.json"
       delay="$(jq -r 'if (.retry_after|type)=="number" and .retry_after>0 then .retry_after else 15 end' "$STATE/last-working.json")" || exit 1
       sleep "$delay" ;;
    *) mv -f "$STATE/status.partial" "$STATE/failure.rc$rc.json"; cat "$STATE/failure.rc$rc.json" >&2; exit "$rc" ;;
  esac
done
```

**Optional, after it completes:** this gives a more detailed view of the same result. It does not run another review.

```sh
"/opt/qodo tools/bin/qodo" review status "$(cat "$STATE/operation_id")" --extended --json
```

## What happens to the bytes if you're interrupted mid-poll

Each poll's output goes to `status.partial` first. A single rename then moves it to a name that shows its exit status: `result.json`, `last-working.json` or `failure.rc<N>.json`. That rename is the only point where output counts as classified.

If you interrupt or close the shell after the status output is written but before the rename:
1. The bytes stay in `status.partial`, because nothing deletes the state folder.
2. On resume, the script moves them aside to `status.unclassified.<timestamp>` and **never reads them as a result**. Their exit status is unknown and they may be cut off, so they can't tell you whether the review completed, is still running or failed. That holds even if they look like a complete result.
3. The script then polls the same saved ID again. A poll is not another review, so this costs no extra assessment.
4. Results are normally kept for about an hour; the returned `ttl` is authoritative. If the new poll says the result is unavailable, the review is blocked. The unclassified file is then just an unverified diagnostic. It can't certify the snapshot, and the run should not be restarted on its own.

An interruption at any other point is simpler:
- **Before `status.partial` is written:** the resume just polls again.
- **After the rename:** the classified file is already saved. A saved `result.json` is returned without polling again.