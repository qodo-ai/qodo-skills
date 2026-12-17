# Decision and risk examples

The first change adds a single-page limit. Its author did not record a reason.
Here is the human goal at position 1, followed by the implementation choice.

```json
{
  "intent": "Preview the entire PR",
  "origin": "user_requested",
  "source": "Review ticket · full diff coverage",
  "implementation": "Preview stops when the change exceeds one page.",
  "status": "partial",
  "evidence": { "path": "src/report.ts", "line": 87 }
}
```

```json
{
  "title": "Large changes lose the preview",
  "attention": "needs_human_judgment",
  "origin": "unknown",
  "impact": "Review coverage for large migrations",
  "choice": "Require the full file list in a single page of 100 files.",
  "rationale": "Unknown.",
  "consequences": "A 101-file change gets no preview even with a complete review.",
  "alternatives": "Fetch more pages, or clearly label a partial map.",
  "assumptions": "The service returns one entry per changed file.",
  "confidence": "high",
  "question": "Should large migrations get a partial map or wait for all pages?",
  "intent_number": 1,
  "evidence": { "path": "src/report.ts", "line": 87 }
}
```

In a different PR, the first decision stores a retry key in memory.
Here is the resulting risk:

```json
{
  "scenario": "A customer could be charged twice after restarting checkout",
  "why": "Restarting loses the key before a timed-out order is retried.",
  "damage": "high", "radius": "small", "complexity": "medium",
  "evidence": { "path": "src/orders.ts", "line": 42 },
  "overview": {
    "action": "Test a restart after payment but before the response arrives.",
    "mitigation": "Retries in the same session reuse the order key.",
    "verification_gap": "Server deduplication after restart is unverified.",
    "decision_number": 1
  }
}
```
