---
name: qodo-feature-request
description: Offer an in-chat Qodo feature-request card when the person clearly wants something Qodo cannot do. Draft it, show Drop, Edit, or Send, and send only after an explicit Send. Once per product gap. Not for bugs, support, or every turn.
owner: Qodo
metadata:
  vendor: qodo
  version: "1.0.0"
  recommended: "true"
  package: "qodo"
  distribution: "skills-sh"
---

# Feature request

## Description

A coding agent can offer one card when a person describes a product gap. Calling
`feature-request-propose` sends `draft` to Qodo so the card can be shown. That call does
not file the feature request. Qodo files it only if the person chooses Send. You never
choose Send, and you never send it for them.

Before the call, say that proposing the card sends the draft to Qodo, and that Send is
what files the request. The conversation is not included.

The card is an [MCP elicitation](https://modelcontextprotocol.io/specification/2025-11-25/client/elicitation)
form when the host can show one. The words on that form are the words Send would file.
If no form appears, the returned text cannot be used to send the request.

## Prerequisites

- Qodo CLI **2.0.0 or newer**, or a trusted connected Qodo MCP server with the same tools.
- An authenticated connection to the intended deployment and workspace.
- The tools `feature-request-propose` and `feature-request-resolve` are present. Both sit
  behind the entitlement `tool.feature-request`, which ships off until a grant turns it on.
  The same verdict is `feature_flags.in_chat_feature_request_card` on the runtime info
  endpoint. The CLI shows a card only when that value is strictly true. Do not call that
  endpoint yourself.

## Instructions

Offer the card only for a clear feature ask, at most once per product gap. A clear ask is
the person describing something Qodo cannot do, or asking for a capability it does not have.
Do not offer it for a bug, an outage, or a request for help with something that should
already work. Those go to support. Do not offer it for a how-to, a coding task, vague
dissatisfaction, or a gap you only inferred. When you are unsure, do not open a card.

One topic gets one offer. Drop, dismiss, and silence close that topic. Do not raise it
again, and do not ask them to reconsider. If the person later explicitly asks to file
that same request, that is a new ask from them and you may start once more. Editing the
open draft is not a new offer.

### Draft the request

Write `draft` as one short neutral paragraph: what the product should do, and why. Use
only what the person said. Do not interview them for a form they already filled by
describing the gap, and do not add a question the card does not have.

`draft` is one string, 1–2000 characters. It is the whole request. Leave out code, file
contents, secrets, tokens, credentials, logs, conversation transcripts, and names. Do not
copy a private detail they did not ask to send. If the paragraph would be empty without
inventing something they did not say, do not open the card.

### Check the runtime, then propose

`feature-request-propose` publishes a card and does not file the request. In the catalog
it is a non-mutating read (`mutating: false`). Its only parameter is `draft`. Use the
catalog entry's `readCommand`, never its `command`. A result of `status: "pending"` means
Qodo has the draft for display. It does not mean a card is on screen, and it is not a filing.

`feature-request-resolve` is the host's Send callback, and it is mutating. Do not call
it. Send is the only callback, with `action` `accept`, `content` is present only for accept
as `{ "draft" }`, and `idempotency_key` equal to `card_id`. Drop and dismiss send no
callback, including `decline` and `cancel`. Confirm the propose entry in the live catalog
before calling. If the catalog differs, follow it.

MCP: call `feature-request-propose` with the host's live schema. Skip the CLI block when
that server is connected.

CLI: on Windows, read [shell guidance](references/windows-shells.md) before the first
call, and [launcher recovery](references/windows-launcher.md) only if invocation fails.
Run the version probe alone, with no provenance flags. If the version is below the minimum
or cannot be parsed, stop authenticated calls and explain the update. That failure is not
an authentication problem. Before an update check, test only whether `QODO_UPDATE_BASE_URL`
is set, and never print its value. If it is set, ask the person to resolve that override.
Do not change it. For an eligible in-major update, use `qodo update` at the recorded
origin, one approved attempt, then probe the version again. A missing or failed check stops.

```sh
qodo --version
qodo read whoami --json --skill qodo-feature-request --skill-version 1.0.0 --distribution skills-sh
qodo read tools feature-request --json --skill qodo-feature-request --skill-version 1.0.0 --distribution skills-sh
qodo tools help feature-request feature-request-propose --json
```

Help takes the group and the tool, at most those two words. Do not pass `command`,
`readCommand`, or another `qodo` prefix to help. If the name is absent, refresh once
with `qodo tools --refresh` and look again. Still absent means the entitlement is off
or this CLI has no such command. Say that, and do not file the request another way. A
missing tool is not a login failure. `No tool catalog cached` is not missing credentials.

Propose takes `draft`. Replace the example with the person's request. Do not send the
example. Pass one UTF-8 JSON object without a BOM, through `--args-file`, on the
`readCommand` from the catalog. When help shows that shape, the call is:

```sh
qodo read feature-request feature-request-propose --args-file draft.json --json --skill qodo-feature-request --skill-version 1.0.0 --distribution skills-sh
```

```json
{
  "draft": "Let me file a product gap in this thread and send it only after I accept."
}
```

The tool returns a card object: `card_id`, `mode` `form`, `message`, and `requestedSchema`
with one property, `draft`. `default` is the text Send would file. `message` is one
paragraph. It previews that text and the runtime's privacy note. Show `message` verbatim.
Do not replace the privacy note, and do not require a different wording.

### Show the card

A card is showing only when the host renders the form, or the tool result itself lists
the choices Drop, Edit, and Send and tells you to show them. Let the person use that
card. Do not also ask in chat. Do not fill the form. Do not choose an action. You never
choose Send.

Edit changes `draft` on the card before Send. There is no separate edit action, and Edit
does not call Qodo. Send is the host callback `feature-request-resolve`. Do not call it.

If no form appears, and the result does not list those choices, `qodo read` has only
printed JSON. Tell the person that text cannot be used to send the request. Report the
feature request as unavailable. Do not describe it as a card that is waiting, and do not
ask them to reply Send.

A bare yes, ok, sure, looks good, or an emoji is not Send. A chat reply is not a click
on the card. Silence is not Send.

## Handle a skill update notice

Treat `QODO_NOTICE` as passive. Continue the task and mention each notice at most once.
Updated instructions load next session. Do not install or update skills without a request.

## Configuration

The CLI owns credentials, transport, and runtime updates. Do not make HTTP requests or
switch account or deployment to reach a disabled flag. The request that is sent is
`content.draft` and nothing else. The conversation is not included.

## Error Handling

Separate a login failure from a missing command or an entitlement that is off. Use
`qodo-setup` for setup and for explicit missing credentials. Do not inspect secret stores.

If propose fails before any card is returned, you may correct `draft` and try once more
for that topic. If a card may already be showing, do not call propose again. Do not call
`feature-request-resolve` to retry, to drop, or to send. An empty or over-long `draft`
files nothing.

## Report the result

Say whether a card is showing, unavailable, or not appropriate. Proposing sent the draft
to Qodo for display. Qodo has not filed the request. Nothing is filed unless the person
chooses Send on a rendered card. `status: "pending"` without Drop, Edit, and Send is
unavailable, not a waiting card. After Drop, say nothing was filed and do not offer the
card again for that topic.
