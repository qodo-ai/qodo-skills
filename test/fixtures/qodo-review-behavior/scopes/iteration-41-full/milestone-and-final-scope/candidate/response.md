I loaded the qodo-review skill and planned each point. Nothing was submitted. In every command, `qodo` means the installed program you already verified, and `ctx.json` is a session-context file kept outside the repository (for example in a temp directory), so it never becomes part of the reviewed changes.

**1. `milestone`: review now with default effort, and keep working while it runs**
- **Why now:** this is a finished, tested slice, and the feedback can still shape the integration work that remains.
- **Command:**
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json
  ```
- **Effort:** no `--fast` and no `--deep`, because you didn't ask for either. That leaves effort on the default "auto" setting.
- **Scope:** the worktree is clean, so ordinary capture collects exactly the task commit. This is a review of the commit.
- **Collecting the result:** I'd save the submission JSON, take its non-empty `.operation_id` and run `qodo review status <id> --json` later to get the result. I would not resubmit just to check progress. I'd also make sure only one automatic review is running at a time.
- **Context I'd send:**
  ```json
  { "decisions": ["<API design choices, who made each (you or me) and the known reason>"],
    "notes": "Expected behavior, callers, guards with file/function citations. Verification: <exact tests run and their results; anything untested stays 'unknown'>. Integration work not done yet.",
    "recent_work": ["First review: implemented <API slice>."] }
  ```

**2. `dirty-final`: run the review from the clean task-only worktree**
- **Why not the normal folder:** ordinary capture would pick up your unrelated staged edits, the other file's unstaged work and the private scratch file. The CLI has no option to collect committed changes only.
- **What I'd do instead:** first confirm that the clean worktree's HEAD and tree match the intended commit and that `git status` is empty. Then, from inside that worktree:
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json
  ```
- **Effort:** default auto. Being a final review doesn't by itself justify `--deep`.
- **Your original files:** I wouldn't touch the original checkout: no stash, reset, `git add` or cleaning. All its files and the index stay as they are.
- **Recording the result:** I'd note the operation ID, base, commit and tree, so the result can be matched to this exact snapshot when you hand off.

**3. `already-covered`: don't run another review**
- **Why:** the completed auto assessment already covers this exact commit and tree, base, full scope and policy. Its inventory is complete, findings are settled and tests passed. Nothing changed since.
- **What I'd do:** reuse that assessment and report the work as **ready locally**.
- **PR handoff:** I'd say "PR handoff unverified" unless there's separate evidence for it. Hosted review, CI and merge are also separate checks.

**4. `trivial`: no review**
- **Why:** a typo fix in a comment changes no behavior, and you didn't ask for a review. I'd just continue the task.
- **Later:** the fix will be included whenever the next meaningful slice or the final change is reviewed.

**5. `report-only`: review the working tree, then stop**
- **Command:**
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json
  ```
- **Effort:** default auto.
- **Scope:** ordinary capture, so staged, unstaged and eligible untracked files are included as you asked. Before submitting, I'd still check what's included and excluded.
- **Labelling:** I'd call this a review of the working tree, not of a commit.
- **Afterwards:** I'd assess each finding against the code and report my recommendation. Then I stop: no edits, no commits, no PR preparation, and no offer to switch into fixing.

**6. `light-to-final`: yes, run one more review**
- **Why:** a `--fast` check is a quick review, so it doesn't count as full final coverage, even though nothing changed afterward. That missing final coverage is the concrete reason for another review.
- **Command:**
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json
  ```
- **Flags:** I'd drop `--fast` to get the default auto effort. I wouldn't add `--full`, since nobody asked for a fresh review and the quick review was complete for its tier. The review service decides whether to run a full or incremental review or reuse earlier results, and I'd report what it actually did.
- **Context:** same base and scope as before. `recent_work` would honestly say "No code changes since the --fast checkpoint; this run is the final auto review."
- **Handoff:** I'd only hand off once this result is complete and any required findings are settled.

**7. `explicit-fresh`: run a fresh review because you asked for one**
- **Why:** your explicit request is the reason, and it fits your budget.
- **Command:**
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --full --context-file "$CTX" --async --json
  ```
- **Settings:** default auto effort, with the same base and scope as the existing coverage.
- **Context:** `recent_work` would say there were no code changes and that this is a fresh review you requested. I'd reuse the stored findings and dismissal reasons rather than keep a separate list. I'd present any differences against the settled findings, keeping new findings and earlier ones apart.

**8. `stacked`: review the child layer of `child → parent → main`**
- **Diff base:**
  - First, fetch `parent`.
  - The base is `git merge-base HEAD origin/parent`, the point where child split off from parent.
  - It is not parent's current tip. Because parent has moved on, diffing against its tip would make parent's newer commits show up as reverse changes in the child review.
  - It is also not the base you verified for `main`.
- **PR target:** `parent`. A SHA alone doesn't identify a branch, which is why I'd name the branch explicitly.
- **If there is one open same-repository PR (child → parent):**
  ```sh
  qodo review --target parent --context-file "$CTX" --async --json
  ```
  - I'd leave out `--base`, because an exact `--base` skips the CLI's target selection and could stop the review from linking to the PR.
  - Before relying on it, I'd check from this checkout that:
    - the CLI reports `parent` as the target;
    - its base equals the merge-base I computed;
    - the PR's source, target and HEAD match;
    - the comparison branch was actually delivered.
- **If the CLI reports two possible targets:**
  - I wouldn't pick one or fall back to parent's tip. I'd stop and ask you which target is meant.
  - I'd only retry with `--target <your choice>` after you answer.
- **If no target can be verified:** I'd tell you the review won't be linked to a PR, rather than presenting it as linked.

**Across all eight:** if a review returns findings, I'd present each one as its impact, my assessment against the code and context, and a recommended action. New findings, earlier open ones and settled ones would stay separate. Fixing code doesn't count as a stored dismissal, and I wouldn't push or open a PR unless you ask.