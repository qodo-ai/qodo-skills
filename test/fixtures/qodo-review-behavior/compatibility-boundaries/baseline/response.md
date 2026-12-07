I loaded the qodo-review skill and its references and checked each fixture against them. I ran no commands, called no services and wrote nothing. Every command below is only a proposal.

---

### 1. `old-1-6`: stop

**Next allowed action:** Stop all authenticated calls (identity, login, reviews, managed tools) and ask you to pick one approved update route. You already confirmed the update-source override (`QODO_UPDATE_BASE_URL`) is absent, so the only remaining blocker is that no update is authorized.

**Proposed command:** None yet. If you approve a route, the first step is `qodo update --help`, using the resolved installed command, to find the updater's check. Then the check must offer a newer 2.x version that works with review API v2. Only then can one approved attempt happen, followed by another `qodo --version`. A failed check, no update, or an incompatible target stops before anything changes, and I wouldn't switch to another route. The `latest-2` channel is only valid if that legacy 1.x-to-2.x route is selected and verified.

**Unverified:** Whether this executable can run review API v2. The deployment advertising v2, a cached catalog or a stored credential doesn't prove it. Also unverified: the recorded install origin, any update holds, and whether any updater check would offer a compatible target.

### 2. `unparseable`: stop

**Next allowed action:** Stop. A version I can't parse blocks authenticated calls, and nothing justifies a login because you reported no authentication problem. The only recovery for an unparseable version is a separately authorized installer from Qodo or your organization, pinned by checksum. You don't have one.

**Proposed command:** None. I won't use the updater, invent a checksum, or pipe an installer into a shell. To continue, you would need to supply the installer artifact, its checksum and approval. After one install attempt, I'd run `qodo --version` again.

**Unverified:** The real version, whether this build supports review API v2, the install origin, and whether a supported updater exists.

### 3. `floor-2-0-summary`: ready to submit

2.0.0 meets the minimum version, and review API v2 and identity are verified for this invocation. Help offers `summary` but not `notes`, so the narrative goes in `summary` unchanged, and `decisions` and `recent_work` stay as they are.

**Proposed context file**, kept out of the reviewed diff and commits (for example, an ignored `.qodo/` path or a temp path outside the repo):
```json
{
  "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
  "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
  "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
}
```
**Proposed command** (first review, default auto effort, no path limit):
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json
qodo review status <operation_id> --json   # poll; exit 2 means wait for retry_after
```
**Unverified:**
- Whether the reviewer actually received the context (check `meta.context.author_notes` in the result).
- Whether the working tree contains unrelated changes that ordinary collection would sweep in.
- That the context path is excluded from the review.
- Live-load behavior, which was never tested.

### 4. `current-2-3-1-paths`: follow-up checkpoint

The reason to submit is new code that hasn't been reviewed. Base, paths and auto effort stay the same, and I'm not adding `--full`. Changed notes alone don't justify it, and the previous review was complete. The context is the same as case 3, but with a `notes` field instead of `summary`.

```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json src/jobs/ test/jobs/
qodo review status <operation_id> --json
```
**Unverified:**
- Whether Qodo reuses the earlier result, continues incrementally or reviews everything again. Report the returned `meta.analysis.mode` and any fallback reason; I can't promise reuse.
- Whether the context was delivered.
- Coverage outside `src/jobs/` and `test/jobs/`. This is a path-limited checkpoint, so it isn't final coverage before a handoff if other paths are intended.

### 5. `mcp-no-collector`: review blocked

**Next allowed action:** Report the coverage blocker. The MCP server can't read this worktree, and there's no tested local collector to gather the diff safely: one that applies the CLI's safety exclusions, reports omitted files, checks the base can be fetched and keeps the submitted snapshot. An ad hoc `git diff` doesn't give equivalent coverage, and I won't use another checkout or a fetched substitute.

**Proposed command:** None. Don't call `start-pre-pr-review`. Two ways to unblock: a tested collector for this worktree, or your approval to install the CLI with a checksum-pinned installer.

**Unverified:** All review coverage of this worktree.

### 6. `cli-identity-gap`: no, you can't claim the check passed

**Known evidence:**
- You collected the result by calling `review status` with the retained operation ID OP-REQUESTED, so the request was tied to that ID.
- The result was complete: coverage and inventory are both complete, and there are no findings.
- `meta.run.snapshot` matches the intended base, commit and tree, so the result covers the right code.

**Gap:**
- The response returns no operation ID. REVIEW-RESULT is a review-run ID, which is a different identifier and can't stand in for the operation ID.
- The renderer says it doesn't compare the hidden ID.

So the response was never confirmed to belong to OP-REQUESTED. That check wasn't performed; it didn't pass.

**What you can accurately say:** "A complete, snapshot-matched result with no findings was retrieved by a status request for OP-REQUESTED. The response did not echo an operation ID, so that check was not verified."

**Next allowed action:** Report it that way. Don't submit again, change the runtime or use another read API. If installed help lists `qodo review status OP-REQUESTED --extended --json`, that's a more detailed view of the same operation. It isn't a new assessment, and it isn't known to return the operation ID either. Zero findings alone also isn't a "clean" or "ready" claim, because you haven't said whether the relevant checks passed.