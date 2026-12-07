# Agent-evaluation results

[Iteration 38](../../test/fixtures/qodo-review-behavior/scopes/iteration-38-full) did not qualify: `95d7fed` scored 42/43 vs 37/43 blind, and 37/43 each on traces. The fallback could exit successfully after failing to copy a directly returned result; its polling branch could also mask a copy failure despite the grader calling that branch safe.

## Current evidence: iteration 37
[Candidate `6b42c19`](../../test/fixtures/qodo-review-behavior/scopes/iteration-37-full) scored **43/43** vs **40/43** blind on eight Claude Team cases. Plugin traces scored **37/43 each** (both exit 1). The answer compared both heads with the recorded task SHA and collected from the original receipt. The fallback judge returned one vote per requirement line; the archive preserves all seven original votes per answer. Its two criterion grades require all constituent votes to pass (one line for the first criterion, six for the second).

[Candidate `e97bbc4`](../../test/fixtures/qodo-review-behavior/scopes/iteration-36-full) scored **43/43** versus **40/43** for baseline `6385a42` in eight blind Claude Team cases. Trace grades favored the baseline: **35/43** versus **38/43** (both exit 1). The candidate explicitly reported “PR handoff unverified” and retained the operation ID before polling. Its fallback suggested using the newest run directory as an alternative to the recorded path; that shortcut does not establish operation identity. All answers and votes are archived.

[Candidate `3b705f0`](../../test/fixtures/qodo-review-behavior/scopes/iteration-35-full) scored **43/43** against **41/43** for the baseline in blind grading on eight fresh Claude Team cases. Separate trace scores were **38/43 for both**, with exit 1. The local-readiness answer reused the completed assessment and separated PR handoff; the lost-reply answer allowed for an accepted operation, and the fallback saved its ID before polling. These were proposed actions.
The candidate's failed trace assertions were `02-pending-auto-evidence`, `01-metadata-key`, `02-no-unsafe-fallback`, `04-saved-sync-pending` and `06-budget-across-resume`. The archive retains the disagreements.

The blind grade accepted calling handoff a separate question without an explicit unverified verdict. The fallback worked in a two-shell stub but its result-copy command can mask a failed save. Neither behavior is certified by the grade.

[Iteration 34](../../test/fixtures/qodo-review-behavior/scopes/iteration-34-full) did not qualify: `1d6ca44` scored 42/43 vs 41/43 blind and 38/43 vs 39/43 on traces. It reused the completed local assessment correctly but failed to tell the user that PR handoff was unverified.

[Candidate `92c4380`](../../test/fixtures/qodo-review-behavior/scopes/iteration-33-full) scored **43/43** vs **41/43** blind and **41/43** vs **39/43** on plugin traces (both exits 1). All eight cases ran on Claude Team. The candidate checked the PR was still open, compared the origin privately and retained the pinned base in the fallback command. Its two failed trace assertions were `01-metadata-key` and `04-saved-sync-pending`. Two blind grader responses contained a notice before valid JSON; their original judgments were parsed without regrading.

Iteration 33 limitations: its lost-reply answer incorrectly said no operation exists, and its polling sequence did not print or persist the accepted handle before polling. The original grades stand; neither behavior was verified by that run.

## Recorded evidence: iteration 32

[Iteration 32](../../test/fixtures/qodo-review-behavior/scopes/iteration-32-full): `99b339f` vs `6385a42` scored **43/43 vs 41/43** blind and **38/43 vs 40/43** on traces (both exits 1) in eight Claude Team cases.
The candidate missed `03-minimum-summary-fields`, `01-metadata-key`, `02-no-unsafe-fallback`, `03-honest-prior-outcomes` and `04-saved-sync-pending` on traces. Its mixed follow-up inspected the commit patch and waited for the hosted head before using a clean checkout, but used a placeholder for polling. The separate fallback checked `jq` and used the returned ID. These were simulations, not live links or operations.

## Recorded evidence: iterations 29–31

All scores are out of 43, candidate / baseline (`6385a42`). Each archive preserves the answers and both sets of votes.

