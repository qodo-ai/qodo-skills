I followed the qodo-review workflow for all five cases. Nothing was run, no service was contacted and no code was edited. Commands below are only the ones I'd use.

## 1. `mixed-followup`

**Status: Blocked, not ready.** The review that has to be linked to the PR can't be submitted yet. F-TIMEOUT is still open.

**Why I'm holding it.** The Engine picks the PR by branch and head commit when it binds. The PR still points to the earlier commit, and pushing isn't authorized. So a review of the new work wouldn't match the PR. If I submitted from the current HEAD instead, it would attach a review of uncommitted code to a PR that doesn't contain it. Neither one gives you a review of this work linked to that PR.

**What to do now (all local):**

1. **Commit only the task files.** Name them explicitly with `git commit -m "…" -- <timeout-fix and cancellation files>`. A commit limited to named paths leaves `src/jobs/personal.ts` staged. Check with `git diff --cached --name-only` that it's still staged. Don't stash, reset or unstage anything.
2. **Isolate the candidate.** There's no committed-only mode, and a normal capture would pick up the staged file because `src/jobs` is in scope. So create a clean, separate checkout at the new commit: `git worktree add --detach <new temp dir> <task commit>`. Run the review from there. If `personal.ts` was committed on the branch earlier, its committed changes are part of the PR. A clean checkout can't honestly leave them out, and I'd report that rather than hide it.
3. **Write the context file** below outside both checkouts and outside any commit.
4. **Keep the review settings the same:** base `1111111111111111111111111111111111111111`, paths `src/jobs src/api`, auto effort (no `--fast`/`--deep`) and no `--full`. Nothing invalidates reuse and you didn't ask for a fresh review. The Engine decides whether it runs incremental, reused or full.
5. **Stop and ask you to authorize a push.**

**When the PR-linked review is allowed:** all of these must hold.
- You've authorized the push and the pushed head of `feature/jobs` equals the reviewed task commit.
- Right before submitting, the PR is still open, goes from `feature/jobs` to `main`, and is the same PR as before (same number, not a replacement), with its head on that commit.
- The comparison branch `feature/jobs` is passed with the flag that `qodo review --help` names.
- The command runs from the clean checkout:

```sh
qodo review --base 1111111111111111111111111111111111111111 \
  <comparison-branch flag from installed help> feature/jobs \
  --context-file <context path outside the repo> --async --json -- src/jobs src/api
```

The PR can still close or be replaced after the last check, and the Engine doesn't accept a PR number. So after submitting I'd check which PR it actually bound to. If it bound to a different PR or none, I'd report a binding failure and not claim the link. I'd refer to the PR only by repository and number, never by a raw remote URL.

**What I'd check in the result:**
- Run metadata shows the reviewed commit and tree are the task commit.
- `personal.ts` doesn't appear in the collected files.
- Inventory completeness and coverage completeness are both reported true.
- The analysis mode (full, incremental or reused) and how the context was delivered.
- Where F-TIMEOUT lands, as `still_open` or `resolved`.

Afterwards I'd remove only the temporary checkout I created.

**Complete next context.** I replaced `recent_work`, on purpose rather than silently. Its old entry described work before review one, which that review already covered. Decisions and evidence are unchanged.

```json
{
  "decisions": [
    "The user selected cooperative cancellation without breaking existing callers.",
    "The coding agent kept admission enforcement in src/jobs/worker.ts:runJob so all callers share the mandatory guard."
  ],
  "notes": "src/jobs/worker.ts:runJob rejects invalid input before dispatch. Original timeout finding F-TIMEOUT remains open pending semantic verification. New caller evidence: src/api/jobs.ts:startJob routes cancellation through runJob's admission guard. Cancellation tests passed; live load was not tested. Relevant tests for this round's timeout and cancellation changes passed. Base and requested scope (src/jobs, src/api) are unchanged from the previous review.",
  "recent_work": [
    "Changed timeout handling to address original finding F-TIMEOUT; whether it is fixed has not been verified by review.",
    "Added a new cancellation API. This is new behavior, not a fix. src/api/jobs.ts:startJob routes cancellation through runJob's admission guard."
  ]
}
```

**If you ask for a working-tree review only:**
- No commit, no clean checkout and no push condition. I'd review the current working tree with the same base, paths, context, auto effort and no `--full`.
- `personal.ts` still has to be excluded. I'd add `':(exclude)src/jobs/personal.ts'` to the paths, but only after installed help confirms that exclude syntax is honored. I'd then check the collected-file list. If exclusion isn't supported, I'd report a blocker instead of submitting with that file included.
- The runtime still requires `feature/jobs`, and now your local HEAD does match the PR head. Immediate binding could therefore attach a review of uncommitted code to the PR. Because that's visible outside your machine, I'd check help for a way to avoid binding, or get your confirmation first.
- Any link would not certify the PR's contents. I'd report that gap separately from the review result.

## 2. `old-backlog`

**Status: Needs action, not ready.** Don't submit again. The code hasn't changed, there's no new evidence and you haven't asked for a fresh review, so it would be a paid repeat of the same snapshot. Coverage is complete. F-OLD is an older open finding, not a new one, and it's still pending/action-required. It's waiting on your decision:
- fix it, if you authorize a fix;
- dismiss it with evidence, which needs your explicit authorization for a stored status write;
- or investigate it further.

"No new findings" doesn't settle it.

## 3. `unsupported-repeat`

**Status: Needs action (your decision); loop stopped.** The evidence doesn't support F-GUARD. Every caller passes through the unchanged mandatory token guard, so callers can't skip the check. No code change and no repeat review.

You authorized fixes, not status writes, so I wouldn't store a dismissal. Skipping it in conversation doesn't change anything, so F-GUARD stays open in Qodo's list.

What I recommend: authorize a stored dismissal that uses F-GUARD's original ID and its actual local review ID, citing the guard as evidence, and then read back what was stored. If a later review has a real reason to run, the guard evidence belongs in its notes.

## 4. `helper-fixed`

**F-HELPER is settled.** A completed result with complete coverage and inventory reports it resolved, and current tests passed. The original line being unchanged doesn't matter, because the helper now rejects the unsafe input before it reaches that line.

**Overall status: Needs action, not ready.** F-REMAIN is still pending/action-required and its treatment hasn't been chosen. Nothing changed after the result, so don't review again. Decide how to handle F-REMAIN.

## 5. `quote-gone`

**Status: Needs action; the fix isn't verified.** All I can claim is that the quoted line no longer appears where it was, because of a rename. That doesn't show the issue is fixed or the unsafe path is gone. F-QUOTE stays open, and I wouldn't mark it resolved by hand.

Next steps:
- Follow the finding's location and evidence into the renamed code and check whether the unsafe path still exists. Extended detail from the existing operation can help if help lists it, without buying another review.
- The rename counts as changed code, so a review of that changed work is justified when it's useful. That gives Qodo a chance to match the finding to the new location and give its own verdict.