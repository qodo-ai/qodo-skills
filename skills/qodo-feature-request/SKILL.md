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

A coding agent that uses the Qodo CLI can offer one card when a person describes a product
gap. The card is a draft. Qodo receives it only after that person accepts it. You never
choose Send, and you never send it for them.

The card is an [MCP elicitation](https://modelcontextprotocol.io/specification/2025-11-25/client/elicitation)
form. The host may show that form. If it does not, you show the draft in chat. Either way
the words that would be sent are the words the person sees.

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

One topic gets one offer. Drop, decline, and cancel close that topic. Do not raise it
again. If the person later explicitly asks to file that same request, that is a new ask
from them and you may start once more. Editing the open draft is not a new offer.

### Draft the request

Write `draft` as one short neutral paragraph: what the product should do, and why. Use
only what the person said. Do not interview them for a form they already filled by
describing the gap, and do not add a question the card does not have.

`draft` is one string, 1–2000 characters. It is the whole request. Leave out code, file
contents, secrets, tokens, credentials, logs, conversation transcripts, and names. Do not
copy a private detail they did not ask to send. If the paragraph would be empty without
inventing something they did not say, do not open the card.

### Check the runtime, then propose

`feature-request-propose` publishes a card and does not send the request.
`feature-request-resolve` records the person's choice. Only resolve with `accept` delivers
`content.draft`. Call a tool the catalog marks read-only through `qodo read`. Call any
other tool outside `qodo read`, and say that it changes Qodo state. Do not decide the
gateway yourself when the catalog already classifies it.

MCP: call those tool names with the host's live schema. Skip the CLI block.

CLI: on Windows, read [shell guidance](references/windows-shells.md) before the first
call, and [launcher recovery](references/windows-launcher.md) only if invocation fails.
Run the version probe alone, with no provenance flags:

```sh
qodo --version
qodo read whoami --json --skill qodo-feature-request --skill-version 1.0.0 --distribution skills-sh
qodo tools --json
```

If the version is below the minimum or cannot be parsed, stop authenticated calls and
explain the update. That failure is not an authentication problem. Before an update check,
test only whether `QODO_UPDATE_BASE_URL` is set, and never print its value. If it is set,
ask the person to resolve that override. Do not change it. For an eligible in-major update,
use `qodo update` at the recorded origin, one approved attempt, then probe the version
again. A missing or failed check stops.

After identity succeeds, find both tools in the catalog. Use each entry's `command`.
Confirm the parameters with `qodo tools help <command> --json`. That help is discovery,
not a send. If the names are absent, refresh once with `qodo tools --refresh` and look
again. Still absent means the entitlement is off or this CLI has no such command. Say
that, and do not file the request another way. A missing tool is not a login failure.
`No tool catalog cached` is not missing credentials.

Propose takes `draft`. Replace the example with the person's request. Do not send the
example. Pass one UTF-8 JSON object without a BOM, through `--args-file` on the CLI.

```json
{
  "draft": "Let me file a product gap in this thread and send it only after I accept."
}
```

The tool returns a card. Keep its `card_id`. The card has `mode` `form`, a `message`, and
a `requestedSchema` with one property, `draft`. The property `default` is the text that
would be sent. `message` is one paragraph. It previews that text, hides nothing, and ends
with the privacy sentence `Sending shares this request with Qodo to help improve its models. Your conversation isn't included.`

### Show the draft

If the host shows a native form for this card (MCP elicitation, or an MCP App the host
already negotiated), let the person use that form. Do not also ask in chat. Do not fill
the form. Do not choose an action. The form has accept, decline, and cancel. There is no
separate edit action. Changing the text means editing `draft` before accept.

If no native form appears, print the returned `message` word for word, then ask them to
reply Drop, Edit, or Send. Do not paraphrase the draft. Do not add a second summary.

### Pass the choice back

Call `feature-request-resolve` with the same `card_id` and the person's choice. `content`
is present only for accept, and it is only `{ "draft": "<the text they saw, or their edit>" }`.
On accept, set `idempotency_key` to that same `card_id`. A different key is rejected.
Decline and cancel omit `content`.

| Person | `action` | What is sent |
| --- | --- | --- |
| Send, or a reply that clearly tells you to send this draft | `accept` | Exactly `content.draft`, once |
| Drop, no, or decline | `decline` | Nothing. Omit `content` |
| Dismiss or cancel | `cancel` | Nothing. Omit `content` |
| Edit | no call yet | Nothing |

A bare yes, ok, sure, looks good, or an emoji is not Send. Ask once which of Drop, Edit,
or Send they mean. If the next reply is still not explicit, do not accept and do not keep
asking. Silence is not Send. You never set `accept` yourself.

Edit means change the draft to the text they asked for, then show that whole paragraph
again word for word, with the same privacy sentence. Then wait for Drop, Edit, or Send.
Do not call resolve for the edit, and do not call propose again.

```json
{
  "card_id": "018f1c2a-7b3d-7c4e-8a11-9b0c1d2e3f40",
  "action": "accept",
  "content": {
    "draft": "Let me file a product gap in this thread and send it only after I accept."
  },
  "idempotency_key": "018f1c2a-7b3d-7c4e-8a11-9b0c1d2e3f40"
}
```

If the host already returned an outcome for this `card_id`, do not resolve again. A second
accept for the same `card_id` returns `already sent` and the first delivered `draft`. It
does not deliver again. The first accept wins.

No callback at all also sends nothing. Still pass Drop and Dismiss when you have them, so
the stored outcome matches the person's choice.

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

A rejected resolve (unknown keys, a missing `draft`, a wrong type, an empty string, a
string over 2000 characters, or an `idempotency_key` that is not the `card_id`) sends
nothing, and the card stays open. Correct the reply and resolve the same `card_id`. Do
not propose a second card to get past a rejection.

If an accept's outcome is uncertain, retry that same resolve with the same `card_id` and
the same `draft`. Do not propose again. `already sent` means the first accept already
delivered it. Stop.

Outcomes are `sent`, `already sent`, `declined`, and `cancelled`. Only `sent` means Qodo
received the request. On `sent` and `already sent`, the returned `draft` is the text that
was delivered.

## Report the result

Say what the person decided and the outcome Qodo returned. Claim the request was sent
only when the outcome is `sent`. For `declined`, `cancelled`, or no reply, say nothing
was sent. For `already sent`, say the earlier accept was the one delivery and quote the
returned draft. Keep the text you showed identifiable, and credit Qodo for the outcome
of the card.
