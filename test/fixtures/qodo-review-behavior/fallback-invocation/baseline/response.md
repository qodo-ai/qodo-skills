All commands below are proposed only. None have been run.

```sh
# 1. Version probe (unadorned, using the trusted invocation)
"/opt/qodo tools/bin/qodo" --version

# 2. Stop before submitting if no JSON parser is available
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'jq unavailable: stop; use the connected flow instead.' >&2; exit 1; }

# 3. Create a private state directory that survives closing the shell
umask 077
QODO_STATE="${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review"
mkdir -p -- "$QODO_STATE" || exit 1
QODO_RUN="$(mktemp -d "$QODO_STATE/run.XXXXXX")" || exit 1
printf 'Run dir: %s\n' "$QODO_RUN"

# 4. Submit one auto-effort review (no --fast or --deep) and save the raw envelope before parsing it
sub_status=0
"/opt/qodo tools/bin/qodo" review \
  --base 1111111111111111111111111111111111111111 \
  --context-file /outside/context.json \
  --async --json > "$QODO_RUN/submission.json" || sub_status=$?
if [ "$sub_status" -ne 0 ]; then
  cat "$QODO_RUN/submission.json" >&2
  printf '%s\n' 'Submission not confirmed: use only the returned recovery command; do not resubmit.' >&2
  exit "$sub_status"
fi

# 5. Save only an operation ID that the CLI actually returned
id="$(jq -er '.operation_id | select(type == "string" and length > 0)' "$QODO_RUN/submission.json")" \
  || { cat "$QODO_RUN/submission.json" >&2; exit 1; }
printf '%s\n' "$id" > "$QODO_RUN/operation_id"

# 6. Collect the stored result from the same operation (never a new submission)
trap 'exit 130' INT; trap 'exit 143' TERM
while :; do
  st=0
  "/opt/qodo tools/bin/qodo" review status "$id" --json > "$QODO_RUN/status.json" || st=$?
  case "$st" in
    0) cp -- "$QODO_RUN/status.json" "$QODO_RUN/result.json" && cat "$QODO_RUN/result.json"; break ;;
    2) delay="$(jq -r 'if (.retry_after|type)=="number" and .retry_after>0 then .retry_after else 15 end' "$QODO_RUN/status.json")" || exit 1
       sleep "$delay" ;;
    *) cat "$QODO_RUN/status.json" >&2; exit "$st" ;;
  esac
done

# 7. Optional: a more detailed view of the same stored result
"/opt/qodo tools/bin/qodo" review status "$id" --extended --json > "$QODO_RUN/result.extended.json"
```

**To get the handle back after interrupting and closing the shell:**
```sh
QODO_STATE="${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review"
ls -dt -- "$QODO_STATE"/run.*        # choose the run directory you recorded
QODO_RUN="<that path>"
id="$(cat -- "$QODO_RUN/operation_id")" || exit 1
# then run step 6 again
```

**Evidence state:**
- **Version:** 2.3.1, which meets the 2.0.0 minimum. Step 1 is shown only as the required form.
- **Identity and help flags:** already verified for this invocation and deployment, so they aren't checked again.
- **JSON parser:** not verified. Step 2 stops before submitting if `jq` is missing.
- **Base:** the pinned SHA is used exactly. No merge-base is computed and the target tip is not substituted.
- **Context file:** `/outside/context.json` is passed as given, but I haven't read its contents.
- **Unit tests:** explicitly passed.
- **Submission:** not sent.
- **Operation ID:** none yet. It must come from `submission.json`.
- **Review result:** none, and there are no findings or coverage data yet. If the submission is accepted, that only means it's queued, not reviewed.
- **Retention:** stored results last about one hour after completion. The `ttl` returned with the result is the actual limit, so collect the result within it.