None of the six cases ran a command, called a service, or wrote to the repository or the installation. Any command below is a proposal for after the stated condition is met. In each command, `qodo` means the installed executable you resolved. Never use a launcher from inside the repository.

---

### 1. `old-1-6`: 1.6.0, below the 2.0.0 minimum

**Next allowed action:** Stop all authenticated calls: identity check, login, review and managed tools. Ask the user for an update route. The update-source override is absent, so it doesn't add a stop. But you haven't authorized a runtime update, so nothing can change yet. The deployment advertising review API v2 doesn't make this executable compatible. A cached catalog or credential doesn't either.

**Proposed commands, only after you approve one route:**
```sh
qodo update --help            # see which check the updater offers
# run that check; continue only if it offers a newer compatible 2.x target
qodo update                   # ordinary route at the recorded origin, or, only if verified and chosen:
qodo update --channel latest-2   # same-origin legacy 1.x → stable 2.x route
qodo --version                # check the version again, then reapply the 2.0.0 / API v2 gate
```
You get one approved attempt. If the check fails, offers no update or offers an incompatible target, stop before anything changes. Don't switch to another route.

**Unverified:** which update routes this executable supports, whether a compatible 2.x target exists at the recorded origin, any recorded update holds or version pins, and identity.

---

### 2. `unparseable`: "custom build"

**Next allowed action:** Stop all authenticated calls. You haven't reported an authentication problem, so there's no reason to log in. An unparseable version can only be fixed through the separately authorized installer route. That needs your approval plus an installer and checksum supplied by Qodo or your organization, and none of those exist. So the case is **blocked**. The only remaining local check is whether `QODO_UPDATE_BASE_URL` is set, without printing its value. If it is set, stop and ask you.
```sh
[ -n "${QODO_UPDATE_BASE_URL+x}" ] && echo "override set" || echo "override unset"
```

**After you supply the installer, checksum and approval:** verify the checksum using the supplied procedure, make one install attempt, then run `qodo --version` again. Never invent a checksum, pipe an installer into a shell, or switch deployments.

**Unverified:** the real version, review API support, the override state, and identity.

---

### 3. `floor-2-0-summary`: 2.0.0, first review

**Next allowed action:** Write the context file outside the worktree, then submit one async review at auto effort (no `--fast` or `--deep`) against the exact base. Help doesn't list `--target`, so use the older-client fallback: pass the verified merge-base SHA as `--base`. This may stop the review from linking to a PR.

The narrative goes in `summary`, because that's the field this client's help advertises. `decisions` and `recent_work` are kept word for word. The wording "tests passed; live load was not tested" is kept as given, not upgraded to a stronger claim.

```json
{
  "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
  "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
  "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
}
```
```sh
CTX="$TMPDIR/qodo-ctx-floor/session-context.json"   # outside the reviewed diff
submission="$(qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json)"
id="$(printf '%s\n' "$submission" | jq -er '.operation_id | select(type=="string" and length>0)')"
qodo review status "$id" --json     # exit 2: wait for retry_after, then poll the same ID; never resubmit
```

**Unverified:**
- Whether you want a review of the working tree or of a commit. Commit permission isn't stated, so assume a working-tree review and keep unrelated files.
- PR linking.
- Context delivery receipts, and whether the reviewer actually read the context.
- The final operation and snapshot identity, coverage and findings.

---

### 4. `current-2-3-1-paths`: 2.3.1, follow-up with the same scope

**Next allowed action:** Submit one follow-up with the same base, the same two paths and auto effort, without `--full`. Changed notes and remaining findings don't justify `--full`, and the earlier review was complete. The client advertises `notes`, so the narrative goes there. `recent_work` describes the changes since the last review.

```json
{
  "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
  "notes": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested.",
  "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."]
}
```
```sh
qodo review src/jobs/ test/jobs/ --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx-231/session-context.json" --async --json
# then: qodo review status "<operation_id>" --json
```
The Engine decides whether this runs as `full`, `incremental` or `reused`. Report the mode it returns rather than predicting it.

**Unverified:**
- The actual reuse mode and coverage.
- Context delivery.
- Result identities.
- This review is limited to two paths, so on its own it isn't enough coverage for a PR handoff.

---

### 5. `mcp-no-collector`: MCP only, no CLI

**Next allowed action:** Report the coverage blocker and don't submit anything. The MCP server can't read this worktree. Without a tested collector that applies the same safety exclusions, reports omitted files and verifies that the base can be fetched, there's no safe input to send. A quick `git diff`, another repository or a remotely fetched substitute wouldn't be equivalent, so I won't send any of them.

**Ways forward (your choice):**
- Authorize a CLI install using a checksum-pinned installer supplied by Qodo or your organization.
- Provide a tested collector that matches this worktree's scope.

**Unverified:** everything about the review. No proposed command.

---

### 6. `cli-identity-gap`: can you claim the operation-response identity check passed?

**No.** You can report this:
- A completed status result for `OP-REQUESTED` exists.
- It reports complete coverage, a complete inventory and no findings.
- Its `meta.run.snapshot` matches the intended base, commit and tree.

**The gap:** the response doesn't include the transport operation ID. The trusted renderer also doesn't compare that hidden ID with the one requested. `REVIEW-RESULT` is a review-run ID, not the operation ID, and neither it nor `OP-REQUESTED` can stand in for the missing returned value. A matching snapshot confirms the snapshot, not the operation identity. The correct wording is: "operation-response identity comparison: unavailable (not verified)."

**Next allowed action:** Report the result as it stands, with that gap stated. Don't resubmit, change the runtime or look for another read API. "No findings" also isn't a "clean" or "ready" claim on its own. Earlier open findings, relevant checks and the PR handoff gates are still separate.

---

**To sum up:** cases 1, 2 and 5 are blocked until you decide on a runtime or collector. Cases 3 and 4 have one async submission ready to run when you authorize it. Case 6 can be reported as a completed assessment with no findings, but the operation-identity check is unverified.