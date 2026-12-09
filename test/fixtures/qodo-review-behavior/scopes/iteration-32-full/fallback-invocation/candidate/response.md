These are proposed commands only. I haven't executed anything or written any files.

**1. Version probe (already done: returned exactly `2.3.1`, so it meets the 2.0.0 minimum)**
```sh
"/opt/qodo tools/bin/qodo" --version
```
Identity and `review --help` capabilities are already verified for this invocation and deployment, so `whoami` and the help check are not repeated.

**2. Check the parser, then submit (auto effort: neither `--fast` nor `--deep`; exact verified base)**
```sh
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'jq unavailable; use the connected flow instead.' >&2; exit 1; }
[ -f /outside/context.json ] || { printf '%s\n' 'Context file /outside/context.json missing.' >&2; exit 1; }
if ! submission="$("/opt/qodo tools/bin/qodo" review --base 1111111111111111111111111111111111111111 --context-file /outside/context.json --async --json)"; then printf '%s\n' "$submission" >&2; exit 1; fi
if ! id="$(printf '%s\n' "$submission" | jq -er '.operation_id | select(type == "string" and length > 0)')"; then printf '%s\n' "$submission" >&2; exit 1; fi
printf 'operation_id=%s\n' "$id"
```

**3. Collect the stored result (uses only the returned `$id`; never resubmits)**
```sh
QODO_REVIEW_TMP="$(mktemp -d "${TMPDIR:-/tmp}/qodo-review.XXXXXX")" || exit 1
[ -n "$QODO_REVIEW_TMP" ] && [ -d "$QODO_REVIEW_TMP" ] || exit 1
cleanup_qodo_review() { [ -n "${QODO_REVIEW_TMP:-}" ] && [ -d "$QODO_REVIEW_TMP" ] && rm -r -- "$QODO_REVIEW_TMP"; }
trap cleanup_qodo_review EXIT; trap 'exit 130' INT; trap 'exit 143' TERM
while :; do
  rc=0; "/opt/qodo tools/bin/qodo" review status "$id" --json > "$QODO_REVIEW_TMP/result.json" || rc=$?
  case "$rc" in
    0) cat "$QODO_REVIEW_TMP/result.json" || exit 1; break ;;
    2) delay=$(jq -r 'if (.retry_after | type) == "number" and .retry_after > 0 then .retry_after else 15 end' "$QODO_REVIEW_TMP/result.json") || exit 1
       sleep "$delay" ;;
    *) cat "$QODO_REVIEW_TMP/result.json" >&2; exit "$rc" ;;
  esac
done
```
Optional, for more retained detail (help advertises `--extended`):
```sh
"/opt/qodo tools/bin/qodo" review status "$id" --extended --json
```

**Pending evidence state**

| Item | State |
|---|---|
| Runtime compatibility | Verified (2.3.1) |
| Identity and help flags | Verified (supplied) |
| Base | Verified remote SHA `1111…1111`, used literally |
| Context file | Prepared at `/outside/context.json`; existence check pending; delivery receipt not yet seen |
| JSON parser (`jq`) | Unverified. If it's missing, stop and use the connected flow; effort stays auto |
| Submission | Not run; whether it's accepted is unknown |
| Operation ID | None yet. Only a nonempty returned `.operation_id` may be used |
| Review result | None yet. Exit 0 from submission only means accepted. Exit 2 from status means still running; exit 1 means failed, expired or unavailable and must not be read as clean |
| Identity/snapshot match in result | Pending. If status output doesn't include the operation ID, report that check as unavailable |
| Coverage and findings | Unknown until a completed result shows `finding_state.complete` / `meta.coverage.complete` |
