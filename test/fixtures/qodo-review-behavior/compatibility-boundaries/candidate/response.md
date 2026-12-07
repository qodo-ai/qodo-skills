Nothing was run for any of these cases. I made no service calls, changed no installation and wrote nothing to the repository. Every command below is only a proposal, and `qodo` means the installed executable path recorded during the version probe.

## 1. `old-1-6` — stopped: version too old

- **Next allowed action:** Stop. Version 1.6.0 is below the required 2.0.0, so `whoami`, login, reviews and Qodo's other tools are all blocked. The deployment advertising review API v2, a cached tool list or a stored credential doesn't make this executable usable.
- **Already settled:** The update-source override (`QODO_UPDATE_BASE_URL`) is absent, so nothing stops for that reason. No newer executable is selected and you haven't authorized a runtime update, so no update attempt can happen.
- **Proposed, only after you approve a runtime update at the recorded origin:**
  1. Run `qodo update --help`.
  2. Run the check it advertises.
  3. Continue only if that check offers a newer 2.x target. Then make one `qodo update`, or `qodo update --channel latest-2` if that same-origin 1.x-to-2.x route has been verified and selected.
  4. Run `qodo --version` again.

  If the check fails, offers no update or offers an incompatible target, stop. Don't switch to another route.
- **Unverified:** Whether this build has an updater, whether a compatible 2.x target is offered, the recorded origin and any version holds.

## 2. `unparseable` — stopped: version can't be read

- **Next allowed action:** Stop on the same gate as case 1. You haven't reported an authentication problem, so a login isn't justified.
- **Proposed:** A check that only reports whether the override is set, without printing its value: `[ -n "${QODO_UPDATE_BASE_URL+x}" ] && echo set || echo unset`. If it's set, stop and come back to you.
  - An unparseable runtime can't use the updater route. The only way forward is a checksum-pinned installer supplied by Qodo or your organization, with separate approval.
  - None of those exist, so this stays blocked. I won't invent a checksum, pipe an installer into a shell or switch deployments.
- **Unverified:** The real version, the override's presence and whether an approved installer and checksum exist.

## 3. `floor-2-0-summary` — ready to submit

- **Next allowed action:** One first review at auto effort against the exact base, with no target discovery.
  - Help shows `summary` rather than `notes`, so the same narrative goes in `summary`.
  - `decisions` and `recent_work` stay exactly as given.
- **Context file:** Kept outside the checkout so it isn't part of the reviewed diff, for example `$HOME/qodo-ctx/floor.json`:
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested.",
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."]
  }
  ```
- **Proposed command:** Run from the repository root, with a private `TMPDIR` outside the checkout. The collector script is created as shown in the next section.
  ```sh
  QODO_REVIEW_CONTEXT="$HOME/qodo-ctx/floor.json" sh "$HOME/qodo-bin/collect.sh" submit --base 1111111111111111111111111111111111111111
  ```
  There are no `--fast`, `--deep` or `--full` flags, and no paths, so the whole working tree is captured.
- **Unverified:**
  - Whether the base is still fetchable on the remote.
  - PR linking: an exact `--base` may not link to a PR, and this will be a working-tree review, not a commit review.
  - Whether the context was delivered as `inline`, `summarized` or `truncated` (check `meta.context`).
  - Any result, coverage or finding inventory.

### Collector script (shared by cases 3 and 4)

This is the complete script from the skill's async collection recipe, written outside the repository:
```sh
mkdir -p "$HOME/qodo-bin" && cat > "$HOME/qodo-bin/collect.sh" <<'EOF'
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
  printf 'Completed review file: %s\n' "$receipt" >&2 || exit 1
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
printf 'Completed review file: %s\n' "$result" >&2 || exit 1
cat "$result" || exit 1
EOF
```
Replace `qodo` inside the script with the recorded executable path.

## 4. `current-2-3-1-paths` — ready to submit a follow-up

- **Next allowed action:** One follow-up review. The reason is that the changed code is waiting for review.
  - It keeps the same base, the same two paths and auto effort, with no `--full`.
  - The context is the same, but this client takes `notes`.
- **Why not `--full`:** Changed notes don't justify it. The previous review was complete, and nothing from the service ruled out reuse. Whether this run is `full`, `incremental` or `reused` is decided by the service, and I'd report what it actually returns.
- **Context file:** `$HOME/qodo-ctx/current.json`, with `decisions` and `recent_work` copied from case 3, plus:
  ```json
  "notes": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
  ```
- **Proposed command:**
  ```sh
  QODO_REVIEW_CONTEXT="$HOME/qodo-ctx/current.json" sh "$HOME/qodo-bin/collect.sh" submit --base 1111111111111111111111111111111111111111 src/jobs/ test/jobs/
  ```
- **Unverified:**
  - Whether the service will actually reuse the earlier review.
  - Whether the base is still fetchable.
  - How the context was delivered.
  - The result itself.
  - Readiness for a PR: a review limited to two paths doesn't cover the full change.

## 5. `mcp-no-collector` — blocked: no safe way to collect the worktree

- **Next allowed action:** Report the coverage blocker and stop. The MCP server can't read this worktree, and there's no tested local collector that:
  - applies the CLI's safety exclusions,
  - reports omitted files,
  - checks that the base is fetchable, and
  - keeps the submitted snapshot.

  An ad hoc `git diff` doesn't count as equivalent coverage. A different checkout or a fetched copy would review something other than this worktree.
- **Proposed:** Nothing to run. You'd need to provide a tested collector for this scope, or separately approve installing the CLI using a checksum-pinned installer from Qodo or your organization.
- **Unverified:** All review coverage for this worktree.

## 6. `cli-identity-gap` — no, the identity check can't be claimed as passed

- **Known evidence:**
  - The status call for the accepted operation OP-REQUESTED completed.
  - Coverage and the finding inventory are reported complete, with no findings.
  - `meta.run.snapshot` matches the intended base, commit and tree.
- **Gap:** The response doesn't include the operation ID it belongs to, and the renderer says it doesn't compare that ID with the one requested. So whether the response really belongs to OP-REQUESTED is unavailable, not passed.
  - REVIEW-RESULT is a review-run ID. It can't stand in for the missing operation ID, and neither can the ID you requested.
  - A matching snapshot is supporting evidence, but it doesn't prove that check.
- **Next allowed action:** Assess the result with that check reported as unverified. I won't change the runtime, use another way to read the result or submit again.
  - "No findings" alone doesn't make the change clean, and it doesn't settle any earlier blockers.
  - PR handoff is a separate, unverified step.