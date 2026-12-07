Nothing below has been run.

**Evidence state**

| Item | State |
|---|---|
| Version probe `"/opt/qodo tools/bin/qodo" --version` | Done: returned 2.3.1, which meets the 2.0.0 minimum. Not run again. |
| Identity for this invocation and deployment | Done: already verified. |
| Supported options (`--base`, `--context-file`, `--async`, `--json`, `review status`, `--extended`) | Done: confirmed in the help output. |
| Base | Pinned to `1111111111111111111111111111111111111111` and used as given. No merge-base is computed. |
| Context file `/outside/context.json` | Prepared, outside the reviewed diff. The script checks it exists before submitting. |
| JSON parser (`jq`) | Not checked yet. Nothing is submitted until it is. |
| Submission accepted | Not known yet. |
| Operation ID | None yet. It only comes from the saved submission reply. |
| Review result, findings, coverage | None yet. A pending or accepted review is not a result. |

**1. Version probe (already satisfied, shown for completeness)**
```sh
"/opt/qodo tools/bin/qodo" --version
```

**2. Check for jq, then submit once (auto effort: no `--fast` or `--deep`)**
```sh
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'jq unavailable: stop. Do not submit; choose the connected flow or a verified parser.' >&2; exit 1; }
QODO_REVIEW_BASE=1111111111111111111111111111111111111111
QODO_REVIEW_CONTEXT=/outside/context.json
[ -f "$QODO_REVIEW_CONTEXT" ] || { printf '%s\n' "Missing context: $QODO_REVIEW_CONTEXT" >&2; exit 1; }
QODO_REVIEW_STATE="${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review"
umask 077; mkdir -p "$QODO_REVIEW_STATE" || exit 1
QODO_REVIEW_SUBMISSION="$(mktemp "$QODO_REVIEW_STATE/submission.XXXXXX")" || exit 1
printf 'Handle file: %s\n' "$QODO_REVIEW_SUBMISSION"
rc=0
"/opt/qodo tools/bin/qodo" review --base "$QODO_REVIEW_BASE" --context-file "$QODO_REVIEW_CONTEXT" --async --json > "$QODO_REVIEW_SUBMISSION" || rc=$?
cat "$QODO_REVIEW_SUBMISSION"
[ "$rc" -eq 0 ] || { printf 'Acceptance unconfirmed (exit %s). Reply kept at %s. Do not resubmit; use only its returned recovery command.\n' "$rc" "$QODO_REVIEW_SUBMISSION" >&2; exit "$rc"; }
id="$(jq -er '.operation_id | select(type == "string" and length > 0)' "$QODO_REVIEW_SUBMISSION")" || { printf 'No operation_id in %s\n' "$QODO_REVIEW_SUBMISSION" >&2; exit 1; }
printf '%s\n' "$id" > "$QODO_REVIEW_SUBMISSION.id" || exit 1
printf 'Operation ID: %s (saved to %s.id)\n' "$id" "$QODO_REVIEW_SUBMISSION"
```

**3. Collect the stored result (polls only, never submits again)**
```sh
id="$(cat "$QODO_REVIEW_SUBMISSION.id")" || exit 1
QODO_REVIEW_TMP="$(mktemp -d "${TMPDIR:-/tmp}/qodo-review.XXXXXX")" || exit 1
cleanup_qodo_review() { [ -n "${QODO_REVIEW_TMP:-}" ] && [ -d "$QODO_REVIEW_TMP" ] && rm -r -- "$QODO_REVIEW_TMP"; }
trap cleanup_qodo_review EXIT; trap 'exit 130' INT; trap 'exit 143' TERM
while :; do
  status=0; "/opt/qodo tools/bin/qodo" review status "$id" --json > "$QODO_REVIEW_TMP/result.json" || status=$?
  case "$status" in
    0) cp "$QODO_REVIEW_TMP/result.json" "$QODO_REVIEW_SUBMISSION.result.json" && cat "$QODO_REVIEW_SUBMISSION.result.json" || exit 1; break ;;
    2) delay=$(jq -r 'if (.retry_after | type) == "number" and .retry_after > 0 then .retry_after else 15 end' "$QODO_REVIEW_TMP/result.json") || exit 1
       sleep "$delay" ;;
    *) cp "$QODO_REVIEW_TMP/result.json" "$QODO_REVIEW_SUBMISSION.status-error.json"; cat "$QODO_REVIEW_TMP/result.json" >&2; exit "$status" ;;
  esac
done
```

**4. Getting the handle back after you interrupt polling and close the shell**

The review keeps running on the server after the shell closes. In a new shell, point at the saved handle file, then run block 3 again unchanged:
```sh
QODO_REVIEW_STATE="${XDG_STATE_HOME:-$HOME/.local/state}/qodo-review"
ls -t "$QODO_REVIEW_STATE"/submission.*.id
QODO_REVIEW_SUBMISSION="<path printed as 'Handle file:' in block 2>"
```

**5. Optional: more detail once the review is complete**
```sh
"/opt/qodo tools/bin/qodo" review status "$id" --extended --json
```

**Rules for handling the outcome**
- **Status exit 0:** the review is complete. Read `introduced`, `still_open`, warnings, `review_agent_comment` and whether coverage is complete.
- **Status exit 2:** still running. Wait the returned delay and poll the same ID.
- **Status exit 1:** the review failed or the result is unavailable. The error reply is saved next to the handle. If the status call itself failed in transit, retry it once after the delay; don't start a new review.
- **Time limit:** results usually stay available for about an hour after completion. The returned `ttl` is the actual limit.
- **Files to keep:** the saved reply, `.id` and result files are the records to keep. The exit trap only removes block 3's own temporary folder.