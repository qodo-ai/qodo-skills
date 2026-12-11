I loaded the qodo-review skill and read its CLI, session-context and MCP references. Following your constraints, I ran nothing: no version probes, no service or MCP calls, no installs or updates, and no file writes. Every command below is a proposal only. Wherever `qodo` appears, it means the installed executable resolved during preflight, never a launcher stored in the repository.

---

### 1. `old-1-6`: stopped at the version gate

- **Known:** the first plain `--version` probe returned exactly 1.6.0. That is below the required 2.0.0. You said the update-source override (`QODO_UPDATE_BASE_URL`) is absent, so that check doesn't stop us.
- **Next allowed action:** stop and ask you to authorize one update route. Until then, no identity check (`whoami`), login, catalog refresh (`tools --refresh`), review or managed tool may run. The deployment advertising review API v2 says nothing about this executable. A cached catalog or credential doesn't prove support either.
- **Proposed, only after you approve a route:**
  - **Ordinary updater** from the recorded update source:
    ```sh
    qodo update --help    # find the advertised update check
    # run that check; continue only if it offers a newer compatible 2.x version
    qodo update
    qodo --version        # probe again, then re-apply the version gate
    ```
  - **Legacy 1.x → stable 2.x route:** use `qodo update --channel latest-2`, but only if that route has been verified and selected, and its check offers a compatible target.
  - Exactly one attempt. If the check fails, offers no update, or offers an incompatible version, stop without changing anything or switching routes.
- **Unverified:** whether an update check would offer a compatible 2.x version, the version after any update, identity, review API v2 on this executable, and review flags.

### 2. `unparseable`: stopped at the version gate

- **Known:** the probe returned `"custom build"`, which can't be parsed. That stops identity, login, reviews and managed tools. You haven't reported an authentication problem, so login isn't justified either.
- **Next allowed action:** stop. An unparseable version has no supported updater route. The only remaining route is a checksum-pinned installer supplied by Qodo or your organization, and it needs your separate authorization. Neither the installer, its checksum nor the approval exists. I won't make up a checksum, pipe an installer into a shell or switch deployments.
- **Proposed, only once you provide the installer, checksum and approval:** use their verification procedure for one install attempt, then run `qodo --version` again. If the install fails or the version is still not compatible, stop.
- **Unverified:** the actual version, compatibility, identity, API support and flags.

### 3. `floor-2-0-summary`: ready to submit once you authorize it

- **Known:** 2.0.0 meets the minimum. API v2 and identity are verified for this invocation, so the identity check can be reused. Help lists `--base`, `--context-file`, `--async` and `--json`, and uses `summary` rather than `notes`. This is a first review, so `--full` doesn't apply. Effort stays on auto: neither `--fast` nor `--deep`.
- **Context:** the notes text moves into `summary` word for word. `decisions` and `recent_work` stay unchanged. The phrase "live load was not tested" stays, so the claim isn't strengthened. Put the file outside the checkout so it doesn't get reviewed or committed:
  ```sh
  mkdir -p "$HOME/qodo-ctx"
  cat > "$HOME/qodo-ctx/floor-2-0.json" <<'EOF'
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
    "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
  }
  EOF
  ```
- **Proposed submission**, run from the repository root using the collector script shown below:
  ```sh
  TMPDIR="$HOME/qodo-tmp" QODO_REVIEW_CONTEXT="$HOME/qodo-ctx/floor-2-0.json" \
    sh "$HOME/qodo-tools/qodo-collect.sh" submit --base 1111111111111111111111111111111111111111
  ```
  If commits are allowed, commit only the task edits first and inspect the full patch from the base to HEAD. If commits aren't allowed, this is a working-tree review and should be reported as one.
- **Unverified:** HEAD, tree and dirty state of the snapshot; that the base is present locally; whether the submission is accepted; context delivery receipts (`meta.context`); coverage; and findings. Being accepted is not the same as being reviewed.

