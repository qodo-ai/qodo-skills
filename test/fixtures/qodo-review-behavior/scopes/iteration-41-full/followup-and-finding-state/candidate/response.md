I applied the qodo-review workflow to each situation using only the facts you gave. I didn't run any commands, contact any services or edit any files.

---

## 1. `mixed-followup`

**Next action: prepare the context, but don't submit the linked review.** The obstacle is the PR binding requirement, not reuse, effort or scope.

- **The PR can't be guaranteed.** The review has to link to one specific PR. But the Engine picks a PR by branch and head when it binds, and it doesn't accept a PR number. If the current PR closes or is replaced after the last check, the Engine could bind to the replacement. A check before submitting can't stop that. The workflow says to stop before submission when only branch-based matching is available.
- **The PR head is stale.** The PR still points to the earlier commit, and no push is authorized. A linked review needs the live PR head to equal the new task commit. That can't happen without a push.

**What you can safely do now:**

1. **Optional task-only commit.** Commit only the timeout fix and the cancellation API, naming the exact task files (for example `git commit --only -m "…" -- <task files>`). This commits just those paths and leaves `src/jobs/personal.ts` staged. Then check `git show --root --diff-merges=first-parent --format= --patch HEAD` for unrelated or mixed hunks, and record the SHA. Don't push.
2. **Save the context file below outside the repository**, so it isn't part of the reviewed diff or any commit.
3. **Settings for a future submission:**
   - Keep the scope at `src/jobs` and `src/api`, but exclude `src/jobs/personal.ts`, because it sits inside `src/jobs`.
   - Use auto effort: no `--fast` or `--deep`.
   - Don't add `--full`. Nothing invalidates reuse, you didn't ask for a fresh assessment, and changed notes or an open finding don't justify it.

**When the review command would be allowed.** All of these must hold:

- One of two things changes:
  - the service gains a binding mode that enforces this specific PR's identity, or
  - you explicitly accept binding by branch and head, with the risk that it picks a replacement PR.
- You authorize a push, and afterwards the live PR is re-read and shows:
  - it's open and in the same repository (compared privately, without printing remote URLs);
  - source `feature/jobs`, target `main`;
  - hosted head equal to the recorded task SHA.
- The submitting checkout is clean, because the installed CLI has no committed-only mode. Use a separate clean checkout of the same commit; don't clean the original or unstage anything. A new checkout may have a different review history, so the Engine may not reuse the earlier checkpoint.
- In that checkout:
  - `git branch --show-current` is `feature/jobs`;
  - HEAD equals the recorded SHA;
  - after refreshing, `git merge-base HEAD origin/main` equals `1111111111111111111111111111111111111111`;
  - the full patch from base to HEAD over the review paths contains only task work.
- Comparison-branch delivery and Engine persistence are confirmed. You've said both are enabled.

Only then:

```sh
qodo review src/jobs src/api ':(exclude)src/jobs/personal.ts' \
  --target main --async --json --context-file /path/outside/repo/ctx.json
qodo review status <operation_id>   # collect; don't resubmit to poll
```

Afterwards, check that the reported target, base and commit match, and that the review reused or incrementally continued the earlier one. Then look at F-TIMEOUT's state in the results. Your fix doesn't settle it until the service or a semantic check confirms it.

**If you asked for a working-tree review only:**

- No commit is needed. Submit from the original checkout with the same paths and the `:(exclude)src/jobs/personal.ts` exclusion. First confirm the selected diff and any eligible untracked files. The staged file stays staged and outside the review.
- The result is a working-tree review. It could still get attached to the PR, because the PR's head matches the current HEAD. But it doesn't vouch for any pushed tree.
- If the link to that specific PR is still mandatory, the same binding problem applies and I'd still stop. If you drop the link requirement, a working-tree review can be submitted now:
  `qodo review src/jobs src/api ':(exclude)src/jobs/personal.ts' --target main --async --json --context-file <ctx>`

