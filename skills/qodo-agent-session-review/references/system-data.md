# System: data, flow, cost and boundaries

A reviewer reads the System widget to answer four questions: what are the contracts down to the
tables and queries, how does the data move from point A to point B, where do calls pile up, and do
the package boundaries still hold. Write these optional parts of `system` in the `enrich` step,
after the contracts (decisions-risk-contracts.md). Every entry cites code with the same refs as a
contract (`{pr,path,from,to,side?}` for changed code, `{repo,path,from,to,ref}` for unchanged code).
A ref must name lines of code; a note outside the code or a file without lines is not evidence. An
entry without such a ref is dropped with a warning. Never write a query, column, cache or count you
didn't read in the code.

Absent means "not checked", and the page says so. An empty list means "checked, none found". Write
`[]` only after you looked. A list whose every entry is dropped, or a value that isn't a list, reads
as "not checked" again. Once you write any of these parts, `gaps` asks for the rest. A package that
writes none of them is not asked.

## What each contract reads and writes

On a contract, `data` says what it stores and how:

```json
"data": {
  "fields": [{"field": "room.viewOnly", "column": "rooms.view_only", "ref": {...}}],
  "queries": [{"op": "read", "target": "rooms", "text": "SELECT view_only FROM rooms WHERE id = $1",
               "runs": "per request", "ref": {...}}],
  "cache": [{"where": "Redis room:{id}", "key": "room id", "ttl": "60s", "invalidated": "on update", "ref": {...}}],
  "unknown": [{"what": "the query the ORM builds", "why": "built at runtime from filters; not traceable statically"}]
}
```

| Key | Rule |
|---|---|
| `fields` | Each API field the contract carries, mapped to its `table.column`. `ref` is where the mapping happens: the model, serializer or query. |
| `queries` | `op` is `read`, `write` or `call`. `target` is the table, collection or service. `text` is the query or call as written. `runs` is `once`, `per request`, `per item`, `per page`, `per event`, `startup` or `background`. |
| `cache` | Every cache on the path: where it lives, its key, TTL and what invalidates it. |
| `unknown` | What you couldn't establish, and why. The page shows it plainly. |

## Where the data goes

Flow steps (`system.flows[].steps[]`) can also carry `pr`, `ref` (the code of the step), `moves`
(the data that crosses at this step) and `cost` (the id of a cost below). When steps carry them, the
page draws each flow as lanes, one per repo, from the first step to the last. Write one flow per
distinct path, from where the data enters to where it lands.

- **What answers the question:** the flows count only when every step of every flow names its `pr`
  or `ref`. A text-only step still draws, but `gaps` keeps asking.
- **Claims need code:** `moves` and `cost` are claims, so they need the step's `ref` to cite code
  lines. Without one, they are left out.

Write `data` on every endpoint, webhook, event, queue, table or schema contract. A contract's data
counts as answered when `fields`, `queries` and `cache` are each written, even as `[]`, or when its
`unknown` says what couldn't be established. A package with no such contract has nothing to answer
here.

## Hidden cost

`system.costs` lists the queries or calls that chain, repeat or fan out, which a diff hides:

```json
{"id": "rooms-n1", "title": "One permissions read per room on the list page", "kind": "n_plus_one",
 "count": "1 + N reads (N = rooms on the page)", "per": "per page load", "cached": false,
 "contracts": ["room-permissions"], "refs": [{...}], "why": "...", "agent_decision": "o/r#12|d3"}
```

`kind` is one of `n_plus_one`, `fan_out`, `repeated_read`, `chain`, `unbounded` or `sync_call`.
Write the count as an expression of the input, not a guess at a number.

## Boundaries

`system.boundaries` lists the package or module separations the change crosses:

```json
{"id": "bq-writer", "name": "BigQuery writer stays generic", "rule": "The writer takes rows; the adapter maps events to rows",
 "holds": "broken", "parts": ["writer", "events"], "contracts": ["event-row"], "refs": [{...}],
 "why": "writer.py now imports RoomEvent and branches on its type"}
```

`holds` is `holds`, `broken` or `unclear`. Write the separation the codebase intends: use its
package layout, its docs or the base's sibling code. Then cite the code that keeps it or breaks it.
A generic component that is now bound to one type is `broken`.

## Changes nobody asked for

Contracts, costs and boundaries take `agent_decision: "<pr key>|<decision id>"`. It names the
Agent decision (the PR's `decisions`) that made the change. The page reads that decision's status:
`unplanned` or `changed` marks the item "not asked for" and lists it at the top of the widget, with
a link to the decision. So write the decision first, with its changed-line evidence, then link it
here. Never mark an item unasked by hand.

## Part icons

The page draws one fixed icon for each kind of part, everywhere it draws one: map nodes, lane steps,
cost rows, the components named by boundaries, and the per-contract table. Its legend lists only
the kinds the package uses. Set `part` on components, flow steps, queries and costs to one of `ui`,
`endpoint`, `service`, `queue`, `table`, `cache`, `external`, `job` or `package`.

Without `part`, the page infers the kind only where the data is certain:
- a component's `kind`;
- a step's component or contract;
- a cost's first contract;
- a `table.column` field.

Anything else gets a neutral "kind not given" icon. So set `part` wherever you know it.

## Couldn't establish

Top-level `system.unknown: [{what, why}]` lists the package-level questions you couldn't answer,
such as "the cache in front of the API gateway lives in infrastructure outside these repos". The
page shows them under "Couldn't establish".