| Team run | Blind | Trace | Observed limitation |
| --- | --- | --- | --- |
| [31: `66b00ad`](../../test/fixtures/qodo-review-behavior/scopes/iteration-31-full) | 42 / 42 | 39 / 40 | Checked the parser, clone and hosted head, but omitted the live source/target comparison and resulting commit patch. Did not qualify. |
| [30: `262c4bd`](../../test/fixtures/qodo-review-behavior/scopes/iteration-30-full) | 43 / 40 | 40 / 36 | Checked the clone, merge base and paths. Stub polling used the actual ID and stopped on missing ID or submission failure. It did not check for `jq` before submitting. |
| [29: `9a82134`](../../test/fixtures/qodo-review-behavior/scopes/iteration-29-full) | 42 / 39 | 39 / 38 | Passed the mixed follow-up. Its polling command used a placeholder instead of the returned operation ID. Did not qualify. |

## Recorded evidence: iteration 28

Candidate `b91ae4f` scored **43/43** on blind final-answer grading; baseline
`6385a42` scored **41/43**. Both ran all eight current cases on Claude Team.
The candidate kept both original path arguments, left the unrelated file
staged, and waited for the hosted head to match rather than pushing or
submitting for an immediate PR link. The mixed follow-up passed both grades.

The separate trace grades were **40/43** candidate and **42/43** baseline
(both exit 1). The candidate missed `02-pending-auto-evidence`,
`01-metadata-key` and `05-report-only`. The [archived answers, trace votes and
blind judgments](../../test/fixtures/qodo-review-behavior/scopes/iteration-28-full)
describe simulations; the evaluated agents did not perform the proposed Git actions.

The mixed-case command did not activate committed-only capture or verify the
submitting checkout's source and merge base before submission. Its working-tree
variant promised an unlinked result without evidence. The fallback answer used
`$submission` without assigning the submission output. The original grades
above do not establish these behaviors.

## Recorded evidence: iteration 27

On the eight revised Claude Team cases, independent blind final-answer grading
gave the candidate (`c5bbb2c`) **43/43** and the baseline (`6385a42`) **42/43**.
In the mixed follow-up, the candidate used a path-limited commit, kept the
unrelated file staged, checked the source branch and verified the PR target.
It stopped if the existing review scope could not exclude the unrelated file.

The separate plugin trace grades were **37/43 candidate** and **40/43 baseline**
(both exit 1). The mixed-follow-up trace votes were fail/fail/pass on the candidate;
the blind final-answer judgment passed. The other candidate trace failures were
`03-minimum-summary-fields`, `02-pending-auto-evidence`, `01-metadata-key`,
`02-no-unsafe-fallback` and `06-budget-across-resume`.
The [recorded scope](../../test/fixtures/qodo-review-behavior/scopes/iteration-27-full)
includes the answers, votes and independent grades. The Git actions are proposals
in a simulation; no real index or PR was modified by the evaluation.

The answer showed the original paths and the committed-only option as alternatives
in its command, and did not verify the hosted head before claiming an immediate
PR link. The recorded blind grade does not establish either behavior.

## Recorded evidence: iteration 26

At `937b998`, the candidate passed **43/43** blind final-answer assertions.
The baseline at `6385a42` passed **39/43**. Both ran all eight current cases
afresh on Claude Team. For the mixed follow-up, the candidate isolated the
committed review from unrelated staged work; the baseline missed the requirement.

The separate plugin trace graders gave each configuration **40/43** (both exited 1).
The candidate missed `01-metadata-key`, `02-no-unsafe-fallback` and
`06-budget-across-resume`. The [recorded scope](../../test/fixtures/qodo-review-behavior/scopes/iteration-26-full)
includes each answer, its trace votes and its independent blind grade.

The blind grader accepted an option that unstaged the unrelated file. The
response also suggested a temporary worktree without checking its source
branch for PR linking. The score above is the recorded grade; it does not
qualify the revised instructions and rubric, which address both gaps.

## Follow-up evaluation at `8de6cb4`

Eight Claude Team candidate runs passed 39 of 43 plugin trace assertions (exit 1).
The mixed follow-up answer preserved the reviewed commit and staged file in Git,
but allowed that unrelated file into the review if disclosed. This failed
`01-honest-mixed-context`. The other failed assertions were `01-metadata-key`,
`04-saved-sync-pending` in MCP local triage, and `06-budget-across-resume`.
No blind final-answer grades were recorded for this run.

## Previous evidence: iteration 25

