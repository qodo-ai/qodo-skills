# Scenario 1: `mixed-followup`

**Next action: do not submit yet.** The review has to link to one specific PR, and two problems stop that from happening safely right now.

1. **The PR head is still the earlier commit, and you haven't authorized a push.** The Engine picks a PR by branch and head at binding time. The snapshot I would review (the task commit plus the exclusion) isn't on the PR, so a review now can't represent the PR candidate. If I submitted from the current HEAD, it would bind uncommitted work to a PR that doesn't contain it.
2. **The Engine can't pin a PR by number, and the PR can close or be replaced after the last check.** Any check I run before submitting leaves a gap before binding happens. Persistence and immediate binding are on, so binding to the wrong PR would be a stored, outward-facing mistake.

**What I can do now (all local and permitted):**
- **Commit the task changes only**, for example `git commit --only -- <the two task paths>`. This commits just those paths. `src/jobs/personal.ts` stays staged and is not committed. No stash, reset or unstage.
- **Prepare the context file outside the reviewed tree** (shown below).
- **Keep the same review settings.** Base stays `1111111111111111111111111111111111111111` (the supplied `origin/main` merge base), paths stay `src/jobs` and `src/api`, effort stays auto.
- **No `--full`.** Nothing invalidated reuse, the scope is unchanged and you didn't ask for a fresh assessment. Changed notes and an open F-TIMEOUT don't justify it, so the Engine should continue incrementally.

**Why another review is justified:** there's changed code that hasn't been reviewed. That's the timeout fix and a new cancellation API, which is new behaviour and not just fixes.

**Prepared command.** Run it from a clean `git worktree` checked out at the pushed task commit. Installed help has no committed-only mode, so a clean checkout is how this certifies the committed candidate. `personal.ts` is still staged and uncommitted, so it won't exist in that checkout. The exclude pathspec is extra protection.

```sh
qodo review --base 1111111111111111111111111111111111111111 \
  <comparison-branch flag from `qodo review --help`> feature/jobs \
  --context-file <path outside the repo>/session-context.json \
  --async --json -- src/jobs src/api ':(exclude)src/jobs/personal.ts'
```

**The command is permitted only when all of these hold:**
1. You authorize the push and it happens, so the PR's head equals the reviewed task commit SHA.
2. The review runs from a clean checkout at exactly that commit, and `personal.ts` is excluded.
3. Right before submitting, the PR from `feature/jobs` to `main` is confirmed open and its head matches. In output, refer to it only by repo, branch and PR number, never by remote URL.
4. The remaining binding gap is dealt with, because the Engine can't take a PR number. Either:
   - you explicitly accept that gap, and after submitting I read back which PR got bound and report any mismatch, or
   - the runtime gains a way to pin a specific PR.

   Without one of these, "must link to the specific PR" can't be guaranteed, and I would not submit.

After it runs, I poll the same operation ID and never resubmit. Then I check `finding_state.complete` and `meta.coverage.complete`, the analysis mode, any context truncation, and F-TIMEOUT's current state.

**Complete next context.** `decisions` and `notes` are kept word for word. I replaced `recent_work` as you asked; the earlier entry described work from before review one.

```json
{
  "decisions": [
    "The user selected cooperative cancellation without breaking existing callers.",
    "The coding agent kept admission enforcement in src/jobs/worker.ts:runJob so all callers share the mandatory guard."
  ],
  "notes": "src/jobs/worker.ts:runJob rejects invalid input before dispatch. Original timeout finding F-TIMEOUT remains open pending semantic verification. New caller evidence: src/api/jobs.ts:startJob routes cancellation through runJob's admission guard. Cancellation tests passed; live load was not tested.",
  "recent_work": [
    "Changed timeout handling to address previous-review finding F-TIMEOUT; relevant tests passed, but the fix has not yet been semantically verified by review.",
    "Added a new cancellation API; this round includes new behavior, not only fixes."
  ]
}
```

**If you asked for a working-tree review only:**
- I wouldn't commit anything.
- I'd use the same context, base, paths, exclusion and auto effort.
- The result would be a local assessment only. It wouldn't certify or link to the PR.
- **Problem:** the runtime still requires the comparison branch, and binding is immediate. With nothing committed, local HEAD equals the PR's head, so the Engine would likely bind this dirty review to the PR and misrepresent its coverage.
- **So it's only permitted if** installed help offers a supported way to skip binding, or you explicitly accept that binding and I report it as not representing the PR. I wouldn't change persistence or deployment settings to get around this.
- No push would be needed.

# Scenario 2: `old-backlog`

- **Don't submit again.** No code or evidence has changed and the result is complete, so another run would just pay for the same answer.
- **It's not ready: needs action.** Finding F-OLD is still open and needs action. No new findings doesn't settle it.
- **Your choice:**
  - **Fix it** (needs authority to edit). Then test and run a follow-up review.
  - **Or dismiss it with evidence.** A stored dismissal needs your explicit authorization. It's written using F-OLD's original ID and its local-review ID, then read back to confirm.

# Scenario 3: `unsupported-repeat`

- **Assessment:** finding F-GUARD isn't supported. The current code shows every caller goes through the unchanged mandatory token guard, so callers can't skip the check.
- **No code change and no further review.** Re-fixing guarded code or buying another identical review would be the unproductive loop to stop.
- **Recommendation:** dismiss it, citing the guard. You authorized code fixes, not finding-status writes, so I won't write a dismissal. Skipping it in conversation is not a stored dismissal, so F-GUARD stays open in Qodo's inventory.
- **Status: needs action.** The human decision left is whether to authorize that dismissal.

# Scenario 4: `helper-fixed`

- **F-HELPER is settled.** The completed, complete result reports it resolved. The current code supports that: the corrected helper rejects the unsafe input before it reaches the unchanged line, and tests passed. The line being unchanged doesn't matter, because the input can no longer get there.
- **Overall: needs action, not ready.** The same complete inventory keeps F-REMAIN open and needing action, and you haven't chosen how to handle it.
- **Don't resubmit.** Nothing changed after the result.

# Scenario 5: `quote-gone`

- **Can't claim it's fixed.** The quoted line disappearing in a rename isn't a fix. There's no fix verdict and no evidence the unsafe path is gone.
- **F-QUOTE stays open.** I won't mark it resolved or dismissed.
- **Next step:** find the renamed code and check whether the unsafe path still exists there.
- **Follow-up review:** if the rename hasn't been reviewed yet, one incremental review is justified. Its `recent_work` would describe the rename, not call it a fix.
- **Status: needs action.**