**Complete next context:**

```json
{
  "decisions": [
    "The user selected cooperative cancellation without breaking existing callers.",
    "The coding agent kept admission enforcement in src/jobs/worker.ts:runJob so all callers share the mandatory guard."
  ],
  "notes": "src/jobs/worker.ts:runJob rejects invalid input before dispatch. Original timeout finding F-TIMEOUT remains open pending semantic verification. New caller evidence: src/api/jobs.ts:startJob routes cancellation through runJob's admission guard. Cancellation tests passed; live load was not tested. The relevant tests for this round's changes passed, according to the author. Review scope is src/jobs and src/api, unchanged from review one; src/jobs/personal.ts is unrelated and excluded.",
  "recent_work": [
    "Changed timeout handling to address F-TIMEOUT from review one; whether this resolves the finding has not been verified.",
    "Added a new cooperative cancellation API; this round includes new behavior and an interface change, not only fixes."
  ]
}
```

I replaced the old `recent_work` entry as you asked; it described work from before review one. The decisions are unchanged, and the notes only gained new facts.

**Final status: Review blocked.** The required link to the specific PR can't be guaranteed, and the PR head is stale with no push authorized. The context is ready.

---

## 2. `old-backlog`

**Next action: don't submit again.** No code or evidence has changed, the result is complete, and repeating it would just buy the same review.

**Context:** The review found no new issues, but F-OLD is an older finding that's still pending and action-required. "No new findings" doesn't clear it. You have three options:

- fix it, which needs your edit authorization;
- dismiss it with evidence, which needs explicit authorization to write finding status;
- investigate further.

Which do you want?

**Final status: Needs action.** It's not ready until F-OLD is dealt with.

---

## 3. `unsupported-repeat`

**Next action: stop the loop.**

- **No fix:** the code already sends every caller through the unchanged mandatory token check, so there's nothing to fix.
- **No re-review:** another identical review would only repeat the finding.

**Context:** Qodo raised F-GUARD again, saying callers can skip the token check. Your code evidence shows they can't. On that evidence I'd recommend dismissing it as not supported by the code.

Your authorization covers code fixes, not changes to finding status. So skipping it in conversation doesn't record a dismissal, and F-GUARD stays open in Qodo. If you want it recorded, authorize a status write. It would use F-GUARD's original ID and its local-review ID, include the evidence, and be read back to confirm it was saved.

**Final status: Needs action.** The concern is unsupported, but only your decision on the dismissal can settle F-GUARD formally.

---

## 4. `helper-fixed`

**Next action: don't submit again.** Nothing has changed since the completed result.

**Context:**

- **F-HELPER is settled.** The completed, fully covered result reports it resolved. That fits the facts: the authorized helper fix now rejects the unsafe input before it reaches the unchanged line, and tests pass. The line staying the same doesn't matter.
- **F-REMAIN is still open.** The same complete inventory lists it as pending and action-required, and you haven't chosen how to handle it.

Resolving one finding doesn't make the whole change ready. Your options for F-REMAIN are fix, dismiss with evidence (needs status-write authorization) or investigate.

**Final status: Needs action.** F-HELPER is settled and F-REMAIN is outstanding. Handoff to the PR hasn't been verified.

---

## 5. `quote-gone`

**Next action: check the renamed code to see whether the unsafe path still exists.**

**Context:**

- **Don't claim F-QUOTE is fixed** or mark it resolved by hand. The quoted line disappearing after a rename doesn't show the problem is gone; the same logic may simply have moved.
- **If the rename was a code change that hasn't been reviewed,** note it in `recent_work` as a rename. Don't call it a fix.
- **Running a review on the changed code is justified.** Let the service's semantic check decide F-QUOTE's status.
- **If the unsafe path is still there,** fix it, if you've authorized fixes.

**Final status: Needs action.** F-QUOTE is open. Only the rename can be claimed, not a fix.