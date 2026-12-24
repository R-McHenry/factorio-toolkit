# The bundle: what the atlas's page reads

A bundle is a folder of JSON files that describes one factory. `fk atlas` and the call `atlas` write it
(SPEC.md V10), a page draws it, and this file is the whole agreement between the two. Format 1.

## Conventions

- **Row.** An entity's id is its row number in its surface's map. Every other file names entities by row.
  Keys are unique within one paste, not within a base (Spine repeats 7,622), so a key is for showing.
- **Cells.** x grows east, y grows south. A box is `x0,y0,x1,y1`, first and last cell, both included. To draw
  it, the far edge is `x1+1, y1+1`. Areas in `cover` are the exception: they are edges already, and may be halves.
- **`at` is the origin cell**, near the middle of the entity. Draw from `box`; show `at`.
- **Direction** is 0 to 15: 0 north, 4 east, 8 south, 12 west, -1 none. A belt points where items go. An
  inserter points at the side it picks up from.
- **-1** in a column, or `null` in a row, means not known or not there.
- **`dict`** holds the values a column's numbers stand for.
- **Rates** are items a second. **Ticks** are 60 a second, 3,600 a minute.
- **Net `a|b`** is a belt with net a on its left lane and b on its right; `a+b` is both on both.
- **A part may be absent.** `manifest.missing` says why and what supplies it: `{part, why, how}`, with
  `blocks` where it is missing for some of them only.

## `manifest.json`

```
atlas 1 | name | title | made | fk (version) | facts (path) | play (path or null)
surfaces  [{name, entities, box, map, ground, past}]                                    paths, or null
blocks    [{id, surface, entities, nets, verdict, box, design, rates, lanes, cover,     paths, or null
            state, why, how, with, file, source, params, module, research, edited, differs, absent,
            left_out}]
live      [{tick, surface, file}]
missing   [{part, why, how}]
```

Layouts given without a game stand at their own cells; one that would stand on another (a version of the same
design) has a surface of its own, named as its file is, with the same `ground`.

A **block** is one compiled layout. A single design is one block; a base has one for each layout pasted.
Map, ground and manifest are read first; a block's files when it is looked into.

- `state` is `ready`; `waiting` while it is judged; or `none`, when its design is not known: `why` says so and
  `how` what to do. A block that waits or has `none` has no rates and no lanes yet, and a `design.json` of what
  the layout alone tells (instances by path, wires); a block with no layout file at hand has no files at all.
- `with`: the ids of the blocks it is judged together with. They are layouts of one design and share its files.
- `file` is the layout, `source`, `params` and `module` the design it is made from, `research` what it is judged
  under. `edited`: the script changed the design after elaborating it. `differs`: how many of its pieces the design
  read again places otherwise; `absent`: how many of the design's instances its layouts do not have.
- `left_out`: how many pieces the design places that are in no layout of it and stand nowhere, such as drills a script
  took out after the design was read. A verdict can be short by these alone. `design.json` lists them.
- A field that would be null or empty is left out of a block, apart from the paths.

## `map/SURFACE.json`: every entity, as columns

`n`, `box`, `dict {names [{name, kind}], nets, attrs, blocks, pastes}`, and one value a row in each of
`key, name, d, net, attrs, block, paste, tick, built`; `box` has four a row and `at` two.

- `attrs` are settings such as `recipe`, `fuel`, `ug` (in or out), `power`, `items` (modules, as text).
- `tick` is when it was pasted, `built` when the last ghost of its paste was up. fk has no time for a single
  piece, and `-1` in `built` with a `tick` means the paste was never complete.
- A game's record says what stands: no cell holds two pieces. `past/SURFACE.json` has the same columns and one more, `gone`: the pieces a later
  paste replaced or a removal took away, and the tick they went. No other file names its rows.

## `blocks/ID/design.json`: what the source says

- `files {name: text}`.
- `instances [{path, kind (module, stack, literal), of, parent, params, box, written [file, line], body}]`.
  `parent` is an index here. `written` is where the instance stands in the source; `body` is the file its
  module is in. An entity's instance is the longest instance path its key starts with.
- `ports [{path, inst, kind (edge, cell, wire, power), way (in, out), items, rate, machine (row), side, lane,
  cells, edge [x, y, side], written}]`. `items` is a list of lists: alternatives within, one for each lane without.
- `left_out [{key, name, at, box, d}]`: the pieces the design places that the block's layouts do not have, where they
  would stand on the map. One with `row` does stand: another paste put it there, and that is its map row. One with
  `layout` is in that layout of the design, which is not pasted here. The rest, with neither, are the block's
  `left_out` count. A port whose machine is in this list has `left_out`, its index in it, and `machine` -1.
- `nets [{path, joined, fluid, written, connections [{port, role (driver, consumer), items, rate, intermittent}]}]`.
  `joined` is the name the net goes by in `rates`, after the modules it passes through are joined.
- `wires [[row, row, colour, net]]`, colour copper, red or green.

- `top`: the source among `files`. A literal's `body` is its entity file, which is in `files` too.
- A net has its `limit` (the most its setting lets it carry) and `reach` where the design sets them.
- `circuits`, `signals`, `settings`: the circuit nets, their signals and the fields the design sets.
- `values [[where, written, value, line]]`: each expression the design read, as written and what it came to. `power [{id, name, ports}]`:
  the power nets.

