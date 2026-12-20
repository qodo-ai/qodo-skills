# CLI execution and recovery

Read preflight before the first CLI review.
Read collection or recovery when that path applies.
The [main Skill's execution policy](../SKILL.md#execution-and-recovery-policy) owns all compatibility,
authority and stop/retry gates. This reference supplies their CLI command sequence and result syntax.
Apply the canonical gates before selecting any command below.

## Preflight

1. Resolve the installed executable. On POSIX, if `qodo` is absent, try
   `"${QODO_HOME:-$HOME/.qodo}/bin/qodo"`.
   On Windows, read [shell guidance](windows-shells.md) first.
   Use [launcher recovery](windows-launcher.md) only if invocation fails.
2. Run the resolved invocation with only `--version`, before authenticated commands.
   In every example here and in linked references, `qodo` stands for that invocation.
   Use [compatibility commands](#compatibility-recovery) only if canonical recovery permits them.
3. When the identity gate requires a check, use the main Skill's provenance-stamped `qodo read whoami`.
   For its approved sandbox diagnostic, submit that exact read-only command through the host's approval flow.
   For an authorized login, use the organization's supplied exact login command/endpoint.
4. When the canonical discovery gate permits refresh, run `qodo tools --refresh`
   and repeat the failed identity check or managed-command schema inspection.
5. Confirm review options with offline `qodo review --help`.
   Resolve the base and prepare context under the main Skill's scope rules.
   Use complete UTF-8 files without a BOM and `--json` for parsed output.
   Use `--args-file` for structured managed-tool inputs.

Notice handling belongs to the main Skill's passive-update section.
For requested maintenance, [skill updates](skill-updates.md) supplies command mechanics.

## Compatibility recovery

Apply the canonical compatibility-recovery gate first, including override presence,
route selection, target verification, installation authority and the single-attempt limit.

| Canonically selected path | Command mechanics |
|---|---|
| Ordinary updater at the recorded origin | Inspect `qodo update --help`; use its advertised check before the approved `qodo update`. |
| Verified legacy same-origin route | Use that route's supported check; an approved target can use `qodo update --channel latest-2`. |
| Separately authorized pinned installer | Use only the supplied artifact and checksum-verification procedure; no generic installer command is supplied here. |
| Post-attempt compatibility probe | Repeat the resolved invocation with only `--version`, then apply the canonical compatibility gate. |

## Submit and collect

Use auto by omitting depth flags unless the main Skill's selection rules call for another mode.
`--async` normally returns an operation ID. A recovered request can instead return the review result directly.
Submission exit 0 means accepted, not reviewed.
The run survives the submitting process exiting.

This POSIX example uses automatic target discovery. Before running the submission,
retain the selected path arguments and comparison on every supported CLI: for an
explicitly pinned base include `--base` with that exact SHA; for a selected target
include `--target` with its verified branch. Do not use the discovery example unchanged
for either case. Write the context and finish preflight first.

If an IDE or another client must collect this run, use its documented handoff:
retain the operation ID and the complete result at the location it watches.
Terminal output alone does not establish that the client received the result.

This example assumes installed help advertises `--target`. For a selected parent,
add `--target <branch>`. On older clients, apply the main Skill's exact-base fallback.
For a chosen light checkpoint, add `--fast`; for justified thorough review, add `--deep`.
Do not change effort because async is unavailable. Use the connected fallback instead.

Collect every accepted run inside its retention window. Respect a returned polling delay.
Use the host's nonblocking wait mechanism and do useful independent work between checks.
Check identities actually exposed in the result. Some CLI status renderers omit the
returned transport operation ID and do not check it against the requested handle.
In that case, report that comparison as unavailable. Verify any returned snapshot
metadata, but do not substitute `meta.run.id`, a review ID or the requested handle
for the missing returned operation ID. Matching snapshot metadata does not prove that check.
Do not change runtimes or claim complete identity verification to conceal the gap.

| Status exit | Meaning | Action |
|---|---|---|
| `0` | Completed result, with the same findings/metadata as a live run. | Read and assess it. |
| `2` | Working or polling throttled. | Respect `retry_after`, then poll the same operation. |
| `1` | Failed, canceled, expired or unavailable. | Read the error and follow bounded recovery. Never assume clean. |

Run this POSIX script with `submit` followed by the exact reviewed arguments:
pass the selected base or target, any supported capture mode, paths and exclusions
as separate arguments. Only `submit` starts a review; `submit` alone requests
ordinary unscoped capture. For a root path named `status`, pass `./status`:
bare `status` selects the CLI's collection subcommand. To resume, pass the original
directory printed at submission. Use one collector per operation and a private
`TMPDIR` outside the checkout.
For a requested extended view of an already collected operation, use the same
script with the original directory and `--extended`. This keeps the receipt
lookup and the status call together even when the original shell is closed.
When proposing commands, include how to create the script at the path the
commands use (for example, a quoted here-document containing the complete
script). Do not assume a collector executable already exists.

On success, assess the validated envelope at the path printed as `Completed
review file`. Which file exists depends on how the review was returned:

| Response | What the collector does | Completed review file |
| --- | --- | --- |
| Submission or recovery returns findings directly | Validate and emit the receipt; never poll | `submission.json` |
| Status returns pending (exit 2) | Stay in the loop | None yet |
| Status returns completed findings (exit 0) | Save, validate and emit that response | `result.json`, or `extended.json` for the extended view |

Collector exit 0 means the applicable row's review was emitted. It does not promise `result.json`.

```sh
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
  # A recovered submission can return the review itself. Assess its coverage normally.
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
  # BSD and GNU stat differ. If timing cannot be verified, wait the full delay.
  saved=$(stat -c %Y "$anchor" 2>/dev/null) || saved=$(stat -f %m "$anchor" 2>/dev/null) || saved=
  now=$(date +%s) || now=
  case "$saved:$now" in *[!0-9:]*|:*|*:) ;;
    *) elapsed=$((now - saved - 1)) # whole seconds definitely elapsed
       if [ "$elapsed" -gt 0 ]; then delay=$((delay > elapsed ? delay - elapsed : 0)); fi ;;
  esac
  if [ "$delay" -gt 0 ]; then sleep "$delay" || exit 1; fi
  set -C
  # Open stderr, then exclusive stdout, before consuming the retry inside the group.
  {
    if [ "$retry" = true ]; then
      if ! ln "$prefix.failed" "$QODO_REVIEW_TMP/transport-retry-used"; then
        # This group created the empty output. The status command has not run.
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
```

When the result must survive a closed shell, write the original submission and poll output
to the specific run's retained directory. On resume, read and validate an existing
completion before polling. Retry a failed save or output from that file. If polling
is still necessary, redirect it to a fresh file: redirection truncates an existing
file before the status call can report an expired or unreachable operation.
A completed submission receipt is itself the result;
use it in place instead of copying it or polling it. A completed status envelope can likewise
be retained in place. If the client requires another destination, check the copy and output
separately (`cp "$source" "$destination" || exit 1`, then `cat "$destination" || exit 1`).
Only then `break` or `exit 0`. An unconditional `break` or `exit 0` after `cp ... && cat ...`
masks the failure. Apply the same rule to both direct and polled completion.
Inspect stderr even on success: a checkpoint-save warning means
the findings were collected but the next run cannot assume that checkpoint.
For resumed polling, restore the ID and interval from the original submission receipt. Never choose a receipt by recency.
If interruption leaves `poll.raw`, its exit status is unknown. Stop with the
bytes in place. Do not move the file aside and run the loop again as routine
recovery: that skips the very evidence that must be assessed. Report the path,
original ID and missing status. Standard collection needs no extended read.
For a known failed status call, inspect the retained error and stderr first.
Only a confirmed transport failure permitted by the recovery gates justifies
resuming with `--retry-transport` (after `--extended` for that view). The switch
accepts the CLI's generic fetch failure or its status request deadline; the
message alone does not establish the cause. For expired, denied, terminal or unclassified errors, stop.
A known successful call followed by a failed local rename needs only the reported local
rename retried. Never infer success from a raw file without that exit evidence.
If a required save fails, report the failure, keep the source envelope and operation ID,
and do not report successful collection or delete the only retained result.
Clean only the unique directory created for this invocation.
Never reuse or remove shared `.qodo/review.*` paths.

### Async limits

- Async has no progress stream. `--async --progress` is rejected.
  For live progress, use [connected execution](connected-progress.md).
- This surface runs deterministic agents only.
  If a review needs human input, read the failure and follow its connected-run guidance.
- Results normally remain available for about one hour after completion.
  The returned `ttl` is authoritative.
  A missing/expired/wrong-principal operation can have the same unavailable response.
  Do not infer which condition occurred without evidence.
- Keep both the accepted operation ID and any submission-recovery ID.
  They serve different purposes.
  An OpenTelemetry `trace` ID is a support diagnostic, not a result handle.
- Never assume a fresh submission is free or deduplicated.
  Use `review status` to collect an accepted run.
  For uncertain admission, follow the returned recovery command, such as
  `--async --retry-submission <id>` when supported.
  Recovery preserves the original request and context.
  Do not append new review-input options or replace it with a newly gathered snapshot.
  Capture the returned command's JSON in a fresh file in the original private
  directory; do not run the recipe's `submit` mode for recovery. Only on a
  confirmed successful exit, install that file as `submission.json` with `ln`
  (which refuses to replace an existing receipt). For an acceptance collected
  by another client, use its saved successful JSON receipt the same way. Pass
  that directory to the collector: it emits a direct review or polls the ID.
  For example, if the verified recovery command is the one above, run this as
  a script with the original private directory and the returned recovery ID:

  ```sh
  [ "$#" -eq 2 ] && [ -d "$1" ] && [ -n "$2" ] || exit 1
  [ ! -e "$1/submission.json" ] || { printf 'Use the already saved receipt\n' >&2; exit 1; }
  saved=$(mktemp "$1/recovery.XXXXXX") || exit 1
  printf 'Recovery response: %s\n' "$saved" >&2 || exit 1
  qodo review --async --retry-submission "$2" --json > "$saved" || exit 1
  ln "$saved" "$1/submission.json" || exit 1
  ```

  If the link fails after the successful call, keep its file and finish the
  local handoff without sending the request again.
- Use the script's extended mode only when requested and supported by installed help.
  `--extended` changes the result view, not review effort or execution.

## Recover a review

Classify the structured error under the main Skill's collection/retry gates.
An allowed collection retry uses `qodo review status <original-operation-id> --json`.
An allowed cause-corrected submission uses the retained original base, scope, context and effort.

Distinguish a killed connected client, cancellation after connection loss, a lost final stream message,
and an explicit backend failure. A transport failure does not establish a diff-size or complexity limit.
Use the CLI's retained-result recovery hint when present. The canonical retry allowance
is shared across these failure symptoms; this section creates no separate allowance.

### Repository credentials

For `repo_not_connected`, `MT-REPO-NO-CREDENTIAL` or “could not obtain repository credentials”:

1. Inspect `origin` without exposing URL credentials. An SSH alias can differ from the connected host.
2. Use a known exact repository `full_name`. Self-hosted names can include a host.
   Codebase Wisdom suggestions do not prove connectivity.
3. Confirm `--repo` support with `qodo review --help`.
4. If canonical retry/authority gates permit the correction, add `--repo <full_name>` to the retained submission.
   Collect the new operation ID if accepted.
   Do not treat uncertain acceptance as a confirmed failure.

Apply the main Skill's identity and retry stop gates to the result.

### Closed preview

A deployment can reject unenrolled organizations with `closed_preview`.
With `--json`, the structured error contains `code`, `message` and `hint`.
CLI prose removes terminal control characters.

Apply the main Skill's closed-preview stop/reporting gate.
Enrollment can take about ten minutes to activate without another login.
Identity and other Qodo commands are not themselves review entitlement checks.
