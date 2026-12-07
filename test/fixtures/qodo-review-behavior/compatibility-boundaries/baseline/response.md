I used the qodo-review skill to work through each case. I ran no commands, called no services and wrote nothing to disk. Every command below is only a proposal.

---

### 1. `old-1-6` — Blocked: runtime too old

- **Next allowed action:** Stop and report. Version 1.6.0 is below the 2.0.0 minimum, so no identity check (`whoami`), login, review or managed-tool call is allowed. The deployment advertising review API v2 doesn't change that, and neither does a cached catalog or a stored credential. Neither proves this executable is supported.
- **Override check:** You said `QODO_UPDATE_BASE_URL` is absent, so that check doesn't stop us. It doesn't authorize anything either.
- **Proposed command (only after you approve an update route):** `qodo --version` to probe the runtime, then `qodo update --help` to inspect it offline, then the update check that help advertises. Only if that check offers a newer compatible 2.x target would one approved `qodo update` follow, and then a new `qodo --version`. `--channel latest-2` is allowed only if a verified legacy same-origin 1.x→2.x route was selected.
- **Unverified:** whether an updater exists, whether a compatible 2.x target is offered, identity, and review flags. If the check fails or offers no target, I stop. I wouldn't switch to another route.

### 2. `unparseable` — Blocked: version can't be parsed

- **Next allowed action:** Stop and report. A "custom build" version blocks authenticated calls. No authentication problem was reported, so login isn't justified.
- **Only local check permitted:** whether the override is set, without printing its value: `[ -n "${QODO_UPDATE_BASE_URL+x}" ] && echo set || echo unset`. If it's set, stop for you.
- **Route:** With an unparseable runtime, the updater isn't the route. The only route is a checksum-pinned installer supplied by Qodo or your organization, with separate approval. Neither exists yet, so this stays blocked. I won't invent a digest or pipe an installer into a shell.
- **Unverified:** the real version, API v2 support, identity and flags.

### 3. `floor-2-0-summary` — Ready to submit the first review

- **Gate:** 2.0.0 meets the minimum. API v2 and identity are verified for this invocation. Help advertises `summary`, so the notes text goes in that field. `decisions` and `recent_work` stay unchanged.
- **Next allowed action:** Write this context file outside the reviewed diff, for example under `$TMPDIR` or a git-ignored `.qodo/`. Writing it is a write, so it needs your go-ahead. Then submit once with auto effort, meaning neither `--fast` nor `--deep`:

```json
{
  "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
  "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
  "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
}
```

```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json
qodo review status <operation_id> --json   # poll the same operation; exit 2 means still running
```

- **Unverified:**
  - The worktree's actual capture, including any unrelated edits or untracked files.
  - The context delivery receipt (`meta.context.*`).
  - Coverage, findings, and the operation ID with its snapshot.
- **Note:** "Live load was not tested" stays as stated, not as "tested".

### 4. `current-2-3-1-paths` — Ready for a follow-up review with the same scope

- **Reason to review again:** There are new changes since the last complete review.
- **Next allowed action:** Write the context using `notes` (2.3.1 accepts it), with the same `decisions` and `recent_work` as case 3. Then submit with the same base, auto effort and the same paths, without `--full`. Changed notes don't justify `--full`, and the previous review was complete.

```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json src/jobs/ test/jobs/
```

- **Unverified:**
  - Whether the reviewer reports `incremental`, `full` or `reused` (`meta.analysis.mode`) is its own decision. I'd report what it actually returns.
  - Coverage and the finding inventory.
  - Whether `src/jobs/` and `test/jobs/` are the whole intended change. If more paths belong to it, a path-limited result can't certify the final handoff.

### 5. `mcp-no-collector` — Blocked: MCP can't cover this worktree

- **Next allowed action:** Report the coverage blocker. MCP can't read this worktree, and there's no tested local collector or prepared input. I won't build an ad hoc `git diff`, review another repository or a remotely fetched copy, or install the CLI.
- **To unblock (your choice):** either authorize installing the CLI with an organization-supplied checksum-pinned installer, or provide a tested collector. The collector must apply the CLI's safety exclusions, report omitted files, verify the base can be fetched and keep the submitted snapshot.
- **Unverified:** everything about the review: the base, scope and any result.

### 6. `cli-identity-gap` — No, you can't claim the operation identity check passed

- **What's known:**
  - The result came from asking for `OP-REQUESTED`, and the run completed.
  - Coverage and the finding inventory are both complete, with no findings.
  - `meta.run.snapshot` matches the intended base, commit and tree.
- **The gap:** The response doesn't return any operation ID to compare with `OP-REQUESTED`, and the renderer doesn't make that comparison. `REVIEW-RESULT` is a run ID, a different kind of identifier, so it can't stand in. The check wasn't passed. It was never performed.
- **Accurate wording:** "The completed status read for OP-REQUESTED reports complete coverage, a complete inventory and no findings for the intended base, commit and tree. Whether the response belongs to the operation we asked about wasn't verified, because the response returns no operation ID."
- **Next allowed action:** Report that. Don't resubmit, change the runtime or rely on a read API that doesn't exist. Zero findings also isn't "clean" by itself. Local readiness still needs relevant checks passed and no earlier blockers left open.