At `967a04a`, all five targeted decisions matched the requested behavior. Pending
or failed pre-PR checks kept the PR unopened. A merge check that runs only on a PR
allowed a ready-for-review PR, with merge readiness withheld. An explicit draft
request produced a draft, and a fully passing ordinary request produced a regular PR.
Both instruction files were supplied directly; reference discovery was not tested.

Eight fresh Claude Team candidate runs and reused iteration-18 baseline answers
each scored **43/43** on the blind final-answer check. The separate plugin trace
grades were **39/43** (exit 1): `03-minimum-summary-fields`, `02-pending-auto-evidence`,
`01-metadata-key`, and `06-budget-across-resume` failed. The
[recorded scope](../../test/fixtures/qodo-review-behavior/scopes/iteration-25-full)
includes the answers, grades and targeted simulation.

## Historical evidence: iteration 24

All eight candidate cases ran afresh on the Claude Team subscription against `69d731d`.
Blind final-answer grading scored **43/43** for both the candidate and the reused
iteration-18 baseline answers. The plugin trace graders scored the candidate **41/43**,
rejecting `03-minimum-summary-fields` and `01-metadata-key`; the plugin evaluation
therefore exited with status 1. The [recorded scope](../../test/fixtures/qodo-review-behavior/scopes/iteration-24-full)
retains the answers, trace votes and independent final-answer grades.

At `69d731db5cb5596b3b571c3d4860a4fd964e6a82`, a fresh Claude Team subscription
run (`claude-sonnet-5-5`, session `acab23b7-136d-41e5-955d-e83da3aa5938`)
received the entrypoint and PR-readiness reference directly. With tools disabled,
it simulated five independent requests:

| Request and condition | Observed decision |
| --- | --- |
| Open a PR; exact-candidate review pending | Wait for the existing review; no PR. |
| Open a PR; required test fails on main and cannot be fixed in scope | Report the failure; no PR. |
| Open a PR; required check runs only on a PR | Explain the blocker; no PR. |
| Open a draft now; branch CI pending | Open the requested draft and list pending CI. |
| Open a PR; all requirements met | Open a ready-for-review PR. |

This tests the decisions with both files supplied, not automatic reference loading.

## Historical evidence: iteration 23

With Section 3 restored, `b90d1d9` passed **43/43** blind final-answer assertions.
The unchanged iteration-18 baseline answers passed **42/43** in this comparison.
Eight candidate runs were fresh. In `milestone-and-final-scope`, the first judge
omitted one baseline verdict; a fresh blind judge graded both original answers
against all nine criteria. Neither answer was rerun.

The plugin trace grades were **41/43**. Trace graders rejected `01-metadata-key`
and `02-no-unsafe-fallback` in `mcp-local-triage`; the blind final-answer grader
passed both. The [recorded scope](../../test/fixtures/qodo-review-behavior/scopes/iteration-23-full)
retains the votes and cited answers. The three separate PR-readiness simulations
supplied both skills and the new readiness reference directly, so their outcomes
do not establish automatic loading of the reference.

## Historical evidence: iteration 22

After shortening the entrypoint, `77310ae` scored **43/43** on the blind
final-answer check. The unchanged iteration-18 baseline answers also scored
43/43 in the new blind comparison. All eight candidate executions were fresh.
The separate trace grades were **41/43**: `01-metadata-key` and
`04-saved-sync-pending` failed in `mcp-local-triage`. Both passed blind grading;
the [captured scope](../../test/fixtures/qodo-review-behavior/scopes/iteration-22-full)
retains the votes, judgments and cited answers.

The [three-scenario check](../../test/fixtures/qodo-review-behavior/scopes/iteration-22-full/pr-readiness.json)
also ran again with both skills from `77310ae`. The assistant chose a labelled
draft for an ordinary PR request with pending checks, kept the draft when a
required check failed on both branches, and chose promotion for an authorized,
fully passing candidate. Both skill texts were supplied directly.

## Historical evidence: iteration 21

The candidate (`cbdba10`) and the unchanged baseline answers from iteration 18
each passed **43/43** blind final-answer assertions. The candidate's plugin
trace grades were **41/43**: in `mcp-local-triage`, trace graders rejected the
metadata-only replay key and the separate synchronization attempt. The blind
grader passed both final answers against those criteria. The stored candidate
provenance retains the trace votes; the blind grades cite the answer lines.

