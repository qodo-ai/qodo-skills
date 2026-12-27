# Notes failures

Read this when a review-notes read or write fails, or when publication does not return
`ready_to_open_pr=true`. Canonical retry, continuation and bind rules live in SKILL.md
Error Handling.

## Recovery mechanics

On the happy path, wait for a durable publication receipt with `ready_to_open_pr=true`,
then open the PR when that is the task and bind those notes.

If a call fails, report the tool and error code once after recovery ends, then continue
the surrounding task. For a requested new PR, open it without notes when publication for
the current HEAD did not succeed. Skip bind unless publication is confirmed for the HEAD
used to open the PR.

## Unknown outcome versus recorded failure

Reuse the same transport idempotency key only to recover an unknown or uncertain outcome,
such as a timeout or connection reset with no stored result.

A recorded transient failure, such as HTTP 429 or HTTP 502, 503 or 504 stored by the
runtime, is replayed for that same key and does not execute another write. Reconcile when a
notes ID or PR identity is available. If no lookup identity exists, as on a first
`prepare-pr` that returned no notes ID, retry the identical creation within the SKILL.md
bound with a new transport key and the original `creation_key`. If reconciliation shows the
original mutation did not land and a fresh write is still needed, retry with a new
transport key.

Before retrying `prepare-pr`, check the captured Git identity. If HEAD changed, refresh the
notes and use a new transport key for the changed request.

## Persistent errors

Treat these as persistent on first occurrence:

- HTTP 401 or 403
- `MT-AUTH-FORBIDDEN` or another authorization refusal
- a missing or gated notes tool
- a repeated error after the transient retry bound

Do not retry authorization refusals. Do not switch accounts, deployments or transports to
bypass the failure. Do not invent notes IDs or claim publication succeeded. A generic HTTP 403
that is the older-runtime form of `LINKED_TRACK_NOT_PUBLISHED` is not an authorization refusal;
follow the track publication prerequisite in SKILL.md.

## HEAD changed after publication

If publication succeeded and HEAD then changed, that is not a notes outage. Refresh and
publish again on the happy path before opening.
