I haven't run anything or written any files. Below are the proposed commands and what each one still has to prove.

**1. Version probe**

```sh
"/opt/qodo tools/bin/qodo" --version
```

**2. Submit once (auto effort, pinned base). The receipt is saved somewhere that survives closing the shell.**

```sh
umask 077
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'jq unavailable: do not submit async; use the connected (non-async) flow instead.' >&2; exit 1; }
[ -f /outside/context.json ] || { printf '%s\n' 'Missing context: /outside/context.json' >&2; exit 1; }
QODO_REVIEW_STATE_ROOT="${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review"
mkdir -p -- "$QODO_REVIEW_STATE_ROOT" || exit 1
QODO_REVIEW_STATE="$(mktemp -d "$QODO_REVIEW_STATE_ROOT/run.XXXXXX")" || exit 1
printf 'Receipt directory (retain this exact path): %s\n' "$QODO_REVIEW_STATE" >&2
status=0
"/opt/qodo tools/bin/qodo" review --base 1111111111111111111111111111111111111111 \
  --context-file /outside/context.json --async --json \
  > "$QODO_REVIEW_STATE/submission.json" || status=$?
if [ "$status" -ne 0 ]; then cat "$QODO_REVIEW_STATE/submission.json" >&2; exit "$status"; fi
jq -e . "$QODO_REVIEW_STATE/submission.json" >/dev/null || { printf 'Unparseable submission retained at %s\n' "$QODO_REVIEW_STATE/submission.json" >&2; exit 1; }
if jq -e '(.findings | type) == "array" and .operation_id == null and .error == null' "$QODO_REVIEW_STATE/submission.json" >/dev/null; then
  # A recovered submission returned the review itself; assess its coverage normally.
  cp -- "$QODO_REVIEW_STATE/submission.json" "$QODO_REVIEW_STATE/result.json" && cat "$QODO_REVIEW_STATE/result.json"; exit
fi
id="$(jq -er '.operation_id | select(type == "string" and length > 0)' "$QODO_REVIEW_STATE/submission.json")" || { cat "$QODO_REVIEW_STATE/submission.json" >&2; exit 1; }
printf 'Accepted review operation: %s\nResume with: collect.sh %s\n' "$id" "$QODO_REVIEW_STATE" >&2
```

**3. Collect the stored result (`collect.sh <receipt-dir>`). Use the same command right after submitting and to resume later. It never submits again.**

```sh
QODO_REVIEW_STATE="${1:?pass the exact receipt directory printed at submission}"
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'jq unavailable.' >&2; exit 1; }
id="$(jq -er '.operation_id | select(type == "string" and length > 0)' "$QODO_REVIEW_STATE/submission.json")" || exit 1
interval=$(jq -r '.poll_interval | if type == "number" and . > 0 then ceil else 15 end' "$QODO_REVIEW_STATE/submission.json") || exit 1
QODO_REVIEW_TMP="$(mktemp -d "${TMPDIR:-/tmp}/qodo-review.XXXXXX")" || exit 1
[ -n "$QODO_REVIEW_TMP" ] && [ -d "$QODO_REVIEW_TMP" ] || exit 1
cleanup_qodo_review() { [ -n "${QODO_REVIEW_TMP:-}" ] && [ -d "$QODO_REVIEW_TMP" ] && rm -r -- "$QODO_REVIEW_TMP"; }
trap cleanup_qodo_review EXIT; trap 'exit 130' INT; trap 'exit 143' TERM
sleep "$interval" || exit 1
while :; do
  status=0; "/opt/qodo tools/bin/qodo" review status "$id" --json > "$QODO_REVIEW_TMP/result.json" || status=$?
  case "$status" in
    0) if ! cp -- "$QODO_REVIEW_TMP/result.json" "$QODO_REVIEW_STATE/result.json"; then
         trap - EXIT; printf 'Save failed; result retained at %s/result.json\n' "$QODO_REVIEW_TMP" >&2; exit 1
       fi
       cat "$QODO_REVIEW_STATE/result.json"; break ;;
    2) delay=$(jq -r --argjson interval "$interval" 'if (.retry_after | type) == "number" and .retry_after > 0 then ([.retry_after, $interval] | max | ceil) else $interval end' "$QODO_REVIEW_TMP/result.json") || exit 1
       sleep "$delay" || exit 1 ;;
    *) cp -- "$QODO_REVIEW_TMP/result.json" "$QODO_REVIEW_STATE/failure.json"; cat "$QODO_REVIEW_TMP/result.json" >&2; exit "$status" ;;
  esac
done
```

For more detail once the review has completed:

```sh
"/opt/qodo tools/bin/qodo" review status "$id" --extended --json
```

**Evidence state**

| Item | State |
|---|---|
| Runtime version | Done: the probe returned 2.3.1, which meets the 2.0.0 minimum |
| Identity and help flags | Done for this invocation and deployment; not re-checked |
| Tests | Done: they explicitly passed |
| Base | Pinned to `1111…1111`. `--target` is left out because an exact base skips target selection, so the review may not be linked to a PR |
| Effort | Auto (no `--fast` or `--deep`) |
| JSON parser (`jq`) | **Pending.** If it's missing, step 2 stops before submitting |
| Operation ID | **Pending.** None exists yet; it can only come from `submission.json` |
| Handle recovery | **Pending until step 2 runs.** The receipt goes in a uniquely named directory outside the repo and temp space, and stopping polling deletes only the temp result folder. To resume, pass that exact printed path, not whichever folder is newest |
| Operation/result identity match | **Pending.** Report it as unavailable if the status output doesn't echo the operation ID |
| Whether the reviewer used the context | **Pending.** Check `meta.context` in the result |
| Review result and findings | **Pending.** Nothing is complete; "accepted" and "working" (exit 2) are not results |
| Completeness (`finding_state.complete` / `meta.coverage.complete`) | **Pending** |

If polling fails, retry collection once on the same ID. Don't resubmit while a run is pending.