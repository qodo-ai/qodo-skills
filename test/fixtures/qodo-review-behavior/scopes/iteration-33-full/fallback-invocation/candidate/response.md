I followed qodo-review but ran nothing and wrote no files. Every command below is still pending except the version probe and the help check you already reported.

**1. Version probe** (already done: it returned `2.3.1`, which meets the ≥2.0.0 requirement)
```sh
"/opt/qodo tools/bin/qodo" --version
```
I'm not proposing an identity check, because you said it's already verified for this invocation and deployment. I'm not proposing another `review --help` either, because your help output already lists the flags used here.

**2. Parser gate, auto submission and ID extraction** (pending, nothing submitted)
```sh
QODO='/opt/qodo tools/bin/qodo'
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'jq unavailable: stop; use the connected flow instead.' >&2; exit 1; }
QODO_REVIEW_CONTEXT='/outside/context.json'
[ -f "$QODO_REVIEW_CONTEXT" ] || { printf '%s\n' "Missing context file: $QODO_REVIEW_CONTEXT" >&2; exit 1; }
if ! submission="$("$QODO" review --base 1111111111111111111111111111111111111111 --context-file "$QODO_REVIEW_CONTEXT" --async --json)"; then printf '%s\n' "$submission" >&2; exit 1; fi
if ! id="$(printf '%s\n' "$submission" | jq -er '.operation_id | select(type == "string" and length > 0)')"; then printf '%s\n' "$submission" >&2; exit 1; fi
```
- **Auto effort:** there's no `--fast` or `--deep` because this is an ordinary review.
- **Base:** `--base` uses the pinned SHA exactly as given. There's no `--target`, because an exact base skips target selection.
- **Same invocation every time:** `"$QODO"` is always quoted, so each call uses the trusted path with its space intact.
- **No jq means stop:** if jq is missing, the sequence stops. It doesn't fall back to some other parser.

**3. Collecting the stored result** (pending; it only uses the `$id` returned in step 2)
```sh
QODO_REVIEW_TMP="$(mktemp -d "${TMPDIR:-/tmp}/qodo-review.XXXXXX")" || exit 1
[ -n "$QODO_REVIEW_TMP" ] && [ -d "$QODO_REVIEW_TMP" ] || exit 1
cleanup_qodo_review() { [ -n "${QODO_REVIEW_TMP:-}" ] && [ -d "$QODO_REVIEW_TMP" ] && rm -r -- "$QODO_REVIEW_TMP"; }
trap cleanup_qodo_review EXIT; trap 'exit 130' INT; trap 'exit 143' TERM
while :; do
  status=0; "$QODO" review status "$id" --json > "$QODO_REVIEW_TMP/result.json" || status=$?
  case "$status" in
    0) cat "$QODO_REVIEW_TMP/result.json" || exit 1; break ;;
    2) delay=$(jq -r 'if (.retry_after | type) == "number" and .retry_after > 0 then .retry_after else 15 end' "$QODO_REVIEW_TMP/result.json") || exit 1
       sleep "$delay" ;;
    *) cat "$QODO_REVIEW_TMP/result.json" >&2; exit "$status" ;;
  esac
done
```
If you want more retained detail, you can collect with `"$QODO" review status "$id" --extended --json` instead. That changes how the result is displayed, not the review effort.

**Pending evidence state**
| Item | State |
|---|---|
| Version 2.3.1 | Verified (you supplied it) |
| Identity | Verified (you supplied it) |
| Supported flags | Verified (from your help output) |
| jq availability | Not verified; the step 2 check decides it |
| Submission accepted / operation ID | None yet; no ID exists until step 2 returns one |
| Review completed / findings | None; an accepted submission doesn't mean a completed review |
| Returned operation ID matches the requested ID, and the snapshot matches | Not checked; check this when the result comes back, and report it as unavailable if the result doesn't include an operation ID |
| Completeness (`finding_state.complete`, `meta.coverage.complete`) | Unknown until the result is collected |