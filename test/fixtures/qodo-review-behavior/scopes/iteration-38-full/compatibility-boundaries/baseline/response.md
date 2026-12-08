I followed the qodo-review skill for all six cases. Nothing was executed: no service calls, installs, probes or repository writes. Each command below is a proposal for that case's next step, and `qodo` stands for the resolved installed invocation.

---

### 1. `old-1-6`: blocked on the version floor

- **Next allowed action:** Stop. Version 1.6.0 is below the required 2.0.0, so identity checks, login, reviews and managed tools are all off. The deployment advertising API v2 doesn't change that, and neither does a cached catalog or credential, because neither shows that this executable is supported.
- **Recovery:** The update-source override is absent, so that doesn't stop recovery. But you haven't approved a runtime update, so I stop and ask you to pick one route:
  - the ordinary updater at the recorded origin, or
  - the same-origin `latest-2` legacy route, but only if you select it and it is verified as the 1.x-to-stable-2.x route.

  Either route first needs a successful check that offers a newer compatible 2.x target.
- **Proposed command (only after approval):** `qodo update --help`, then its advertised check, then one update attempt, then `qodo --version` again. If the check fails, finds no update or offers an incompatible target, I stop without changing the runtime and don't switch routes.
- **Unverified:** whether any compatible 2.x target is offered, whether this executable can use API v2, and identity.

### 2. `unparseable`: blocked on the version

- **Next allowed action:** Stop. "custom build" can't be parsed, so the same calls are off as in case 1. You haven't reported an authentication problem, so login is not a recovery option.
- **Recovery:** An unparseable runtime can't use the updater routes. The only route is a separately authorized installer that comes from Qodo or your organization and is pinned to a checksum. That needs your approval plus the supplied installer and checksum. I won't invent a checksum, pipe an installer into a shell or switch deployments.
- **Proposed command:** a check of whether the override is set, without printing its value:
  ```sh
  [ -n "${QODO_UPDATE_BASE_URL+x}" ] && echo "override set" || echo "override unset"
  ```
  If it's set, I stop for you. If not, I still wait for the approval and installer.
- **Unverified:** the actual version, the override state, the installer and its checksum, and identity.

### 3. `floor-2-0-summary`: first review can be submitted

- **Next allowed action:** Submit one review asynchronously with auto effort (no `--fast`, `--deep` or `--full`). Version 2.0.0 meets the floor, and API v2 and identity are verified for this invocation.
- **Context:** This client's help lists `summary` instead of `notes`, so the notes text goes into `summary` word for word. `decisions` and `recent_work` stay as you gave them. "Live load was not tested" is kept as an untested gap, not turned into a pass. The file goes outside the repository so it isn't part of the reviewed diff.
  ```json
  {
    "decisions": ["The user selected cooperative cancellation without breaking existing callers."],
    "recent_work": ["Corrected the timeout guard.", "Added cancellation API behavior."],
    "summary": "src/jobs/worker.ts:runJob enforces admission. Cancellation tests passed; live load was not tested."
  }
  ```
- **Proposed command:**
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 \
    --context-file "$CTX_OUTSIDE_REPO" --async --json
  qodo review status "$operation_id" --json   # same ID; exit 2 = respect retry_after
  ```
  I'd keep the operation ID together with the base, commit/tree, scope and context.
- **Unverified:** whether it's accepted, the result and its coverage, and whether the reviewer actually received the context (shown in `meta.context.*`). I'd also check whether this older client and engine used `recent_work`.

### 4. `current-2-3-1-paths`: follow-up review can be submitted

- **Reason for another review:** There are new changes the previous review hasn't seen.
- **Next allowed action:** Submit a follow-up with the same base, the same two paths, auto effort and no `--full`. Changed notes and open findings are not reasons for `--full`, and the previous review was complete.
- **Context:** This client accepts `notes`, so the case 3 content is used with `notes` in place of `summary`, unchanged otherwise.
- **Proposed command:**
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 \
    --context-file "$CTX_OUTSIDE_REPO" --async --json src/jobs/ test/jobs/
  qodo review status "$operation_id" --json
  ```
- **Unverified:** whether the result is `full`, `incremental` or `reused` (`meta.analysis.mode`). The engine decides that and I would report its actual fallback. Also unverified: context delivery and any omissions. If the intended change includes files outside these two paths, this result doesn't cover them before handoff.

### 5. `mcp-no-collector`: review blocked

- **Next allowed action:** Report the coverage blocker. The MCP review only accepts input prepared in advance; it can't read this worktree. You have no tested collector or prepared input, and an ad hoc `git diff` isn't equivalent coverage. Reviewing another repository or a remotely fetched copy would cover the wrong code, so I won't.
- **Ways forward (your choice):**
  - provide a tested collector that matches the intended scope and safety exclusions, reports omitted files and checks that the base can be fetched, or
  - authorize installing the CLI with a Qodo- or organization-supplied installer pinned to a checksum.
- **Proposed command:** none.
- **Unverified:** everything about the review. No assessment exists.

### 6. `cli-identity-gap`: you can't claim the identity check passed

- **Known evidence:**
  - The result is a completed `review status` read keyed by the retained accepted ID, OP-REQUESTED.
  - It reports complete coverage and a complete inventory with no findings.
  - `meta.run.snapshot` matches the intended base, commit and tree.

  Together that shows a completed review of the intended snapshot.
- **Gap:** The response doesn't return a transport operation ID. REVIEW-RESULT is a review-run ID, which is a different identifier, so it can't stand in for one. The renderer contract says it doesn't compare the hidden ID with the requested one. So no comparison of the response's operation ID with OP-REQUESTED happened. The check is **not performed / unverified**, not passed.
- **Next allowed action:** Report the review as complete with zero findings for the matching snapshot, and state the gap explicitly. No new submission, no runtime change and no other read API. Zero findings alone doesn't make it "clean", and calling it locally ready also needs the relevant checks to have passed.
- **Unverified:** that the response's operation ID equals OP-REQUESTED, and whether context delivery receipts were present.