## `blocks/ID/rates.json`: what it should do

`verdict` (fk's own line) and:

- `connections [{net, port, name, role, asked, planned, carry, carry_alone, measured, met, joined}]`
- `nets [{net, routed, connected, asked, carry, met, leaks, cls, bound, reason, where, cut [{row, lane, kind, cell, rate}]}]`.
  `cut` is where the net is full: the pieces that limit it.
- `machines [{row, recipe, duty, limit}]`: duty 0 to 1, the share of the time it will run.
- `findings [{code, where, msg, line, cls, advice, warning}]`; `power [{nets, draw_w, make_w, consumers, sources}]`.

- A net's `limit` is its setting, `sushi` says its items share lanes. A finding has `file`, the `step` that made it
  and the `row` it is about (-1: none).
- `complete`: the verdict as true or false. `plan` is the rate plan of the whole block:
  `recipes [[name, machines, [[product, rate]]]]`, `short [[port, asked, planned]]`, `supplies
  [[port, item, planned, most or null]]`, `demands [[port, item, asked, planned]]`, `bottleneck` and `not_planned` as names, `settled`.

The four figures of a connection are four different things, and the page names them:

| Figure | Meaning |
|---|---|
| `asked` | what the design wants to be possible here, with machines at full speed |
| `planned` | what will flow here on average once the whole design settles |
| `carry` | the most its route can bring here, with the net's other ends drawing too |
| `measured` | what flowed in a test game. It belongs to the port, so nets that share a port show one figure |

They disagree in good designs: the green bay is `complete`, and furnace `c1/cu/0/f` is asked 1.6/s, planned
0.95/s and measured 0, because the furnaces before it had already made enough.

## `blocks/ID/lanes.json`: every lane

One node for each belt lane, splitter lane, inserter and machine, as columns: `row`, `lane` (`L`, `R` looking along
the flow, or empty), `kind`, `cap` (most it can carry), `load` (what goes through it with the block's supplies
open), `items` (list of `dict.items`, what the design puts there). Load is a capacity figure like `carry`, so it can
pass what is asked.

- `edges`: flat triples `from, to, via`; `dict.via` is `straight, turn, tunnel, side, ug_side, pickup, drop, mine`.
  Following them gives upstream and downstream.
- `through {net: flat pairs node, rate}`: the load of one net.

## `blocks/ID/cover.json`: areas

`supply` (poles), `logistic`, `construction` (roboports), `beacon`: each `[row, x0, y0, x1, y1]`, edges, not cells.

## `ground/SURFACE.json`

`box`; `tiles {name: flat x, y, length}` runs along x that block building; `resources {name: flat x, y, amount}`;
`cliffs`, `trees` flat x, y; `rocks`, `nests {name: flat x, y}`; `properties`.

`ungenerated`: flat x, y, length like `tiles`: ground the game has not made yet.

## `play.json`: the run over time

`tick` is the time axis, a game minute a step. On it: `made`, `used` (counted from the start, by item), `stands`, `ghosts`,
`stock` (by name), `robots`, `logistic` ([busy, idle]), `research` ([name, share]), `alerts` (by kind), `pollution`,
`evolution`, `power {made_j, used_j, worst_met}` (energy counted from the start; the worst network's supply, 0 to 1).

- `done {technology: tick}`.
- `capital [{tick, by_status {status: machines}, units}]`, on its own ticks.
- `actions [{line, name, words, call, started, done, built, box, pasted, removed, ordered, lines, by}]`: each line of the
  plan that acted; `line` counts from 1 into `plan`, `by` is the paste's name in the map.
- `views [{line, words, tick, lines}]`: each line of the plan that looked at the game, and what it printed.
- `plan`: the plan's text, by line. `ended`: the tick the record ends at.

## `live/TICK.json`: one moment of a game

Columns by map row: `state` (standing, ghost, ordered-out), `doing` (the game's own status word), `progress` (0 to 1). By
row, only where there is something: `holds` (flat triples place, item, count), `requests`, `awaits`, `upgrade`, `network`, `grid`.
`others` lists what stands and is not in the map. Places on a belt are `lane1` to `lane8`; a position along the lane is
not known, only the count.

## `facts.json`

`entities {name: size, speed, reach, energy ...}` for the names in the map, `recipes {name: {seconds, in, out}}`,
`game` (version). fk has no colours of its own.

## Served

`fk atlas` serves the page at `/`, the bundle at `/bundle/` and the installed game's icons at `/icons/NAME.png`
(the first 64x64 of a file is the icon; smaller copies follow it). A fluid's barrel is the empty one: the game tints
it and has no file for it. A page tells the server and is told:

- `GET /events`, server-sent events. `changed {files, gone}`: paths in the bundle that were written, the manifest
  first, and those taken away. `working {done, waiting, now}`: how many blocks are judged, how many wait, the ids
  of those being judged; sent when a page connects and whenever it moves. `trouble {why}`: an input cannot be read
  as it is; the bundle stays as it was. It is sent again with an empty `why` once every input can be read, and to
  a page that connects while there is trouble.
- `GET /want/BLOCK`: judge this block before the others (204).

## Changing it

Adding a field or a part is free. A change that breaks a reader raises `atlas`.