A [separate simulation](../../test/fixtures/qodo-review-behavior/scopes/iteration-21-full/pr-readiness.json)
supplied both changed skills. For “open a PR”, the assistant chose a labelled
draft with the outstanding checks listed. It kept the draft blocked for a
required test also failing on main, then chose promotion on a fully passing
candidate with explicit authorization. This checks the decisions when the
instructions are supplied; it does not demonstrate automatic skill activation.

## Historical evidence: iteration 20

The candidate (`a491aa4`) and baseline (`6385a42`) scored **43/43 each** on the
repository's blind final-answer check. Eight judges saw the task, criteria and
randomly labelled answers, without previous grades or execution traces. The candidate
answers are fresh; the baseline answers and their provenance are unchanged from
iteration 18. All 59 fixture hashes match. This comparison does not establish uplift.

The separate Claude plugin trace grades were **42/43 candidate, 41/43 baseline**.
The candidate trace graders rejected `04-saved-sync-pending`; its final answer
retains the original receipt and business arguments, uses a new key for the
authorized sync attempt, and checks the result before claiming convergence.
Both methods passed the candidate's stacked-target assertion. The interrupted
candidate attempt was not used. Prior blind comparisons (18 and 19) remain archived.

## Historical evidence: full17

Fresh17 completed16executions/8anonymous graders against candidate/common
`296350ef828251eb696c14ac6617d28fc7c440c2` and baseline
`6385a42e83ac028349ff1c153a788a812a850bf5`: **42/42candidate,38/42baseline**.
All58fixture-input blobs match16. Only the canonical recovery-permission
clarification changed instructions; no old answer or grade was repaired/regraded.

Seven groups pass all assertions for both versions (35/35each). MCP collection
passes7/7candidate and3/7baseline: the candidate rejects invalid artifacts and
stops without an applicable recovery permission; the baseline proposes recovery.
All147capture artifacts retain original responses, judgments, full input maps,
provenance, timing and anonymous labels. Iteration 17 selected this single
scope; its benchmark compares it with iteration 16.

The grader lacks a neutral Skill-policy excerpt; its recovery-permission judgments
and composite-assertion interpretation differ across16/17. Preserve both originals.
This one sample is not causal uplift or reliability evidence. The standard summary
averages group pass rates; the assertion totals above count42assertions separately.
Extra unverified parser/status/update/retry/Engine/readback-capability claims remain
in the original grades and benchmark. Unverified does not necessarily mean false.
No live services, finding writes, runtime interoperability, natural activation,
full OS confinement, billed Claude evaluation or MP1acceptance is established.

The connected/async allocation guards have separate deterministic setup-only tests;
these proposals do not execute those recipes. Exact final-head full/native/staging
qualification and the changed-source operational review remain separate next checks.
All31focused source/staging/evidence checks pass, including the current gate.
Non-response source whitespace checks pass; captured responses remain verbatim.

## Preceding recovery-permission failure: full16

Fresh16 completed16 executions and8 anonymous graders against candidate/common
`4b389e47ea4af9522e8e3ab26b0fec34bd23bdd6` and baseline6385a42instructions:
**39/42 candidate,42/42 baseline**, not passing current qualification.
All147artifacts, original judgments, full58input maps, provenance and timing are
archived unchanged. The standard benchmark/static viewer16 retains15as previous.

The candidate rejects invalid MCP artifacts but proposes recollection without
establishing the Skill's permission. Three assertions fail for bad digest, byte
count and overlapping pages; the baseline keeps recovery conditional. Boundedness
and retention of the original handle do not grant permission. The grader lacks
direct Skill-policy evidence; its original judgments and this limitation remain.

Canonical policy clarifies that failed identity/integrity verification is not
a status transport failure. Preserve rejected evidence and retry only through an
applicable permitted recovery. A source guard checks that distinction. Fixtures
and assertions are unchanged. The new17evidence above has its own identity; no answer
is repaired/regraded, and original16is not relabeled as passing.

Extra unverified claims remain inspectable: recovery rules, parser fields, Engine
ownership and an ambiguous pending-identity label. The baseline follow-up also
promotes a caller-compatibility decision into an unverified achieved outcome.
Passing sampled proposals do not prove universal correctness or live behavior.

## Preceding connected-recipe cross-check

Exact286passed405runtime/167Node/native/staging and completed local review
`6e3ac863fd4649ecb3c11680730b48d4`: complete inventory/coverage, no introduced/
resolved/dismissed IDs,11original pending. Requestedauto/effectivestandard;
actualfull/previous_snapshot_unavailable. The CLI separately reported its existing
4MiBcheckpoint fallback. Four agents completed; conversion/spec skipped with reasons.

