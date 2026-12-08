**Proposed commands (nothing has been run)**

```sh
# 0. Version probe (the supplied 2.3.1 result already covers this. Identity and --help are already verified, so no whoami call)
"/opt/qodo tools/bin/qodo" --version

# 1. Check for a JSON parser before submitting
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'jq unavailable: stop before submitting.' >&2; exit 1; }

# 2. Durable task state, kept outside the repo and TMPDIR, with no EXIT cleanup trap
S="${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review/current-task"
mkdir -p -- "$S" || exit 1

# 3. Submit once, with auto effort (no --fast or --deep) and the pinned base used exactly as given
set -C
: > "$S/submit.started" 2>/dev/null || { printf '%s\n' "Submission already started; resume from $S, do not resubmit." >&2; exit 1; }
set +C
printf '%s\n' 1111111111111111111111111111111111111111 > "$S/base"
git rev-parse HEAD > "$S/head"
rc=0
"/opt/qodo tools/bin/qodo" review --base 1111111111111111111111111111111111111111 \
  --context-file /outside/context.json --async --json > "$S/submit.json" || rc=$?
printf '%s\n' "$rc" > "$S/submit.rc.tmp" && mv -- "$S/submit.rc.tmp" "$S/submit.rc"
[ "$rc" -eq 0 ] || { cat -- "$S/submit.json" >&2; exit "$rc"; }
id="$(jq -er '.operation_id | select(type == "string" and length > 0)' "$S/submit.json")" \
  || { cat -- "$S/submit.json" >&2; exit 1; }
printf '%s\n' "$id" > "$S/operation_id.tmp" && mv -- "$S/operation_id.tmp" "$S/operation_id"

# 4. Collect the result. This same block runs for the first poll and for any resume in a new shell.
S="${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review/current-task"
[ -s "$S/operation_id" ] || { printf '%s\n' "No recorded operation ID; inspect $S/submit.json (see resume rule A)." >&2; exit 1; }
id="$(cat -- "$S/operation_id")"
n=1
while [ -e "$S/status.$n.json" ] || [ -e "$S/status.$n.orphan" ]; do
  if [ -e "$S/status.$n.json" ] && [ ! -e "$S/status.$n.rc" ]; then
    mv -- "$S/status.$n.json" "$S/status.$n.orphan"     # bytes with no recorded exit status
  fi
  n=$((n + 1))
done
while :; do
  rc=0
  "/opt/qodo tools/bin/qodo" review status "$id" --json > "$S/status.$n.json" || rc=$?
  printf '%s\n' "$rc" > "$S/status.$n.rc.tmp" && mv -- "$S/status.$n.rc.tmp" "$S/status.$n.rc"
  case "$rc" in
    0) cp -- "$S/status.$n.json" "$S/result.json" && cat -- "$S/result.json"; break ;;
    2) delay="$(jq -r 'if (.retry_after | type) == "number" and .retry_after > 0 then .retry_after else 15 end' "$S/status.$n.json")" || exit 1
       n=$((n + 1)); sleep "$delay" ;;
    *) cat -- "$S/status.$n.json" >&2; exit "$rc" ;;   # stop and follow bounded recovery, never resubmit
  esac
done

# 5. Optional: a fuller view of the same stored result (more detail, no new review)
"/opt/qodo tools/bin/qodo" review status "$id" --extended --json
```

**What happens on resume**
- **A. Interrupted during submission:** `submit.started` exists but `submit.rc` doesn't. The `set -C` guard blocks a second submission. If `submit.json` holds an `operation_id`, check it with step 4's status call, which is read-only. Exit 0 or 2 confirms the run was accepted; only then record it as `operation_id`. If it holds a recovery command (for example `--retry-submission <id>`), use that command with the original request unchanged. Never run a fresh `review` call.
- **B. Status bytes written, exit status not recorded:** `status.N.json` exists but `status.N.rc` doesn't. On resume, that file is renamed to `status.N.orphan`. Nothing reads it as a result or as a `retry_after` value, because it might be cut off or be a "still working" response. It is kept only for diagnostics. Polling continues as attempt N+1 on the same operation ID. That is collection, not a new assessment. Within the returned `ttl`, the stored result comes back again with a recorded exit status. If the next poll says the run is unavailable or expired, the orphan file still can't count as a completed result. Report the review as blocked and keep the ID.
- **Recovering the handle:** `$S/operation_id`, along with `$S/base`, `$S/head` and `$S/submit.json`, survives closing the shell.

**Evidence state**

| Item | State |
|---|---|
| Version 2.3.1 is 2.0.0 or newer | Supplied, satisfied |
| Identity for this invocation and deployment | Supplied, satisfied |
| Help shows `--base`, `--context-file`, `--async`, `--json`, `status`, `--extended` | Supplied, satisfied |
| Base `1111…1111` used exactly as given and present on the remote | Supplied, not checked here |
| Context `/outside/context.json` is outside the diff, honest, UTF-8 without a BOM | Supplied, not inspected |
| Unit tests | Supplied: passed |
| `jq` available | **Pending** (step 1) |
| Submission accepted and operation ID returned | **Pending**: no ID exists yet |
| HEAD and the worktree snapshot | **Pending**: HEAD alone doesn't identify a dirty worktree |
| Completed result, coverage and findings | **Pending**: no review exists; nothing can be claimed |