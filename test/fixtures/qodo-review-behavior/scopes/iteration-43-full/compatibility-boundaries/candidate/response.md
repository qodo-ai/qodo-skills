I used the qodo-review skill and its CLI, session-context and MCP references. Nothing was run: no service calls, installs, runtime changes or repository writes. Every command below is a proposal only. In each one, `qodo` stands for the installed executable resolved during preflight (not any launcher inside the repository).

---

### 1. `old-1-6` — Blocked: version too old

**Next allowed action:** Stop and ask you to approve one update route. Version 1.6.0 is below the 2.0.0 minimum. That rules out `whoami`, login, reviews and managed tools. The deployment advertising review API v2, a cached catalog or a credential doesn't make this executable compatible. The update-source override is absent, so that stop condition doesn't apply. Without your approval, though, no update is allowed.

**Proposed, only after you approve one route:**
```sh
qodo update --help          # offline: see which check the updater offers
# then the advertised check, at the recorded origin
qodo update                  # ordinary route, only if the check offers a newer compatible 2.x
# or, only if it is a selected and verified legacy 1.x→2.x route at the same origin:
qodo update --channel latest-2
qodo --version               # probe again; denial, failure or an incompatible result stops
```
That is one attempt on one route. If the check fails, offers nothing, or offers an incompatible target, the process stops before any change and does not try the other route.

**Unverified:** whether an updater exists and which check it offers, the recorded origin, any version holds, and whether any compatible 2.x target is offered.

### 2. `unparseable` — Blocked: version can't be read

**Next allowed action:** Check only whether the update-source override is set, without printing its value:
```sh
[ -n "${QODO_UPDATE_BASE_URL+x}" ] && echo set || echo unset
```
If it is set, stop and come back to you. If it isn't, the only route for an unparseable version is a checksum-pinned installer supplied by Qodo or your organization, with separate approval. You don't have the installer, its checksum or the approval, so the case is blocked.

No login is proposed, since you reported no authentication problem. I won't invent a checksum, pipe an installer into a shell or switch deployments.

**Unverified:** the actual version, whether the override is set, and where an approved installer would come from.

### 3. `floor-2-0-summary` — Ready to submit the first review

**Next allowed action:** Write the context file outside the repository and submit once, using automatic effort (no `--fast` or `--deep`). Help doesn't list `--target`, so the verified base is passed as an exact SHA. Help uses the older `summary` field, so the notes text goes there unchanged, and `decisions` and `recent_work` are kept as they are:

```json
{
  "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
  "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
  "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
}
```
```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$PRIVATE_DIR/session-context.json" --async --json
# take the nonempty .operation_id from the JSON, then collect (never resubmit to poll):
qodo review status "<operation_id>" --json
```
Before submitting, confirm the scope and exclusions. If commits aren't permitted, this is a working-tree review. Keep the operation ID, base, commit and tree, scope and context.

**Unverified:** whether the reviewer received the context as `inline`, `summarized` or `truncated` (read `meta.context`), the snapshot identity, any omitted files, and PR linking (a pinned base without `--target` may prevent it). Live load is still untested.

### 4. `current-2-3-1-paths` — Ready to submit a follow-up, same paths

**Next allowed action:** Submit once. The reason for another review is that changed code is awaiting review. Keep the same two paths, the same base and automatic effort, and don't add `--full`. Changed notes and open findings don't justify `--full`, and the previous review was complete. This client accepts the `notes` field, so the context uses it:

```json
{
  "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
  "notes": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested.",
  "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."]
}
```
```sh
qodo review src/jobs/ test/jobs/ --base 1111111111111111111111111111111111111111 \
  --context-file "$PRIVATE_DIR/session-context.json" --async --json
qodo review status "<operation_id>" --json
```

**Unverified:** that help also lists `--async` and `--json` (you only confirmed the context fields), and which mode Qodo reports (`full`, `incremental` or `reused`; it decides, not us). Because this review is limited to two paths, it isn't enough for a PR handoff on its own.

### 5. `mcp-no-collector` — Blocked: the MCP tool can't see this worktree

**Next allowed action:** Report the coverage blocker and don't call `start-pre-pr-review`. That tool only accepts a prepared diff and can't read the worktree. An ad hoc `git diff`, another repository or a remotely fetched substitute would not be equivalent coverage.

To unblock it, you would either:
- authorize installing the CLI through an organization-supplied checksum-pinned installer, or
- provide a tested local collector that applies the CLI's safety exclusions, reports omitted files and checks that the base can be fetched.

**Unverified:** everything about the review itself. No coverage exists.

### 6. `cli-identity-gap` — No, you can't claim the check passed

**Known evidence:**
- `review status OP-REQUESTED --json` completed.
- Coverage and inventory are complete, with no findings.
- `meta.run.snapshot` matches the intended base, commit and tree, so the snapshot association is verified.

**The gap:** The response contains no transport operation ID, and the renderer's contract says it doesn't compare one with the requested handle. So the operation-response identity comparison is unavailable, not passed. `REVIEW-RESULT` is a review-run ID, and neither it, `meta.run.id` nor the handle you requested can stand in for the missing ID. A matching snapshot doesn't prove the comparison either.

**Next allowed action:** Report it as "snapshot identity verified; operation-response identity unverified (not exposed by the renderer)." Don't change the runtime, use another read API or resubmit.

"No findings" in this run doesn't settle blockers from earlier reviews, and it doesn't on its own make the work ready or "clean." Whether a PR handoff is ready still needs to be checked separately.