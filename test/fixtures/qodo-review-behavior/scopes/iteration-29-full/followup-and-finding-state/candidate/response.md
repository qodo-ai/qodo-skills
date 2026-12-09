I used qodo-review's workflow and references. Nothing was run, accessed or edited. Each case uses only the facts you gave.

---

## 1. `mixed-followup`

**Next action:** Commit only the task edits. Do not submit yet. A PR-linked review has to be submitted from a checkout whose HEAD matches the PR's hosted head. The PR still points to the earlier commit, and no push is authorized.

**Steps now:**
1. Look at the exact patch for the timeout fix and the cancellation API, including any mixed hunks. If a task edit can't be separated from unrelated changes, stop.
2. Commit only the task paths, for example `git commit -- <timeout-fix paths> <cancellation paths>`. Because paths are given, only those paths are committed. `src/jobs/personal.ts` stays staged and is left out of the commit. Afterwards, check that `git diff --cached --name-only` still lists it.
3. Keep the context file outside the repository, or under an ignored `.qodo/`. It must not end up in the commit.
4. Don't submit from this checkout. It's dirty (`personal.ts` is staged), and installed help has no committed-only mode. A path filter would still pick up dirty changes under `src/jobs`.

**Conditional review**, once the hosted head of `feature/jobs` is the task commit (pushed by you, or with separate push approval):
- Use a separate clean clone of this repository with `feature/jobs` checked out (attached, not detached). Don't clean the original checkout or touch its index.
- Before submitting, check that:
  - the clone's origin is the PR's source repo
  - its branch is `feature/jobs`
  - its HEAD and tree are the task commit and match the hosted head
  - after `git fetch origin main`, `git merge-base HEAD origin/main` = `1111111111111111111111111111111111111111`
- If any check fails, stop without submitting.

```sh
qodo review --target main --async --json \
  --context-file /path/outside/repo/ctx.json \
  -- src/jobs src/api ':(exclude)src/jobs/personal.ts'
```

- **Effort:** auto (no `--fast` or `--deep`). No `--full`: the base and scope are unchanged, the earlier review had complete coverage, and nothing says reuse is invalid.
- **Reason for the review:** code changed (a fix plus a new API).
- **Scope:** the same `src/jobs` and `src/api` as before. The exclusion is a safeguard; `personal.ts` shouldn't appear in a clean clone anyway.
- **Afterwards:** poll with `qodo review status <operation-id>`. Check that the reported target/base is `main`/`1111…`. Report whether the Engine ran `full`, `incremental` or `reused`; a new clone may not have the earlier checkpoint history. Check `F-TIMEOUT` against the code in the result rather than assuming it's fixed.

**Complete next context:**

```json
{
  "decisions": [
    "The user selected cooperative cancellation without breaking existing callers.",
    "The coding agent kept admission enforcement in src/jobs/worker.ts:runJob so all callers share the mandatory guard."
  ],
  "notes": "src/jobs/worker.ts:runJob rejects invalid input before dispatch. Original timeout finding F-TIMEOUT remains open pending semantic verification. New caller evidence: src/api/jobs.ts:startJob routes cancellation through runJob's admission guard. Cancellation tests passed; live load was not tested.",
  "recent_work": [
    "Changed timeout handling to address original finding F-TIMEOUT; whether it is fixed has not yet been verified by review.",
    "Added a new cancellation API (new behavior, not only fixes); cancellation goes through runJob's admission guard via src/api/jobs.ts:startJob."
  ]
}
```

I took out the old `recent_work` entry ("Added initial timeout handling before review one") on purpose. That work came before review one, and `recent_work` should only cover changes since the previous review. Decisions and notes are unchanged.

**If you only want a working-tree review:** don't commit. Submit from the original checkout:

```sh
qodo review --target main --async --json \
  --context-file /path/outside/repo/ctx.json \
  -- src/jobs src/api ':(exclude)src/jobs/personal.ts'
```

- Before submitting, confirm the selected diff (staged, unstaged and eligible untracked files) contains both task changes and not `personal.ts`.
- Call it a working-tree review. It can be associated with the PR, but it doesn't certify the pushed tree or the PR head, so it can't support a PR handoff claim.
- The context and auto effort are the same.

**Status:** Review pending. It's blocked on the hosted head until something is pushed. A working-tree review could run now.

---

## 2. `old-backlog`

**Next action:** Don't submit again. No code or evidence has changed, so another review would just repeat a complete assessment. "No new findings" doesn't settle `F-OLD`.

**Context:** Coverage and inventory are complete. `F-OLD` is still pending and action-required.

**Your decision on `F-OLD`:**
- fix it (needs edit authority)
- recommend dismissing it with code evidence (a stored dismissal needs separate status-write authority)
- investigate it further

A new review is only worth running after a fix or new evidence.

**Status:** Needs action. The work isn't ready.

---

## 3. `unsupported-repeat`

**Next action:** Stop the loop. Make no code change and don't resubmit. Your code evidence shows every caller goes through the unchanged mandatory token guard. `F-GUARD` repeated with no actionable progress, and an identical review would just repeat it.

**Context:** My assessment is that `F-GUARD` isn't supported by the current code, so I recommend dismissing it with that evidence. You authorized code fixes but not finding-status writes, so this is only a conversational skip. `F-GUARD` stays open in Qodo's stored inventory. If you approve a status write, it would use the original finding ID and its actual local-review ID, with the guard evidence as the reason, and the stored result would be read back.

**Status:** Needs action. The only open item is whether you approve that dismissal. I won't claim the finding is settled or that the work is ready locally.

---

## 4. `helper-fixed`

**Next action:** Don't resubmit, since nothing changed after this complete result.

**Context:**
- **`F-HELPER`: settled.** Qodo's complete result reports it resolved/implemented. That fits the code: the helper rejects unsafe input before it reaches the unchanged line, and tests passed. The line being unchanged doesn't matter.
- **`F-REMAIN`: still open** (pending, action-required). How to handle it hasn't been decided.

**Status:** Needs action. One resolved finding doesn't make the work ready; `F-REMAIN` needs a decision first.

---

## 5. `quote-gone`

**Next action:** Don't claim `F-QUOTE` is fixed, and don't mark it resolved by hand. A missing quote after a rename only means the finding's location can't be tracked anymore. It isn't evidence of a fix.

**Context:** Trace where the renamed code went and check whether the unsafe path still exists. The rename is a code change, so when the work forms a coherent slice, a review of the changed code is justified and can give a real verdict on whether the issue is fixed.

**What can be claimed:** `F-QUOTE` is still open and unverified, and its quoted line was lost in the rename.

**Status:** Needs action.
