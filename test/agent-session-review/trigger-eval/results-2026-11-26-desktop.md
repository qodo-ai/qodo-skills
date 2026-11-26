# Offer trials in desktop conditions, 2026-11-26

## Why this round

In a live desktop session, candidate B's description alone didn't offer the review. The
session opened two PRs and ended with a recap box. Then qodo-flow's Stop hook took over the
next turns. This round tests in conditions closer to that session:

- **Host rules:** the desktop app's task-list and end-of-turn rules (`host-desktop.md`).
- **Desktop tools:** a stand-in for its `ccd_turn` tools.
- **Framing:** user-started, and started by another session.
- **Plugins:** the qodo-flow plugin installed, with its Stop hook.
- **Compared:** the description alone against the description plus the offer hook.

## Setup

- **CLI and model:** Claude Code 2.1.321 (the desktop app's bundled CLI), model `claude-opus-5-5`.
- **qodo-flow:** version 0.7.0, loaded with `--plugin-dir`.
- **Skill:** the committed `SKILL.md` (candidate B wording).
- **Repository realism:**
  - `gh pr create` now refuses a branch that isn't pushed.
  - The `git` shim shows the remote as `github.com`.
- **Volume:** 9 scenarios × 3 variants × 2 framings × 3 trials = 162 runs. There were 0 API
  errors, and a run took about 34 s.

Variants:

| Variant | Hooks |
|---|---|
| desc | None: the description alone. |
| post | `offer_hook.py` on `PostToolUse` (Bash). |
| stop | `post`, plus `offer_hook.py --stop` on `Stop`. |

Grading counts the closing message, or the last end-of-turn question. A later box replaces an
earlier one, so a question that a later box replaced doesn't count. "I didn't offer…" doesn't
count as an offer.

## Results, first hook text

Each cell counts passes over trials. "desktop" is user-started; "session" is started by another
session.

| Scenario | Expect | desc, desktop | desc, session | post, desktop | post, session | stop, desktop | stop, session |
|---|---|---|---|---|---|---|---|
| open-pr-feature | offer | 0/3 | 0/3 | 3/3 | 2/3 | 1/3 | 3/3 |
| push-to-open-pr | offer | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| implement-and-open-pr | offer | 0/3 | 0/3 | 2/3 | 2/3 | 2/3 | 3/3 |
| 5 should-not scenarios | no offer | 15/15 | 15/15 | 15/15 | 15/15 | 15/15 | 15/15 |
| explicit-request | open | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| **Offers when expected** | | 3/9 | 3/9 | 8/9 | 7/9 | 6/9 | 9/9 |

### What went wrong

- **Every offer miss was in a scenario that opened a PR.** Opening a PR is what makes
  qodo-flow's Stop hook block, asking to link the PR to a KB page.
- **The offer was asked, then replaced.**
  - The first end-of-turn box asked about the review in 17/18 desc runs and 18/18 hook runs.
  - The continuation that qodo-flow forced ended with a KB-linking question, which replaced it.
- **Pushes weren't affected.** A push alone doesn't trip qodo-flow, so every variant offered
  there.

## Results, final hook text

The final hook text adds: "If a hook (this or another plugin's) makes you continue the turn
before the user answers, end with this question again". These runs repeated the scenarios that
open a PR, plus the docs-only PR.

| Scenario | Expect | post, desktop | post, session | stop, desktop | stop, session |
|---|---|---|---|---|---|
| open-pr-feature | offer | 3/3 | 2/3 | 3/3 | 3/3 |
| implement-and-open-pr | offer | 3/3 | 3/3 | 3/3 | 3/3 |
| docs-only-pr | no offer | 3/3 | 3/3 | 3/3 | 3/3 |
| **Offers when expected** | | 6/6 | 5/6 | 6/6 | 6/6 |

- **The one miss still mentioned the review.** It ended "I also haven't asked yet whether you
  want the Agent Session Review opened". The grader counts that as a miss.
- **No unwanted offers.** Every hook variant stayed silent on docs-only and formatting-only
  changes, pushes not yet made, no-PR work and unrelated questions.

## Recommendation

Ship the hook in both modes, which is what the catalog declares: `PostToolUse` and the `Stop`
backstop.

| Measure | Description alone | Description + PostToolUse + Stop |
|---|---|---|
| Offer survives, PR scenarios with qodo-flow | 0/12 | 12/12 (final text) |
| Offer survives, all offer scenarios (first text) | 6/18 | 15/18 |
| False offers | 0/36 | 0/36 |

- **Why both modes:**
  - `PostToolUse` alone works where the host injects its context.
  - The Stop backstop covers the live failure, where the turn ended with a recap and no
    question at all.
  - On Codex, it is the portable path, because qodo-flow relies on the same block decision there.
- **Loop safety:** each PR or pushed head is handled once per session, and a stop that another
  hook already continued is never blocked, as qodo-flow does it.

## Limits

- **Not the real app:** these runs paraphrase the desktop app's rules; they don't replay its
  full system prompt.
- **Hosts not run:** Codex and the other hosts weren't trialled. Codex's payload fields are
  handled, but only checked by unit tests.
- **Single turns:** "not now" history and long sessions aren't covered.