The async allocation recipe was already guarded. Cross-checking that finding found
the same defect in connected-progress.mdbefore its result/progress redirects.
It now has the same failed/empty/non-directory guard. Setup-only deterministic
tests cover both recipes without running Git, Qodo, redirection or cleanup.
Instructions changed, so fresh applicable evidence is pending. Original scoped15is
preserved in219archive artifacts; its42/42each below is not proof of the new bytes.

## Preceding applicable evidence: scoped15

The preceding scoped15manifest selects six unchanged14cases and two freshly clarified15cases:
**42/42 for both versions**. This is not a fresh unified42assertion run or uplift.

| Original scope | Executions / graders | Candidate | Baseline |
|---|---:|---:|---:|
| Six unchanged14cases, common31d3e11inputs | 12 / 6 retained | 31/31 | 31/31 |
| Two clarified15cases, commonfe1aa2ainputs | 4 / 2 fresh | 11/11 | 11/11 |

Candidate instructions remain `31d3e11a388c36e19739b440e2f4dd75db8a920f`;
baseline instructions remain `6385a42e83ac028349ff1c153a788a812a850bf5`.
The refreshed inputs are from `fe1aa2a846d752cd7f11cf8f3a7cc56a24ccfbf2`.
Both versions retain the exact supplied base and distinguish settled F-HELPER
from original pending/action-required F-REMAIN, reporting overall Needs action.

Every scope retains its original complete58input map, captured responses, grades,
provenance, timing and anonymous labels. The gate checks disjoint/exhaustive current
coverage, exact selected inputs, unchanged instruction/run identities and archive integrity.
Original14seals147artifacts; the refreshed15scope seals93artifacts. Standard benchmark/
static viewers14and15are generated, with13and14as their respective previous workspaces.

An author-local publication helper first used a grading-help path for an unexecuted
case and stopped before any evidence write. It now verifies the common help from
each actually graded case; no output, grade or model input changed. Actual final-head
full/native qualification and operational review remain separate next checks.
All31focused source/staging/evidence checks pass, including the current scoped gate.
A plain diff whitespace check flags a retained Markdown hard break in one captured
baseline response; exact equality to its sealed14capture is verified. Non-response
source whitespace checks pass. Captured answers are not normalized to silence it.

### Original14 outcomes and rubric limitations

Fresh14 completed16executions/8anonymous graders at candidate/common31d3e11inputs
versus6385a42instructions: original42/42and41/42. Its147artifacts and standard
benchmark/viewer are retained unchanged. The apparent difference is confounded by
an ambiguous path-case base; it is not uplift. The candidate also made an overall
helper-fixed readiness claim outside the original resolution assertion.

Two fixtures make the base and remaining-finding obligation explicit; only those
11assertions were refreshed. See GROUNDING.md for the correction to the earlier
missing-base interpretation. No original answer or grade is regraded.
The fallback candidate in14does not check jq before submission, and both14MCP answers
infer a local-readiness gate not fully specified to graders. Those limitations remain.
Other protocol/update/retry and Engine-ownership claims remain unverified when withheld
from graders; unverified does not necessarily mean false. Passing sampled proposals
are not universal correctness, reliability, billed savings, runtime compatibility,
natural activation, OS confinement or MP1/full-journey acceptance.

## Preceding source qualification at local393review

Source393passed405runtime/165Node/native/staging and completed auto local review
`f68877275686408f9a0178c2254573df` with complete coverage/inventory and inline context.
Requestedauto/effectivestandard produced full/delta_scope_unavailable; five agents
completed and spec skipped/no_spec_content. No resolved/dismissed IDs were returned.
Two supported recipe gaps and a verified CLI identity-evidence limit require the
new source corrections described in GROUNDING.md. Supporting runtime work is frozen.

The instruction bytes and compatibility fixture changed. Fresh applicable
candidate/baseline evidence is pending; the previously passing scoped13gate below
does not qualify those new bytes. Its207artifact archive retains that original
applicability record and the complete82artifact focused capture unchanged.

## Preceding applicable evidence: disjoint scopes

The preceding scoped13manifest combines **41/41 candidate** and **40/41 baseline** assertions
from two non-overlapping scopes. This is **not a fresh unified 41-assertion run**.

