I haven't run any of these commands or written any files. Each one below is a proposal, and its evidence is still pending until you run it.

## 1. Version probe (bare form, with the trusted path)

```sh
"/opt/qodo tools/bin/qodo" --version
```

## 2. Submit once (auto effort, pinned base, async)

```sh
set -u
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'No verified JSON parser; not submitting.' >&2; exit 1; }
STATE="${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review/pinned-1111111"
mkdir -p "$(dirname "$STATE")" || exit 1
mkdir "$STATE" || { printf '%s\n' "State exists at $STATE; resume with step 3. Do not resubmit." >&2; exit 1; }
rc=0
"/opt/qodo tools/bin/qodo" review --base 1111111111111111111111111111111111111111 \
  --context-file /outside/context.json --async --json \
  > "$STATE/submission.json" 2> "$STATE/submission.err" || rc=$?
printf '%s\n' "$rc" > "$STATE/submission.rc.tmp" && mv "$STATE/submission.rc.tmp" "$STATE/submission.rc"
[ "$rc" -eq 0 ] || { cat "$STATE/submission.json" "$STATE/submission.err" >&2; exit "$rc"; }
id="$(jq -er '.operation_id | select(type == "string" and length > 0)' "$STATE/submission.json")" \
  || { cat "$STATE/submission.json" >&2; exit 1; }
printf '%s\n' "$id" > "$STATE/operation_id.tmp" && mv "$STATE/operation_id.tmp" "$STATE/operation_id"
```

- There's no `--fast` or `--deep`, so the review runs at auto effort. `--target` isn't needed because the explicit `--base` is used exactly as given.
- The state directory sits outside the repository and isn't deleted by any cleanup step. That's what lets you recover the handle after closing the shell.
- If the submission exits nonzero, its JSON may contain a recovery command. Use that command and don't send a new submission.

## 3. Collect the stored result (use the same script to resume)

```sh
set -u
STATE="${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review/pinned-1111111"
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'No verified JSON parser.' >&2; exit 1; }
if [ -s "$STATE/result.json" ]; then cat "$STATE/result.json"; exit 0; fi
if [ ! -s "$STATE/operation_id" ]; then
  [ "$(cat "$STATE/submission.rc" 2>/dev/null)" = 0 ] \
    || { printf '%s\n' "Acceptance not recorded; inspect $STATE/submission.json for a recovery command. Do not resubmit." >&2; exit 1; }
  id="$(jq -er '.operation_id | select(type == "string" and length > 0)' "$STATE/submission.json")" || exit 1
  printf '%s\n' "$id" > "$STATE/operation_id.tmp" && mv "$STATE/operation_id.tmp" "$STATE/operation_id"
fi
id="$(cat "$STATE/operation_id")"
for out in "$STATE"/poll.*.out; do
  [ -e "$out" ] || continue
  [ -e "${out%.out}.rc" ] || mv "$out" "${out%.out}.uncommitted"
done
i=0
while :; do
  i=$((i + 1)); p="$STATE/poll.$(date +%Y%m%dT%H%M%S).$$.$i"
  rc=0
  "/opt/qodo tools/bin/qodo" review status "$id" --json > "$p.out" 2> "$p.err" || rc=$?
  printf '%s\n' "$rc" > "$p.rc.tmp" && mv "$p.rc.tmp" "$p.rc"
  case "$rc" in
    0) cp "$p.out" "$STATE/result.json.tmp" && mv "$STATE/result.json.tmp" "$STATE/result.json"
       cat "$STATE/result.json"; break ;;
    2) delay="$(jq -r 'if (.retry_after|type)=="number" and .retry_after>0 then .retry_after else 15 end' "$p.out")" || exit 1
       sleep "$delay" ;;
    *) cat "$p.out" "$p.err" >&2; exit "$rc" ;;
  esac
done
```

Optionally, to get the more detailed view of the same stored result:

```sh
"/opt/qodo tools/bin/qodo" review status "$(cat "$STATE/operation_id")" --extended --json
```

## What happens to the bytes when you resume

A poll only counts once its `.rc` file has been written in full; the script writes it to a temporary name and then renames it. Here's how each interruption point plays out:

- **Interrupted after status output was written but before its exit status was recorded:** the `poll.*.out` file has no matching `.rc` file. On resume it's renamed to `poll.*.uncommitted` and kept for diagnosis. It's never parsed, never used as the result and never used to set the polling delay. A new status poll of the same operation ID replaces it.
- **Interrupted after `.rc` was written with exit 0 but before `result.json` existed:** on resume the script polls the same ID again. The stored result can still be fetched until its returned `ttl` runs out, which is normally about an hour after completion.
- **Interrupted between submission and saving the `operation_id` file:** on resume the script reads the ID from the saved `submission.json`, but only if `submission.rc` recorded 0. No ID is ever made up.

## Pending evidence

| Item | State |
|---|---|
| Version 2.3.1 is 2.0.0 or newer; identity; help flags | You supplied these; reused as given |
| Pinned base `1111…1111` exists on the remote | Taken from you; not checked against the remote |
| `jq` available | Pending (step 2 checks it before submitting) |
| `/outside/context.json` contents, UTF-8 with no BOM, honest test claims | Pending; I haven't checked the file |
| Submission accepted and operation ID returned | Pending |
| Final status (exit 0, 2 or 1) | Pending |
| Context delivery (`meta.context.*`) and coverage completeness | Pending until there's a result |
| Findings (`introduced`, `still_open`, `resolved`, `dismissed`) | Pending; no review exists yet |

**What to check before you submit:**
- **Untracked credential files:** git status shows `../.aws/` and `../.gitconfig` as untracked. That suggests the repository root is your home directory, and an ordinary capture includes eligible untracked files. Confirm that these are excluded before you submit.
- **If status exits 1:** you get one collection retry after 15 seconds, and running step 3 again uses it. After a further failure, stop and keep the operation ID.