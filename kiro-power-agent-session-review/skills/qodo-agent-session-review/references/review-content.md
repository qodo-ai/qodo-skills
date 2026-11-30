# Evidence-backed review content

Start with [story and behavior](story-and-behavior.md), then read
[decisions, risk and contracts](decisions-risk-contracts.md) for consequential choices or seams.
The goal is a review the human can reason through: user/caller outcome, changed promises, evidence,
compatibility and decisions. Keep detail one level below the opening story.

[example-enrich.json](example-enrich.json) is a complete small payload for the synthetic
`demo/repo#1` fixture: `src/demo.py` changes `return 1` to `return 2` on line 2. It shows a brief,
explicit flow skip, reviewer question, guided code layer, decision, quality gap and behavior diff.
It deliberately leaves caller compatibility unknown. Replace every identity, path/range and claim
with the actual collected evidence before using this shape on a real PR.

Write the adapted UTF-8 JSON outside installed resources, then run:

```sh
<session-review> enrich /chosen/enrich.json --session <id>
<session-review> plan --session <id>
```

Read every returned warning. Repair invalid refs and unsupported claims; preserve genuine evidence
or coverage gaps. Enrichment warnings are not an excuse to rewrite collected source data. The
bundled engine validates the example in the package tests, including reapplication on refresh.
Read a specific bundled validator only for an additional conditional field the guides do not cover.

## Main enrichment

- `story`: the work package's shared story, with an opening notice, brief, flow, journey, scope
  against spec, PR responsibilities, seams and explicit decisions. Choose only useful beats.
  Each beat needs its supported kind/id/title and source-backed content; see story.py.
- `context.sources`: actual sources read, with URL/title/kind/summary/PRs. Keep unavailable sources
  explicit. Prefer Qodo summaries, tickets and specs; label behavior inferred from changed code.
- `prs`: keyed by the collected PR key, chapters, summary/risk, guided layers with changed ranges,
  attention decisions with reasons, and stances keyed by the exact finding IDs. A stance is
  agree/partial/disagree with why; preserve severity/category and distinguish your additions.
- `behavior`: headline, capabilities, and files containing hunks of behavior lines. Each changed
  line has `k` (+, -, ~), kind/text and `ev` ranges (`side`, `from`, `to`) that overlap real changed
  lines. Context lines use a space. Cite the implementation/test that supports each claim.
- `decisions`: code choices against the stated plan, known owner/rationale, evidence and choices
  the reviewer must make. Do not fabricate a prior decision to justify the implementation.

Review source changes, their callers and failure paths before recommending a finding disposition.
Explain practical impact, your assessment and the proposed action. A local stance is not a stored
Qodo dismissal. Completion requires current head, completed review status and review_complete=true;
comments or stale reviewed commits cannot establish it. Cover unknown tests/quality and review
coverage honestly; don't lower attention merely to hit a percentage target.

## Widget content and walkthrough

The review and its export are the Work Package page; the older review styles were removed, and
`--style` with an old style's name opens Work Package. Keep the default Work Package layout for
product reviews and exports. A Layout Marketplace layout (Verdict, Focus and the rest) shows only
some widgets and leaves out evidence such as Product assets and Product summary, so validate what
it displays, including readiness labels, before using one for a product review.
Work Package uses story and behavior; risk needs scenario factors and rollback evidence,
while decisions needs plan-alignment content. `gaps` lists every widget still empty; fill each
one. Evidence you can't reach stays a visible gap inside the content, not an empty widget.
The ordinary review UI works without personal code-review-master or qodo-findings-triage skills.

The Execution paths and Code changes pages take a builder.json; write one for every review. Supply `files` for changed
files with `pr`, `path`, one-line `purpose`, and `methods` with name/qual/kind, purpose,
start/end (new lines), ostart/oend (old lines where applicable), and change. Include `flows`
with title, trigger `{kind,label}`, ordered steps (`pr`, `repo`, `path`, `name`, depth, line,
via and state changes where relevant) and outcome `{label}`. Kinds for triggers are user/api/
webhook/cron/cli/event/queue/deploy. Boundaries explain cross-service calls. Mark unknown calls
as existing/uncertain; never claim a method changed without matching diff evidence.

Validate before attaching:
`<session-review> walkthrough --session ID --builder /path/builder.json --check`, then omit `--check`.
Warnings about absent changed files, methods or state changes are gaps to resolve or disclose.

The Findings review page takes `--triage-dir DIR`; build it for every PR: for each PR number N,
`findings-N.json` is the complete raw Qodo findings envelope; `triage-N.json` includes
`pr.repo` and findings with IDs and local verdict (fix/skip/call), reasoning and proposed change
size where known; `triage-N.html` is the locally authored page. Keep original finding IDs,
review identity and open/closed status. HTML must faithfully present those inputs. Validate
with walkthrough --check. A PR with no Qodo findings still gets its files, saying so.
For same-number PRs in different repos use separate staging/validation rather than overwriting
one PR's triage files. No external personal renderer is required or automatically installed.
