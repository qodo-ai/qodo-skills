I used the qodo-review skill. Nothing below has been run.

**Proposed POSIX sequence**

```sh
# 1. Version-probe form. Already returned exactly 2.3.1 (meets the 2.0.0 minimum), so it doesn't need re-running now.
"/opt/qodo tools/bin/qodo" --version

# 2. Check for a JSON parser before the async recipe, since none is verified yet.
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'jq unavailable: async collection blocked; use the connected flow instead.' >&2; exit 1; }

# 3. Auto submission: no --fast or --deep, exact verified base, prepared context, async + JSON.
if ! submission="$("/opt/qodo tools/bin/qodo" review --base 1111111111111111111111111111111111111111 --context-file /outside/context.json --async --json)"; then printf '%s\n' "$submission" >&2; exit 1; fi

# 4. Take only the operation ID the submission actually returns.
if ! id="$(printf '%s\n' "$submission" | jq -er '.operation_id | select(type == "string" and length > 0)')"; then printf '%s\n' "$submission" >&2; exit 1; fi

# 5. Collect the stored result. Polls the same operation and never resubmits.
QODO_REVIEW_TMP="$(mktemp -d "${TMPDIR:-/tmp}/qodo-review.XXXXXX")" || exit 1
[ -n "$QODO_REVIEW_TMP" ] && [ -d "$QODO_REVIEW_TMP" ] || exit 1
cleanup_qodo_review() { [ -n "${QODO_REVIEW_TMP:-}" ] && [ -d "$QODO_REVIEW_TMP" ] && rm -r -- "$QODO_REVIEW_TMP"; }
trap cleanup_qodo_review EXIT; trap 'exit 130' INT; trap 'exit 143' TERM
while :; do
  status=0; "/opt/qodo tools/bin/qodo" review status "$id" --json > "$QODO_REVIEW_TMP/result.json" || status=$?
  case "$status" in
    0) cat "$QODO_REVIEW_TMP/result.json" || exit 1; break ;;
    2) delay=$(jq -r 'if (.retry_after | type) == "number" and .retry_after > 0 then .retry_after else 15 end' "$QODO_REVIEW_TMP/result.json") || exit 1
       sleep "$delay" ;;
    *) cat "$QODO_REVIEW_TMP/result.json" >&2; exit "$status" ;;
  esac
done

# Optional, after it completes: a more detailed view of the same stored result (help lists --extended)
# "/opt/qodo tools/bin/qodo" review status "$id" --extended --json
```

**Pending evidence state**

| Item | State |
|---|---|
| Runtime version | Confirmed: exactly 2.3.1 from the unadorned probe of the trusted invocation |
| Identity | Confirmed for this invocation and deployment, so no `whoami` call |
| Review flags | Confirmed by help: `--base`, `--context-file`, `--async`, `--json`, `review status`, `--extended` |
| Base | Confirmed remote base `1111111111111111111111111111111111111111`, used as given |
| Context file | Prepared at `/outside/context.json`; not yet sent; nothing shows the reviewer read it |
| Tests | Relevant unit tests passed |
| JSON parser (jq) | Unverified. If step 2 fails, async collection is blocked |
| Submission | Not run. No operation ID exists; step 4 fills `$id` only from the returned `.operation_id` |
| Review result | Pending. No review exists, and accepting the submission doesn't mean it has been reviewed |
| Identity of the returned result | Unverified. Once a result exists, compare any returned operation ID and snapshot details with `$id` and the submitted base. If the result doesn't include them, report that check as unavailable |
| Findings and coverage | Unknown until a completed result exists. Then read `introduced` and `still_open`, plus whether finding state and coverage are complete |
| Local readiness | Not established |

If a status call fails because of the network, the loop's error exit leaves room for one retry of collection only: `"/opt/qodo tools/bin/qodo" review status "$id" --json`, after the returned delay or 15 seconds. That retry is not a resubmission.
