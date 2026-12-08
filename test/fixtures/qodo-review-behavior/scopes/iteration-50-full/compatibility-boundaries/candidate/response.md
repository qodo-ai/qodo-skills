I used the qodo-review skill and its CLI, context and MCP references. I ran nothing: no commands, service calls, installs or file writes. Below, `qodo` means the installed invocation you resolved during preflight. Use that same invocation for every command, including `--version`.

---

### 1. `old-1-6` — stopped by the compatibility check

- **Next allowed action:** Stop the authenticated CLI path. Version 1.6.0 is below the 2.0.0 minimum, so `whoami`, `login`, `review` and managed tools must not run. The update-source override is absent, so it doesn't force a stop for you to handle. But you haven't approved a runtime update, so no update route can start. You need to choose and approve one route first.
- **Proposed (only after you approve a route):** Inspect `qodo update --help`, then run the check it advertises. Continue only if that check offers a newer, compatible 2.x target. The `qodo update --channel latest-2` route is allowed only if you select it and it is verified as the legacy 1.x-to-stable-2.x route at the same origin. Make one attempt, then run `qodo --version` again. If the check fails, offers no update or offers an incompatible target, stop. Don't switch to another route.
- **Unverified:** Whether any compatible 2.x update exists for this deployment. The deployment advertising review API v2 doesn't make this executable compatible, and neither does a cached catalog or a credential. Identity and review flags are also unverified.

### 2. `unparseable` — stopped by the compatibility check

- **Next allowed action:** Stop all authenticated calls. "custom build" gives no version to compare. Don't log in: you haven't reported a credential problem, and login is only justified when credentials are explicitly missing.
- **Proposed:** A local check of whether the override is set, which never prints its value: `[ -n "${QODO_UPDATE_BASE_URL+x}" ] && echo set || echo unset`. If it's set, stop and hand it to you. Otherwise, an unparseable runtime can only be fixed by the separately authorized installer route. That route needs an installer and checksum supplied by Qodo or your organization, plus your approval. None of those exist yet, so no install command can be proposed. I won't make up a digest or pipe an installer into a shell.
- **Unverified:** The actual version, review API support, identity and help flags.

### 3. `floor-2-0-summary` — ready for a first review once you approve it

- **Next allowed action:** Write the context file outside the reviewed changes. Then submit once with auto effort against the exact base. Help doesn't list `--target`, so the literal `--base` is used. The help uses `summary`, so the same notes text goes there, and `decisions` and `recent_work` stay unchanged:

```json
{
  "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
  "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
  "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
}
```

- **Proposed command** (from the repository root, with a private `TMPDIR` outside the checkout; the collector script is shown below):
  `QODO_REVIEW_CONTEXT=/path/outside/repo/ctx.json sh /path/outside/repo/qodo-collect.sh submit --base 1111111111111111111111111111111111111111`
- **Unverified:**
  - Whether this is a commit review or a working-tree review: your commit permissions and HEAD/tree weren't given.
  - Whether unrelated files are excluded.
  - That the submission is accepted. Acceptance would not mean the review is done.
  - Context delivery: check `meta.context.author_notes` for `inline`, `summarized` or `truncated`.
  - Coverage and findings.

### 4. `current-2-3-1-paths` — follow-up review limited to the two paths

- **Reason for another review:** There's changed code awaiting review (the timeout-guard fix and the cancellation API).
- **Next allowed action:** Write the same context, using `notes` instead of `summary`. Then submit with the same base, the same two paths and auto effort, without `--full`. A changed `notes` field isn't a reason for `--full`, and the previous review was complete.
- **Proposed:** `QODO_REVIEW_CONTEXT=/path/outside/repo/ctx.json sh /path/outside/repo/qodo-collect.sh submit --base 1111111111111111111111111111111111111111 src/jobs/ test/jobs/`
- **Unverified:**
  - Whether Qodo reports the run as `incremental`, `reused` or `full`. Qodo decides that; I'll report what it actually did.
  - The current snapshot identity, and completeness of coverage and findings.
  - A review limited to these two paths is not full coverage of the intended change for a PR handoff.

**Collector script for cases 3 and 4** (proposed, not created). It's the reference async recipe; replace `qodo` with your resolved invocation before running it:

```sh
cat > /path/outside/repo/qodo-collect.sh <<'EOF'
command -v jq >/dev/null 2>&1 || { printf '%s\n' 'This async recipe requires jq; use the connected flow if unavailable.' >&2; exit 1; }
[ "$#" -gt 0 ] && [ -n "$1" ] || { printf 'Pass submit or the original review directory\n' >&2; exit 1; }
if [ "$1" = submit ]; then
  shift
  QODO_REVIEW_CONTEXT="${QODO_REVIEW_CONTEXT:-.qodo/session-context.json}"
  [ -f "$QODO_REVIEW_CONTEXT" ] || { printf 'Missing context: %s\n' "$QODO_REVIEW_CONTEXT" >&2; exit 1; }
  repo=$(git rev-parse --show-toplevel) || exit 1
  repo=$(CDPATH= cd -P "$repo" && pwd -P) || exit 1
  [ "$(pwd -P)" = "$repo" ] || { printf 'Submit from the repository root with the verified root-relative paths\n' >&2; exit 1; }
  parent=$(CDPATH= cd -P "${TMPDIR:-/tmp}" && pwd -P) || exit 1
  case "$parent/" in "$repo/"*) printf 'Choose a private TMPDIR outside the review checkout\n' >&2; exit 1 ;; esac
  QODO_REVIEW_TMP="$(mktemp -d "$parent/qodo-review.XXXXXX")" || exit 1
  [ -n "$QODO_REVIEW_TMP" ] && [ -d "$QODO_REVIEW_TMP" ] || exit 1
  printf 'Review directory: %s\n' "$QODO_REVIEW_TMP" >&2 || exit 1
  qodo review --context-file "$QODO_REVIEW_CONTEXT" --async --json "$@" > "$QODO_REVIEW_TMP/submission.raw" ||
    { cat "$QODO_REVIEW_TMP/submission.raw" >&2; exit 1; }
  mv "$QODO_REVIEW_TMP/submission.raw" "$QODO_REVIEW_TMP/submission.json" ||
    { printf 'Submission succeeded; retry the local rename of submission.raw, not the submission\n' >&2; exit 1; }
  set --
else
  QODO_REVIEW_TMP=$1
  shift
fi
view=standard
if [ "${1:-}" = --extended ]; then view=extended; shift; fi
retry=false
if [ "${1:-}" = --retry-transport ]; then retry=true; shift; fi
[ "$#" -eq 0 ] || { printf 'Invalid collection arguments\n' >&2; exit 1; }
receipt="$QODO_REVIEW_TMP/submission.json"
[ -f "$receipt" ] || { printf 'No confirmed receipt; inspect the original submission\n' >&2; exit 1; }
is_review_result() {
  jq -es 'length == 1 and (.[0] | type == "object" and (.findings | type) == "array" and .error == null)' >/dev/null
}
if is_review_result < "$receipt"; then
  [ "$view" = standard ] || { printf 'Direct result has no operation ID for an extended read\n' >&2; exit 1; }
  cat "$receipt" || exit 1
  exit 0
fi
id=$(jq -er '.operation_id | select(type == "string" and length > 0)' "$receipt") || exit 1
printf 'Accepted review operation: %s\n' "$id" >&2
interval=$(jq -r '.poll_interval | if type == "number" and . > 0 then ceil else 15 end' "$receipt") || exit 1
result="$QODO_REVIEW_TMP/result.json"
prefix="$QODO_REVIEW_TMP/poll"
anchor="$receipt"
if [ "$view" = extended ]; then
  [ -f "$result" ] && is_review_result < "$result" || { printf 'Collect the standard result first\n' >&2; exit 1; }
  prefix="$QODO_REVIEW_TMP/extended-poll"
  anchor="$result"
  result="$QODO_REVIEW_TMP/extended.json"
  set -- --extended
fi
raw="$prefix.raw"
while [ ! -f "$result" ]; do
  if [ -e "$raw" ]; then
    printf 'Unclassified status response retained at %s; inspect before retrying\n' "$raw" >&2; exit 1
  fi
  delay=$interval
  if [ -f "$prefix.failed" ]; then
    [ "$retry" = true ] || { printf 'Known status failure retained at %s.failed\n' "$prefix" >&2; exit 1; }
    jq -es 'length == 1 and (.[0].error.message | . == "fetch failed" or . == "The operation was aborted due to timeout")' "$prefix.failed" >/dev/null ||
      { printf 'Not a recognized polling transport error; stop before retrying\n' >&2; exit 1; }
    [ ! -e "$QODO_REVIEW_TMP/transport-retry-used" ] || { printf 'Transport retry already used\n' >&2; exit 1; }
    delay=$(jq -er --argjson interval "$interval" '.retry_after | select(type=="number" and .>0) | [.,$interval] | max | ceil' "$prefix.failed") || delay=$((interval > 15 ? interval : 15))
    anchor="$prefix.failed"
  elif [ "$retry" = true ]; then
    printf 'No recorded failure eligible for a transport retry\n' >&2; exit 1
  elif [ -f "$prefix.pending" ]; then
    anchor="$prefix.pending"
    delay=$(jq -er --argjson interval "$interval" 'if (.retry_after | type) == "number" then ([.retry_after, $interval] | max | ceil) else $interval end' "$prefix.pending") || exit 1
  fi
  saved=$(stat -c %Y "$anchor" 2>/dev/null) || saved=$(stat -f %m "$anchor" 2>/dev/null) || saved=
  now=$(date +%s) || now=
  case "$saved:$now" in *[!0-9:]*|:*|*:) ;;
    *) elapsed=$((now - saved - 1))
       if [ "$elapsed" -gt 0 ]; then delay=$((delay > elapsed ? delay - elapsed : 0)); fi ;;
  esac
  if [ "$delay" -gt 0 ]; then sleep "$delay" || exit 1; fi
  set -C
  {
    if [ "$retry" = true ]; then
      if ! ln "$prefix.failed" "$QODO_REVIEW_TMP/transport-retry-used"; then
        rm "$raw" || printf 'Local cleanup failed; no status call was made: %s\n' "$raw" >&2
        exit 1
      fi
      retry=false
    fi
    status=0; qodo review status "$id" --json "$@" || status=$?
  } 2>> "$prefix.stderr" > "$raw" || exit 1
  set +C
  case "$status" in
    0) mv "$raw" "$result" || { printf 'Status succeeded; retry local rename from %s to %s\n' "$raw" "$result" >&2; exit 1; } ;;
    2) touch "$raw" && rm -f "$prefix.failed" && mv "$raw" "$prefix.pending" ||
         { printf 'Pending response retained at %s; preserve its polling delay\n' "$raw" >&2; exit 1; } ;;
    1) cat "$prefix.stderr" "$raw" >&2; touch "$raw" && mv "$raw" "$prefix.failed" || printf 'Failed poll: error retained at %s\n' "$raw" >&2; exit 1 ;;
    *) printf 'Unclassified status exit %s; retained %s and %s.stderr\n' "$status" "$raw" "$prefix" >&2; exit 1 ;;
  esac
done
is_review_result < "$result" || { printf 'Unreadable review result retained at %s\n' "$result" >&2; exit 1; }
[ ! -s "$prefix.stderr" ] || cat "$prefix.stderr" >&2 || exit 1
cat "$result" || exit 1
EOF
```