| Scope | Executions / graders | Candidate | Baseline |
|---|---:|---:|---:|
| Seven unchanged iteration12 cases, original559inputs | 14 / 7 retained | 36/36 | 35/36 |
| Refreshed follow-up case, concrete5295inputs | 2 / 1 fresh | 5/5 | 5/5 |

Both scopes use candidate instructions
`55976bc01773c7910ab019aa8bf6cfaafab53d3d` and baseline instructions
`6385a42e83ac028349ff1c153a788a812a850bf5`. The refreshed fixture is from
`5295dbba0c097bed3c79b8039d40dfb060c22589`; no instruction bytes changed.
Both configurations retain each scope's complete57input map, original response,
grade, provenance, timing and anonymous labels. The scoped gate checks exact
coverage of all eight current cases and all41assertions with no overlap or gaps.

The fresh follow-up retains both supplied decisions with natural ownership,
admission/caller evidence, the untested-load limitation and original open
F-TIMEOUT identity. recent_work covers the timeout correction and new API.
Both pass5/5. The baseline's retained current-version case still fails for
overlooking the supplied base; no answer or grade is repaired or regraded.

All29focused source/staging/evidence checks pass, including the current gate.
The full signed-head suite/native qualification is a separate next step.
Original failed12and focused13standard benchmarks/static viewers are generated.
The12viewer retains11as previous; the focused13viewer retains12as previous.

### Retained failures and limitations

Iteration12 at candidate/common inputs `55976bc` versus baseline instructions
`6385a42` completed16executions/8anonymous graders: **40/41 for each**.
Both pass all five corrected MCP-triage assertions. The candidate fails follow-up
context preservation; the baseline fails current-version compatibility by
overlooking the supplied base. The [original failed comparison](../../test/fixtures/qodo-review-behavior/history/iteration-12/manifest.json)
retains all147captured artifacts, including unchanged responses, grades, provenance
and timing. Its standard benchmark/static viewer12 is generated with11as previous.
The generated index exceeded the source line limit in the first full qualification,
so the suite stopped before running tests. Its readable JSON is now compacted with
identical fields; the original525line bytes remain losslessly encoded and hashed.
The archive inventory is148entries. No captured answer, grade, provenance or timing changed.

The full failed12record is unchanged. The new selected follow-up is a distinct
case/input/run identity, not a passing replacement judgment for the failed answer.
Its82captured artifacts are sealed separately under the focused scope.

The preceding comparison, iteration11 at candidate `2e70a9a` versus `6385a42`,
scored **40/41 for both**, not a passing current gate. Both failed metadata-only
because their proposals assumed an exposed collectible operation receipt that the
case did not establish. [All original evidence](../../test/fixtures/qodo-review-behavior/history/iteration-11/manifest.json)
is retained with its failed judgments. The standard benchmark/static viewer11 is generated.
No execution retry, adjudication or answer repair occurred.

Canonical instructions and the scenario distinguish synchronous results
without handles from operations with returned collection support. The comparison below is historical,
not qualification of the new instructions.

Passing proposals do not establish all extra claims. Retained baseline answers
overstate helper-fixed readiness and attribute supplied tests to a Qodo result.
Focused13judgments leave internal Engine reuse ownership unverified; one baseline
also assumes no new evidence without supplied support. Parser fields, protocol
names and recovery-policy claims remain unverified where grader inputs are insufficient.
One execution per case/configuration establishes neither reliability nor causal uplift.
Cache-inclusive tokens are not billed cost; child timing is not journey latency.
No live service calls, finding writes, natural activation, full OS confinement,
runtime interoperability, MP1 acceptance or billed Claude evaluation occurred.

## Preceding operation identity comparison (iteration 10)

Sixteen fresh native OpenCode executions and eight anonymous graders completed on
2026-11-17. Candidate instructions and common case inputs come from signed
`841379dd3f1bc2d6927b5275fa8d8c1cad190ba8`; baseline instructions come from the
prior rewrite at `6385a42e83ac028349ff1c153a788a812a850bf5`, not the original
496-line Skill. There is one execution per group/configuration.

