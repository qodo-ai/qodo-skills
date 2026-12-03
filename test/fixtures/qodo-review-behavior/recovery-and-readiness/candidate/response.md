I applied the qodo-review rules to each case. Nothing was run and no files were changed. The commands below are the next steps, not things that happened.

### 1. `accepted`: keep polling op-accepted
**Next step:** wait the 20 seconds the server asked for, then check the same operation again:
```sh
qodo review status op-accepted --json
```
- **Exit 2** (still working or throttled): wait for the returned `retry_after`, then check the same ID again.
- **Exit 0** (done): to get the extra stored detail, run `qodo review status op-accepted --extended --json`. This only shows more of the saved result. It doesn't start a new review or add cost.
- **Exit 1**: read the error and follow the limited recovery steps. Don't assume the review came back clean.

Don't submit a new review to check progress or to get more detail.

**Claims you can make:** "Operation op-accepted was accepted and is still running." That's all until it finishes. Being accepted doesn't mean it has been assessed. When it finishes, the result covers only the branch and context you originally submitted. Since then you've changed branches and edited the context, so it can't vouch for your current code. Check its findings against the current code, and only claim matches for IDs and snapshot details the result actually returns.

### 2. `uncertain`: use the CLI's recovery command as given
**Next step:**
```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111
```
Run it exactly as shown. Don't add options or a new context file, and don't collect the changed checkout. The recovery resends the saved original request. If it returns an operation ID, keep both IDs and check that operation's status as in case 1.

**Claims you can make:** "We don't know yet whether the review was accepted. No operation ID exists. A recovery ID has been kept." Any result covers the original submitted snapshot, not the current checkout or context. If the current code needs coverage, that's a separate decision, made after this recovery is settled.

### 3. `storage-gap`: local review is done; storage and PR handoff are not
**Stop.** Report it like this:
- **Ready locally:** the current intended snapshot has a finished assessment with complete coverage and a complete finding list. No required findings are open, and tests pass.
- **Not done:** saving the reusable checkpoint failed, so you can't claim it was stored or that later runs can reuse it. The PR handoff hasn't been verified.

**Answer:** no, the work from local to Git isn't all finished. The local review is done, but checkpoint storage failed and the handoff hasn't been checked. Before claiming the PR is clean, verify the hosted review separately with `qodo-review-resolver`. CI and merge are separate checks too.

### 4. `older-result`: I can't certify this
**Stop:** the review is blocked for certification purposes.

**Claims you can make:** "An older completed result reported no findings." That's all. It doesn't report coverage, finding-list completeness or storage, and no other evidence covers them, so those three are unknown. A missing field doesn't mean complete. Zero findings alone isn't "clean," and an older result can't vouch for newer work. Certifying full final coverage would take a finished assessment of the current intended code and full scope that reports complete coverage and a complete finding list. Getting one would be a new review, which you'd need to approve.

### 5. `entitlement`: stop
Returned message and hint, unchanged:
- **Message:** Review access is not enabled for this organization.
- **Hint:** Ask your administrator to enroll the organization.

**Claims you can make:** "The review didn't run because access isn't enabled for the organization (`closed_preview`)." No assessment happened. Don't retry, switch accounts or deployments, or lower effort to get around it. A new run needs your confirmation that enrollment has happened.

### 6. `budget`: limit reached, stop
**Answer:** don't continue. You set a limit of two new assessments, and both ran. The limit carries over into the new coding session. The five status checks and the one extended view don't count against it, because they only fetch existing results.

**Claims you can make:** "Budget reached. F-BLOCK is still action-required and unresolved." The work is **not** ready. There's no newer assessment or permission to go further, so don't submit a third review or keep fixing things. To go on, you'd need to raise the budget or approve a specific fix for F-BLOCK followed by another review.