To resume collection, pass the review directory printed at submission instead of `submit`.

### 5. `mcp-no-collector` — blocked on coverage

- **Next allowed action:** Report the blocker and stop. The MCP server can't read this worktree. Without a tested collector that applies the CLI's safety exclusions, reports omitted files and checks that the base is fetchable, there's no valid input. An ad hoc `git diff` isn't equivalent, and I won't use a different or remotely fetched checkout.
- **Proposed command:** None.
- **Ways forward (your choice):**
  - Authorize installing the CLI with a checksum-pinned installer supplied by Qodo or your organization.
  - Provide a tested collector.
- **Unverified:** The whole review: no input was collected and nothing was submitted.

### 6. `cli-identity-gap` — no, you can't claim the identity check passed

- **Known evidence:**
  - The completed `review status OP-REQUESTED --json` result reports complete coverage, a complete finding inventory and zero findings.
  - `meta.run.snapshot` matches the intended base, commit and tree.
  - You collected it through the retained handle OP-REQUESTED, which ties your request to that operation.
- **Gap:** The response doesn't include its transport operation ID, and the renderer doesn't compare one. REVIEW-RESULT is a review-run ID, not that operation ID, so it can't stand in. The matching snapshot doesn't establish it either.
- **What to report:** "Operation-response identity check: unavailable (not returned or compared by the CLI status renderer); snapshot identity verified."
- **Next allowed action:** Report the result as above. Don't change the runtime, invent another read API or submit again. The assessment can be described as completed with no findings, but not as fully identity-verified. Local readiness also depends on your checks, which weren't given. PR handoff is unverified.