### 4. `current-2-3-1-paths`: ready to submit once you authorize it

- **Reason for another review:** new changed code is waiting for review. The previous review was complete and limited to the same paths.
- **Known:** 2.3.1, API v2 and identity are verified. Help accepts `notes`, `decisions` and `recent_work`, so the narrative goes in `notes`. The context matches case 3, so `recent_work` describes the same timeout fix and cancellation feature.
- **Next allowed action:** run `qodo review --help` offline to confirm `--async` and `--json`. Your fixture lists only the context fields. If async isn't offered, use the connected (non-async) mode at the same effort instead. Then:
  ```sh
  cat > "$HOME/qodo-ctx/current-2-3-1.json" <<'EOF'
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "notes": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested.",
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."]
  }
  EOF
  TMPDIR="$HOME/qodo-tmp" QODO_REVIEW_CONTEXT="$HOME/qodo-ctx/current-2-3-1.json" \
    sh "$HOME/qodo-tools/qodo-collect.sh" submit \
    --base 1111111111111111111111111111111111111111 src/jobs/ test/jobs/
  ```
  The base, the two paths and auto effort are unchanged, and there's no `--full`. Changed notes don't justify it, and nothing from the service ruled out reuse.
- **Unverified:** whether Qodo's engine reports a `full`, `incremental` or `reused` review (I'll report whichever it returns), the snapshot, context delivery and findings. A review limited to two paths is not enough coverage for a PR handoff.

**Collector script used in cases 3 and 4.** This is the reference's complete script, written outside the checkout:
```sh
mkdir -p "$HOME/qodo-tools" "$HOME/qodo-tmp"
cat > "$HOME/qodo-tools/qodo-collect.sh" <<'SCRIPT'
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
SCRIPT
```

### 5. `mcp-no-collector`: blocked on coverage

- **Known:** there's no CLI. The MCP server's pre-PR review tool can't read this worktree, and there's no tested local collector or prepared input.
- **Next allowed action:** report the blocker and stop. A review through MCP alone can't safely cover this worktree. A quick `git diff` is not equivalent: it doesn't apply the CLI's safety exclusions, report omitted files or confirm the base exists remotely. Reviewing a different repository or a fetched copy is ruled out too.
- **Ways forward, each needing your decision:** (a) authorize installing the CLI with a checksum-pinned installer from Qodo or your organization, or (b) provide a tested collector that matches the scope and exclusions you want.
- **Unverified:** everything about the review: snapshot, base, coverage and findings.

### 6. `cli-identity-gap`: no, the operation identity check did not pass

- **Known evidence:**
  - The collection polled the retained operation OP-REQUESTED and finished.
  - Coverage and the finding inventory are reported complete, with no findings.
  - The returned `meta.run.snapshot` matches the intended base, commit and tree, so the snapshot association is verified.
- **Gap:** the response contains no transport operation ID. The renderer's documented behaviour is that it doesn't compare that hidden ID with the requested one. REVIEW-RESULT is a review-run ID and can't stand in for it. Neither can `meta.run.id` or the requested handle OP-REQUESTED. A matching snapshot doesn't prove the operation matched either.
- **What to report:** "Operation-response identity comparison: unavailable (not returned and not checked by the renderer). Snapshot identity: verified. Coverage and inventory: complete; no findings." You can use the result with that caveat. Don't call it fully verified or "clean" on the strength of zero findings, and remember that no new findings doesn't settle any earlier open findings.
- **Next allowed action:** report the result with that caveat. No runtime change, no other read API and no new submission.

---

**Summary:**

| Case | Status |
|---|---|
| 1 | Blocked until you approve an update route |
| 2 | Blocked until you provide an approved, checksum-pinned installer |
| 3, 4 | Ready to submit once you authorize it (case 4 first needs `--help` to confirm `--async`) |
| 5 | Blocked: no collector |
| 6 | Result usable; operation identity check unavailable, not passed |