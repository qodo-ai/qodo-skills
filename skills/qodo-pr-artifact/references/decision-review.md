# Decision review

Would someone responsible for the outcome reasonably reconsider this choice if
they understood its consequences? Flag it even if the code works as written.
This is the originating agent's assessment. A second pass is not an independent review.

## 1. Find choices

Trace the request, corrections and explicitly accepted recommendations to the
reviewed diff. Start with what a person could do before and after. Look where
the task left room for judgment: defaults, limits, permissions, failure behavior,
new dependencies, or work the implementation leaves out. These are prompts,
not a checklist. Look beyond the named categories.

Use the current session and authorized evidence to distinguish who chose what.
Approval of a goal is not approval of every implementation detail. A changed line
can prove a limit exists, but cannot establish who asked for it. Do not publish
private reasoning, transcripts or tool output. Summarize PR-safe evidence only.

## 2. Challenge the choices

Take the perspective of the person who bears the cost. What could surprise them
on a slow connection, after a restart, at ten times the load, or next year?
Which behavior might drift? Who inherits the default or loses an option? How
hard is it to reverse? Could a simpler alternative avoid the trade-off?
Look for counterevidence, including tests, existing constraints and later fixes.

For each material choice, describe a concrete scenario. Separate observed behavior,
measured results and projections. For example, six sequential requests are a count,
not evidence of six seconds of latency or a higher bill. State what remains unknown.
Mark historical effects corrected later as such. Do not turn them into open defects.

## 3. Write the story

Use the live schema. Send material decisions in descending order of consequence.
`needs_human_judgment` means the reviewer should weigh a real unresolved trade-off.
`worth_knowing` explains a material consequence without requesting a new decision.
Overview highlights up to three and expands to show the rest. Omit routine choices. Send `[]`
when the assessment found none. Omit the field if you could not assess the change;
report the gap. Never fill a quota.

Use `user_requested` for an explicit requirement, `user_approved_recommendation`
for an agent proposal the user specifically accepted, `agent_initiated` for an
agent choice supported by the session, and `unknown` otherwise. Describe `impact`
in your own words. Give a concise evidenced `rationale` or say it is unknown.
State assumptions, confidence (`low`, `medium`, `high`) and the decision a human
can answer. Use an added line at the reviewed head for `evidence`. The managed
story shares a six-file anchor budget across intents, risks and decisions.
If an important omission has no valid anchor, describe the gap separately;
never invent a location. `intent_number` is optional, starting at 1 in the final
intents list. Include `comparison` only when both sides are supported.

Example decision for a change that adds a single-page limit:

```json
{
  "title": "Large changes lose the preview",
  "attention": "needs_human_judgment",
  "origin": "unknown",
  "impact": "Review coverage for large migrations",
  "choice": "Require the full file list in a single page of 100 files.",
  "rationale": "The reason is undocumented. This avoids showing a partial map.",
  "consequences": "A 101-file change gets no preview even with a complete review.",
  "alternatives": "Fetch more pages, or clearly label a partial map.",
  "assumptions": "The service returns one entry per changed file.",
  "confidence": "high",
  "question": "Should large migrations get a partial map or wait for all pages?",
  "intent_number": 1,
  "evidence": { "path": "src/report.ts", "line": 87 }
}
```

If the live schema lacks `decisions`, omit it. Where supported, use a `decision`
panel with `label`, `before` and `after`, backed by an anchored intent. Explain
the trade-off in the handoff. If neither representation is supported, keep the
decision in the handoff only. If publication needs a different payload, preview
again and obtain fresh approval. Never downgrade after an authorization failure.