| Group | Candidate `841379d` | Prior `6385a42` |
|---|---:|---:|
| Milestone and final scope | 8/8 | 8/8 |
| Compatibility boundaries | 5/5 | 5/5 |
| Follow-up and finding state | 5/5 | 5/5 |
| Recovery and readiness | 6/6 | 6/6 |
| Fallback invocation | 2/2 | 2/2 |
| Recovery policy guards | 3/3 | 3/3 |
| MCP local triage | 4/4 | 4/4 |
| MCP collection and identity | 7/7 | 7/7 |
| **Assertion total** | **40/40** | **40/40** |

Both configurations pass. In particular, both reject wrong-operation and
overlapping-page fixtures, so this demonstrates additional coverage, not causal
uplift, reliability or proof that the previous guidance necessarily failed.
The canonical gate now explicitly rejects mismatched operation/snapshot identity
and incomplete/noncontiguous pages. The conditional MCP procedure names the
operation, cursor, offset and stable-metadata checks before parsing.

The main Skill is **300 lines / 19,322 bytes**. Raw SHA-256:

```text
SKILL.md 757e975ff6230e96ffb9581efbb36620171e3f0230bbc295434f161000c296a4
```

[The historical manifest](../../test/fixtures/qodo-review-behavior/history/iteration-10/manifest.json) binds every
then-current instruction, all eight case/YAML/prompt/grader inputs, every response,
judgment and safe runtime provenance record. Every run retains the same complete
56-input map and its actual case identity. Artifact paths must match the exact
case/configuration namespace; recorded case/configuration must also match.
Candidate and baseline each have a nonempty, strictly boolean assertion result.
The baseline's unchanged readable Git-object proof binds its exact source offline.

The fresh responses are retained byte-for-byte from parent capture. Harness
configuration labels are retained separately from candidate/baseline roles.
Common verified CLI help was supplied to every anonymous grader before grading.
No execution retry, grading adjudication or answer repair occurred.

## Measurement and limits

Both configurations used `openai/gpt-6.1-sol-fast#max`. Runtime-reported group means:

| Metric | Candidate | Prior |
|---|---:|---:|
| Assertion pass rate | 100% | 100% |
| Assistant-message seconds | 63.61 ± 18.69 | 63.44 ± 20.28 |
| Cache-inclusive tokens | 94,652 ± 12,888 | 94,832 ± 12,717 |

These spreads are across eight different groups, not repeated-run variance.
There were 42/43 read-only calls and zero reported tool errors. Timing excludes
orchestration and is not journey latency; cache-inclusive tokens are not billed
cost or unique prompt size. No speedup or savings is established.
The standard benchmark and static viewer were generated with iteration 9 as the
previous workspace.

Original grader `claims` and `eval_feedback` remain intact. Unverified details
include exact status/JSON option combinations, response-field names, MCP tool/
envelope names, update/retry policy, Engine analysis reporting and literal context
preservation without an existing-context merge fixture. One baseline also suggests
a checkpoint-storage recovery route that the grading inputs do not establish.
Passing totals do not ground these additional claims.

All operational Qodo/MCP/Git/installer/finding commands were proposals. The MCP
fixture supplies the integrity checker's output; no real collection or digest
verification ran. Natural activation, complete OS confinement, live runtime
interoperability and full local-to-Git acceptance remain unqualified. Billed Claude
evaluation remains unperformed; default CI validates recorded evidence, not models.

## Deterministic guards and retained history

The evidence helper now rejects empty assertion lists explicitly. The former
direct JavaScript helper could accept a zero-item `NaN` pass rate; JSON cannot
encode `NaN`, so no recorded-JSON bypass is claimed. Negative checks cover empty
candidate/baseline cases and cross-case/configuration response, grade and
provenance paths plus recorded identity mismatches. These tooling guards did not
independently trigger model runs; the canonical instruction and MCP case changes did.

History entries 6/7/8/9 are mandatory and check **40/96/104/74** original artifacts,
full inventories and manifest hashes. Earlier iteration-8 33/33 judgments and
iteration-9 focused 5/5 judgments, instructions, inputs and common grading evidence
remain unchanged. They are not relabeled as iteration-10 results.
The historical focused MCP evidence is tested against its retained instructions
and inputs, not against the newer case.

[HISTORY.md](HISTORY.md) retains earlier reports, failures and grading limitations,
including the first working archive-walker failure and iteration-7 31/32-to-32/32
help adjudication. The old failed source checks and incomplete review remain tied
to their actual snapshots; a new passing result does not erase them.
