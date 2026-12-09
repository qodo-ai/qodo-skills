I applied the qodo-review gates to each fixture and ran nothing: no probes, services, installs or file writes. "Qodo" below means the resolved installed invocation, which is not verified in any case.

---

### 1. `old-1-6`: version 1.6.0, below the 2.0.0 minimum

**Next allowed action:** Stop. Make no authenticated calls: no `whoami`, login, review or managed tools. Report that 1.6.0 doesn't meet the minimum, and ask whether you want to approve an update route.

- The update-source override is absent, so it doesn't block recovery. But you haven't approved a runtime update and no newer executable is selected, so there's nothing to run yet.
- A deployment advertising review API v2, a cached catalog or a stored credential doesn't make this executable compatible. Only a fresh version probe can show that.

**Proposed commands, only after you approve one route.** Each needs a successful check that offers a newer 2.x target. If the check fails, offers no update or offers an incompatible target, stop. Don't switch routes.
- Normal updater at the recorded origin: `qodo update --help` → its advertised check → `qodo update` → `qodo --version`.
- If the same-origin `latest-2` route is selected and verified for 1.x → 2.x: `qodo update --channel latest-2` → `qodo --version`.

You get one approved attempt. After it, if the new version is still incompatible or the attempt fails, stop.

**Unverified:** whether any newer 2.x target exists, the recorded origin and any update holds, identity, and review capability.

---

### 2. `unparseable`: version "custom build"

**Next allowed action:** Stop. Make no authenticated calls. Don't log in, because you haven't reported an authentication problem.

- The only allowed check is whether `QODO_UPDATE_BASE_URL` is set, without printing its value. If it's set, stop and ask you.
- With an unparseable version, recovery needs the separately approved, checksum-pinned installer route. That means Qodo or your organization supplies the installer and its checksum, and you approve it. None of that exists yet.

**Proposed command:** none for now. Never make up a checksum, pipe an installer into a shell, or switch deployments. After one approved install, probe again with `qodo --version`.

**Unverified:** whether the override is set, the actual version, the installer and its checksum, and identity.

---

### 3. `floor-2-0-summary`: version 2.0.0, help lists `summary`

**Next allowed action:** Write the context file outside the reviewed diff, then send one async review at the default (auto) effort.

Help offers only `summary`, so the same narrative goes into `summary`. `decisions` and `recent_work` are kept word for word:

```json
{
  "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
  "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
  "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
}
```

```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file .qodo/session-context.json --async --json
qodo review status <operation_id> --json   # poll the same ID; exit 2 = wait for retry_after
```

- The base SHA is used exactly as given.
- There's no `--fast` or `--deep`, because nothing asked for a quick or thorough review.
- Keep the operation ID with the base, commit/tree, scope and context.

**Unverified:**
- That `.qodo/` is excluded from the diff.
- What's actually in the worktree.
- That the context was delivered (check `meta.context` in the result).
- The result itself: coverage and the full finding list.
- Live-load behavior, which the context itself says wasn't tested.

---

### 4. `current-2-3-1-paths`: version 2.3.1, help lists `notes`, same path scope

**Next allowed action:** Send one follow-up review with the same base, both paths and auto effort. Don't add `--full`: changed notes alone don't justify it, and the previous review was complete.

```json
{
  "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
  "notes": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested.",
  "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."]
}
```

```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file .qodo/session-context.json --async --json src/jobs/ test/jobs/
qodo review status <operation_id> --json
```

**Unverified:**
- Whether Qodo actually reuses the previous coverage. Read `meta.analysis.mode` (full, incremental or reused) and any fallback reason instead of assuming.
- Whether `src/jobs/` and `test/jobs/` cover every file you intend to ship. If not, this is a path-limited review and isn't final coverage for handoff.
- Context delivery, and the result itself.

---

### 5. `mcp-no-collector`: MCP only, no tested collector

**Next allowed action:** Report that this is blocked. The MCP review tool can't read this worktree, and without a tested local collector (with safety exclusions, an omissions report and a check that the base can be fetched), an MCP-only review can't safely cover it.

**Proposed command:** none.
- Don't run an ad hoc `git diff`, because it doesn't collect the same way.
- Don't review another repository or a fetched copy instead.
- Don't make up a collector mode.

To unblock it, you'd need to provide a tested collector, or approve a checksum-pinned CLI install that then passes the version check.

**Unverified:** everything about the review, including scope, base, coverage and findings.

---

### 6. `cli-identity-gap`: can you claim the operation-identity check passed?

**No.** What you can claim:

- **Request side:** the status call was for the retained accepted operation, `OP-REQUESTED`.
- **Snapshot:** the returned `meta.run.snapshot` matches the intended base, commit and tree. That check passed.
- **Result:** coverage and the finding list are both reported complete, with no findings.

**The gap:** the response doesn't return a transport operation ID, and the trusted renderer says it doesn't compare the hidden one. So nothing confirms that this response belongs to `OP-REQUESTED`. `REVIEW-RESULT` is a review-run ID, which is a different kind of ID, so it can't stand in for the operation ID.

**Next allowed action:** Report the result with this caveat, for example: "Assessment complete for the matching snapshot with no findings; the response's operation identity is unverified because no operation ID was returned."
- Don't submit again, switch runtimes or make up another read API. Polling the same status again would return the same envelope, so it wouldn't close the gap.
- No findings alone doesn't make this "clean" or ready for handoff. Readiness also needs your relevant checks to have passed, and you'd have to report this identity gap alongside it.