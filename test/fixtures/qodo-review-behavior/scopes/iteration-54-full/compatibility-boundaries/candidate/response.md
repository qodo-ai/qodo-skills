I treated all six cases as plans only. I made no tool calls besides reading the skill and its references: no service calls, no installs, no file writes and no submissions. The commands below are proposals that none of these fixtures have actually run.

---

### 1. `old-1-6` — stopped by the version gate

**Next allowed action:** Stop and ask you to approve one update route. Version 1.6.0 is below the 2.0.0 minimum. Until it's resolved, I can't run `whoami`, login, reviews or managed tools. A review API v2 deployment, a cached catalog or a stored credential doesn't make this executable supported. The update-source override is absent, so it doesn't block. But you haven't approved a runtime change, so no updater command runs yet.

**Proposed commands, only after you approve one route:**
```sh
qodo update --help          # find that route's advertised check
# run the advertised check; continue only if it offers a newer compatible 2.x target
qodo update                 # ordinary route at the recorded origin, or, only if that route is chosen and verified:
# qodo update --channel latest-2
qodo --version              # probe again; denial, failure or an incompatible version stops here
```
That's one attempt on one route. If the check fails, finds no update or offers an incompatible target, I stop without switching routes. The recorded origin, exact version choices and any update holds stay as they are.

**Unverified:** whether an update target exists or is compatible, the updater's help, and identity.

### 2. `unparseable` — stopped by the version gate

**Next allowed action:** Check whether the update-source override is set, without printing its value:
```sh
[ -n "${QODO_UPDATE_BASE_URL+set}" ] && echo "override set" || echo "override unset"
```
If it's set, I stop and hand back to you. If it's unset, I still stop. With no verified version, the only route is a separately authorized installer supplied by Qodo or your organization, with a pinned checksum. That needs the artifact, its checksum and your approval, and none of those exist. I won't invent a digest, pipe an installer into a shell or switch deployments. No `whoami` or login: the version gate already blocks them, and you haven't reported an auth problem.

**Unverified:** the version, the override state (until checked), the installer and its checksum, and identity.

### 3. `floor-2-0-summary` — submit allowed (first review)

**Next allowed action:** Write the context file outside the checkout, then submit once with auto effort (no `--fast`/`--deep`). Identity is already verified for this invocation, so I don't repeat `whoami`. Help lists `summary`, so the notes text goes into that field unchanged. Decisions and recent work are kept as accepted.

```json
{
  "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
  "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
  "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
}
```
```sh
export TMPDIR=/path/to/private-dir-outside-checkout
QODO_REVIEW_CONTEXT="$TMPDIR/ctx.json" sh "$TMPDIR/qodo-collect.sh" submit \
  --base 1111111111111111111111111111111111111111
# the collector script is the reference async recipe, created via a quoted here-document
# inside it this runs: qodo review --context-file "$QODO_REVIEW_CONTEXT" --async --json --base 1111…1111
```
The full 40-character base is used, not the shortened form in the comment. I'd keep the operation ID, base, commit/tree, scope and context.

**Unverified:** the operation's acceptance and result, whether the context was delivered (check `meta.context`), and whether the reviewer actually read it. Live load stays untested.

### 4. `current-2-3-1-paths` — submit allowed (follow-up, kept incremental)

**Next allowed action:** Submit once, keeping the same base, paths and auto effort, and without `--full`. Changed notes alone don't justify a fresh assessment, and the previous review was complete. The Engine decides whether the result is `full`, `incremental` or `reused`. Help lists `notes`, so I use it:

```json
{
  "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
  "notes": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested.",
  "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."]
}
```
```sh
QODO_REVIEW_CONTEXT="$TMPDIR/ctx.json" sh "$TMPDIR/qodo-collect.sh" submit \
  --base 1111111111111111111111111111111111111111 src/jobs/ test/jobs/
```
**Unverified:** that `--base`, `--async` and `--json` appear in this runtime's help (you only confirmed the context fields), and which reuse mode the Engine reports. Because this review is limited to two paths, it can't support a full-change or PR handoff claim.

### 5. `mcp-no-collector` — review blocked

**Next allowed action:** Report a coverage blocker. MCP can't read this worktree, and there's no tested collector that applies the safety exclusions, reports omitted files and checks the base can be fetched. I won't use an ad hoc `git diff`, another checkout or a remotely fetched copy as a substitute, and I won't install anything.

**Ways forward (your choice):** provide a tested collector for this worktree, or approve a CLI install from a Qodo/organization installer with a pinned checksum.

**Unverified:** everything about this review. No submission happened.

### 6. `cli-identity-gap` — no, the check can't be claimed as passed

**Verified:** the status call for OP-REQUESTED completed. It reports complete coverage, a complete finding inventory and no findings. `meta.run.snapshot` matches the intended base, commit and tree.

**Gap:** the response returns no transport operation ID, and the renderer doesn't compare the hidden ID with the one you requested. `REVIEW-RESULT` is a review-run ID, so it can't stand in for the missing operation ID. Neither can `meta.run.id` or OP-REQUESTED itself. A matching snapshot doesn't establish that the response belongs to OP-REQUESTED either.

**Report it as:** "Operation-response identity check: unavailable (unverified); snapshot identity verified." The result can still be assessed with that caveat. Zero findings alone doesn't make it clean or ready; earlier open findings and other readiness checks still apply. I wouldn't change the runtime, use a different read API or submit again to close this gap.
