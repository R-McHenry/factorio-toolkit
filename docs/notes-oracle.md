# Notes: the oracle (SPEC.md O1-O5), branch claude/oracle

Written 2026-12-07 while building it. Facts and measurements; nothing here is a rule.

## What was built

- `fkcore/oracle.py`: `Oracle` (a context manager), `Placement`, `End`, `Row`, `Measurement`,
  `OracleError`. The module docstring is the contract text (the four verbs, end names, stand-ins,
  what "got" counts). All the Lua is in this file; every call goes through `link.assert_safe`
  and nothing is registered.
- `scenario/fk-oracle/control.lua`: the bare world. `on_init` makes the surface `oracle` (lab
  tiles, nothing autoplaced, seed 1, always day) and the force `oracle` (every recipe enabled, no
  research), and turns pollution, evolution and expansion off. Nauvis is cut to 64 x 64 tiles,
  seed 1, no enemies by the oracle's `--map-gen-settings`.
- `tests/test_oracle.py`: the core contract, 12 tests, 24 s; `tests/test_oracle_more.py`: the rest,
  10 tests, 30 s (boot is the cost; one oracle is shared by the
  layout tests, O1 and O4 start their own).
- `tools/hourglass_oracle.py`: the hourglass bench on the oracle (all nine cases with `--big`,
  three routers), no Lua of its own, no sleeps. `tools/hourglass_live.py` is left as it was.

Nothing outside these files was edited. `link.py` and `standin.py` are used, not changed
(`link.lua_paste`, `lua_revive`, `lua_generate_area`, `Rcon`, `assert_safe`; `standin.feeds`
for port tiles).

### How it runs

- **O1.** A temp folder (`%TEMP%\fk-oracle-<name>-*`) holds the config, write-data, the scenario
  copy, a fresh `mod-list.json` and a random RCON password; the server gets free random UDP and
  RCON ports. `Popen(..., creationflags=CREATE_NO_WINDOW)`; no `tasklist`/`taskkill`; on exit
  (also on an error inside the block) the handle is killed and waited on and the folder deleted
  (retried for up to 10 s while Windows releases the files). `LaptopServer` is not used, so no
  process-wide `FK_SCRIPT_OUTPUT` / `link.OUT_DIR` is set: two oracles in one process do not
  share anything.
- **O4.** The game stands `tick_paused` except inside `advance`, which runs `ticks_to_run` in
  chunks of 120 ticks (`chunk=`) at `game.speed = 1000` and polls `game.tick` over RCON. Every
  write (place, stand-ins, top-ups, drains) happens at a chunk boundary while it stands. The boot
  lets the game run a few ticks before the first call pauses it (13 and 15 ticks in two runs),
  so every oracle then runs to tick 600 (`START_TICK`) before it is handed over: absolute ticks
  match between runs.
- **Power.** An energy interface beside a pole of each of the layout's pole networks that has
  none, then a substation + energy interface (a 4 x 2 spot off the tiles any end's feed needs)
  near each powered entity still unconnected, until none is. `p.dark` counts what is still not
  connected; `measure` refuses a placement with `dark > 0`. A paste that does not revive every
  ghost raises from `place`.
- **Version (C3).** `o.version` is base's version from `script.active_mods` ("2.1.26");
  `o.game` lists every mod and version; both are on every `Measurement`. The default mods are
  every built-in one the install has (`base elevated-rails quality recycler space-age`, all
  2.1.26 here). `o.hands` is the force's inserter hand, bulk hand and belt stack (1, 1, 1 with
  no research).

## Second round (lead review, 12-07)

- **Drivers at their stated rate.** `feed(p, asks=None, supply="asks")`: a driver with a rate
  (`asks`, else its `rate=`) is metered in at that rate; `supply="free"` tops every driver up
  instead; a driver with no rate is free either way. Driver rows are in every Measurement:
  asked = the stated supply, got = what left its chest. 8to8 with the default feed: all eight
  producers 0.800 and all eight consumers 0.800 (the O4 test asserts it).
- **Hands.** `Oracle(hands=(hand, bulk_hand), belt_stack=N)` sets the force's
  `inserter_stack_size_bonus`, `bulk_inserter_capacity_bonus` and `belt_stack_size_bonus`
  directly, after any research; `o.hands` and every `Measurement.hands` record all three.
  `research="all"` on 2.1.26 (Space Age on) gives hand 4, bulk hand 12, belt stack 4. Set
  directly to those, a bulk inserter from a chest onto a yellow belt measures 6.917/s and a stack
  inserter 24.000/s, identical to researched (at hands 1: 2.5 and 6.25).
- **Modules and beacons.** `place` puts a paste's module requests straight into their slots
  (item-request proxies are fulfilled and removed; no robots). An assembler 3 with 4
  productivity module 3 and a beacon with 2 speed module 3 (ProdT, built alone): the machine
  holds 4 prod modules (`productivity_bonus` 0.4, `speed_bonus` 0.9), the beacon 2 speed modules.
  `o.inspect(p, key)` is the reading call for this (modules, bonuses, status, recipe,
  products_finished), so a test sends no Lua.
- **`products_finished` counts productivity's extra sets** (2.1.26): ProdT read 1.833 gear
  sets/s while its input port supplied 2.600 plates/s (1.3 cycles/s x 1.4 = 1.82). So a
  machine's driver rows are products_finished x the product amounts (they agree with what
  reached `prodt/gout`: 1.833), and its consumer rows use the cycles that took ingredients,
  (products_finished + bonus_progress) / (1 + productivity), x the ingredient amounts: 2.600
  plates/s, equal to what `prodt/pin` supplied.

## Readings for diagnosis (third round, 12-07)

All read-only, at the tick the game stands at (a chunk boundary), nothing registered.

- `o.inspect(p, key)` for any .fkp key or end name: name, position, status; a belt, underground
  or splitter: `lanes`, {item: n} per transport line (a belt's line 1 is its left lane looking
  downstream); an inserter: `held`, `pickup` and `drop` (the .fkp key of what stands there, or a
  stand-in's end name), with the positions; a container: `contents` and `bar`; a machine or
  beacon: modules, bonuses, recipe, products_finished, bonus_progress.
- `o.census(p)`: {entity type: {status: n}} over the placement's box.
- `o.flow(p, keys, ticks)`: items entering each given transport-belt tile over the next `ticks`,
  **exact**: the belt reads its contents in pulse mode into an arithmetic combinator wired back
  to itself (each x 1, a counter), stood within 3 tiles and powered; read at the window's two
  ends. Per tile, not per lane: the game's pulse has no lane. The combinator's one-tick delay
  shifts the window one tick, the same at both ends. There is no exact per-lane count without a
  handler that I found; `inspect`'s `lanes` is a snapshot per lane.

The cap and the meter checked on their own (tests): one chest fed by two fast inserters from
two full belts, capped at 4/s (10 items of room, drained every 120 ticks), gets **4.000**
(take-all: 5.450, what the two arms can do). A driver metered at 2/s (4 items every 120 ticks)
with one fast inserter out of it puts **2.000/s** on the belt; `flow` counts 2.017 and 2.033 on
two of its tiles over 60 s (the items in transit at the window's ends).

The corpus agent's 24to24 c0 "exactly 0.500": not reproduced here. 24to24 laid by
`tools/hourglass.py` (m2m) on this branch, `feed` default (drivers metered at 2.0, consumers
capped at 2.0), 120 s + 180 s: c0, c1, c2 all **2.000**; census: 46 inserters waiting for
source items, 4 working, 3 waiting for space; c0's arm picks from `~plates/b97`, which held 4
plates on its left lane and none on its right. If their layout differs (another router build,
another feed set-up, free supply, or other hands), these readings are the place to start.

## Fluids (fourth round, 12-07)

- A fluid port of a top-level sealed module (given the Flat) is an end named by its port key, of
  kind `fluid`. Its stand-in: a pipe on the tile just outside the port (standin.feeds' tile) and
  a storage tank joined to it, on the first spot outward where the tank joins the pipe's fluid
  segment and merges no other. The 2.1 API has no `fluidbox` on LuaEntity: the oracle uses
  `get_fluid_segment_fluid(1)`, `get_fluid_segment_capacity(1)`,
  `add_fluid_segment_fluid(1, fluid)` (index first) and `clear_fluid_segment_fluid(1)`.
- The segment (the module's port pipes, the pipe and the tank: 25,600 units on LubeT's in port)
  is the counted store, run as a chest is: topped up to capacity or metered for a driver; for a
  consumer kept full but for `2 x rate x 2 s + 20` units (one chunk's room held a rate of 8 at
  7.08: a machine pushes fluid in batches), take-all, or intermittent (room for 1 unit, given
  back at each window's start).
- LubeT (a chemical plant, 10 heavy oil -> 10 lubricant a second): free supply and take-all
  10.000 in and out; metered at 5: 5.000 in and out; lout at a rate of 8: **8.000** after 30 s
  warm. The in port then still reads 10.000 for a while: the plant runs at full speed (1.0 crafts/s)
  until its own output box is full; after 180 s warm both read 8.000 and the plant reports
  `full_output` at 0.8 crafts/s. A fluid end needs a warm-up long enough for the machines' own
  boxes to fill. Intermittent lout: at most one unit a window, connected.
- Machines joined to the route by pipes only (no inserter) are not holder ends: their rows come
  only through their ports. Fluid ends inside a layout without a sealed module (a pipe end with
  nothing on it) are not found.

## Settling instead of a guessed warm-up (fifth round, 12-07)

`measure(p, ticks, asks=None, warm="settle", settle_max=None, settle_tol=0.01)` runs windows of
`ticks` back to back and returns the first whose every row is within `settle_tol` (relative) or
one item over the window (absolute) of the window before it, `settled=True`; at `settle_max`
ticks (default ten windows and at least 216,000 ticks, an hour) it returns the last window with
`settled=False`. The Measurement records `windows`, `start` (the returned window's first tick)
and `settled`. `warm=N` is unchanged (`windows=1`, `settled=None`).

With 60 s windows, `feed` defaults:

| Design | Windows | Returned window starts | Wall | Result |
|---|---|---|---|---|
| hourglass 8to8 (m2m) | 3 | 120 s after ready | 2 s | every end 0.800 |
| smelter-stack (corpus worktree's layout.fkp and asks.json) | 35 | 2,040 s after ready | 24 s | ore 2.5 x 3, coal 0.533 (ask 0.54), boxes 2.500 / 2.583 / 2.417 |
| LubeT, lout at a rate of 8 | 4 | 180 s after ready | 2 s | 8.000 in and out |

The smelter stack takes 34 minutes of game time to settle, which is why it failed at the
default warm and passed at 2,400 s. Its settled window shows box2 at 2.583 and box3 at 2.417:
a capped sink removes at most 2.5/s, so the difference is in what the chests hold (each can hold
7 items above its pad), so box2's would have risen by 5 items in the window and box3's fallen by
5; their sum is the stack's 7.5. (A reading of the rows, not checked with `inspect`.) Settling is window-to-window; a swing like this, or a slow drift under the
tolerance, passes it.
A 40-tile belt from empty (test) settles at its fifth 10 s window, 15/s.

**For SPEC O4:** "tick count" alone does not fix a result when warm-up is chosen by settling;
the settle rule (window, tolerance, limit) is part of the test and is recorded.

## Feed never raises; pair and multi-item ports (sixth round, 12-07)

- **feed skips what it cannot feed** (blocking finding from the corpus, chain-redchain:
  `~redchain/fe/s0.in.right: no item to supply`). With the Flat, a belt end inside the layout at
  no port (an unused splitter half, a stub) is listed with `open=False` and is never fed. Without
  it, an end with no item to know is skipped. Every end not fed says why (`End.why`: an arm
  already picks from the head or drops on the tail, its net has a holder end of that role, its
  feed tiles are taken, no port, no item). `asks` values may be figures, `{"rate": x}` rows, or
  None (free supply at a driver, intermittent at a consumer).
- **Pair ports** (an item per lane, an in port): one driver end per lane, `<port>.left` and
  `<port>.right`, each a steel chest and a loader side-loading the belt standin.feeds stands on
  the port's outside tile; `p.groups[port]` lists them; `supply(p, port, rate=r)` gives each
  lane r/2; rows are under the port's name, one per item. PairT (circuits from plates and
  cables): 0.650 plates and 1.900 cables a second in (3:1). An out port with a pair is sunk by
  one loader across both lanes and counted per item, as before.
- **Several items on one lane** (`in iron-plate, copper-cable`): a free top-up filled MultiT's
  lane with whichever item the loader took first and the cell stopped:
  every row 0. Metering per item (`supply(rate={item: r})`, or `feed` when `asks` has
  `(end, item)` for every item of the end) gives 0.5 plates and 1.5 cables a second through and
  0.5 circuits out. A free mixed lane has no right answer in a bare world; the ratio is a design
  input. **For SPEC O2/A5:** an end that carries several items on one lane needs a figure per
  item for its supply to mean anything.
- From the corpus agent, for the record: with `supply="free"` all four short hourglass layouts
  pass; with stated drivers metered none do. In 16to16 the cause is confirmed with `inspect`:
  p0-p2 drop on a lane whose only exits are c0-c2's inserters (p1's hand reads
  `waiting_for_space_in_destination`). Metering is what exposes a real reach fault that free
  supply hides.

## Pipe ends and pipe-fed machines; balance dropped (seventh round, 12-07)

- **Balance is not measured in the oracle** (Rory 12-07, relayed by the lead: "I think we can
  trust that our connectivity model knows that a balancer connects every input to every output.
  For now I dont want to rely on full balancer tests on each of the catalog designs."). The
  one-input-at-a-time routine was started and dropped before it was committed; nothing of it is
  on the branch. Admission at the asks with every input full does not show a balancer
  balances, and the oracle does not try to.
- **Drivers** (Rory 12-07): a driver with a written rate is metered at it, free otherwise:
  `feed`'s `supply="asks"` default is the spec's O2.
- **Machines joined by pipes** are holder ends: each fluid box with a neighbour makes the
  machine a consumer (an input box) or a driver (an output box) of the neighbours' nets. Read
  from the game (`get_fluid_box_prototype(i).production_type`, `get_fluid_box_neighbours`,
  `get_fluid_filter`).
- **Open pipe ends** outside sealed modules: a pipe joined on exactly one side ends on the
  opposite side, named `<key>.<side>` (n, e, s, w); a pipe-to-ground ends where its one normal
  connection has nothing. Its role comes from its net like a belt end's: a driver when the net
  has a machine consumer and no machine driver, a consumer the other way round; its fluid is the
  machines' box filter on that net. Stood in and counted like a fluid port (pipe + storage
  tank). With the Flat a pipe end on a port's outside tile becomes the port (`p.alias`), and the
  others are not fed ("a pipe end inside the layout, at no port of the Flat").
- LubeT placed without its Flat: ends `~lubet/h/p4.s` (driver, heavy oil) and `~lubet/l/p0.e`
  (consumer, lubricant), the plant `lubet/c/m0` both; at a rate of 8 on the lubricant end:
  8.000 (to 1e-7: fluid amounts are floats) through the plant and the end, settled in 4
  windows. The heavy-oil end's side is a guess (a pipe has no direction): the module's port is
  west of `p4`, the oracle fed it from the south; it works either way because a pipe joins on
  any side.

## The old tools on the oracle (eighth round, 12-07)

- `tools/hourglass_live_oracle.py` is `tools/hourglass_live.py` rewritten on the oracle (the old
  file stays as main has it until the router branch merges: it edits it): same CLI (`--step`
  gone), same table;
  each case in its own oracle, producers metered at their rate, consumers capped at theirs (the
  old tool's set-up), counted tick-exact. Its own Lua meter and its sleeps are gone. The last
  column is now `unput` (plates the producers could not put on over the window) in place of the
  plates waiting in their chests. 8to8 m2m and today 100%; 16to16 m2m 96% (low 0.35, unput
  170), today 65% (low 0.00, unput 1,422).
- `tools/measure_lanes_oracle.py` ports measure_lanes.py's lane and inserter facts: every fixture
  a layout, fed through the oracle (a lane is filled the game's way: an arm on a belt's right
  drops on its L lane), read with `inspect`. 16 s for all, 2.1.26, hands 1. **Every rule holds**
  (0 cases off):
  - drop: an arm on the right drops on L, on the left, behind or ahead on R (east and north);
    the extras (turn, underground ends, splitter half) as read;
  - side-load: from the left both lanes onto L, from the right onto R; a turn keeps lanes;
  - underground side-load: entrance from its left: copper (the far lane) passes onto L; exit
    from its left: iron onto L; entrance from its right: iron onto R;
  - splitter: lanes kept on both outputs;
  - pickup: a furnace took ore and coal, the gear assembler only iron, the chest 70 iron and 1
    copper (the near lane first);
  - rates (items/s, chest to chest): inserter 0.867, long-handed 1.25, fast 2.5, bulk 2.5, stack
    12.5 (its own +4 hand); belt to chest from a full moving belt: inserter 0.933, fast 2.817, bulk
    2.817; chest to belt onto an empty moving belt: 0.867, 2.5, 2.5; a yellow belt end to end
    15.0.
  - Not ported: `protos` (the catalog reads prototypes), `drill` (a bare world has no ore and
    the oracle has no call to lay it: a toolkit call would be needed, SPEC O3), the burner
    inserter's rate (its fuel needs a stand-in), Rory's smelter `stack` (the corpus entry
    smelter-stack) and the `balancer` set-ups (not measured, Rory 12-07). `measure_lanes.py`
    itself is left as it is; `balancer_game.py` untouched.
- `inspect` now also gives a machine's `holds` (its inventories but the modules').

## Contract changes and the judge against the game (ninth round, 12-08)

- **Loose belt and pipe ends are not ends of the contract** (Rory 12-07: an end is where a net
  meets a machine, a chest or a module port). `feed` never feeds them, with or without the
  Flat; they are listed with `open=False`, `why = "not an end of the contract; name it to feed
  it"` (`oracle.CONTRACT`), and `feedable` saying whether a stand-in could stand there; a test
  feeds one by naming it (`supply(p, "<key>.in", item=...)`, `sink(p, "<key>.out", cap=...)`).
  Ports (belt, pair, fluid) given the Flat are ends as before.
- **The force is outside the contract** (Rory 12-07): the player gives the toolkit its hands;
  every Measurement still records what the oracle ran with.
- A capped sink pads its chest with its item; with no item known it now raises (by name) or is
  skipped by `feed` with a reason, instead of padding nothing and so holding a whole stack (a
  two-arm chest capped at 4/s read 5.35 that way). A machine driver's products count as the
  item its consumers expect.
- **Tests split** (fbdcb3c): `tests/test_oracle.py` the core contract, 12 tests, about 28 s,
  marked `SPEC O1`..`O5` and `C3`, with an O3 test that the oracle's tools send no Lua;
  `tests/test_oracle_more.py` the rest, 10 tests, about 30 s.
- `tools/hourglass_live.py` is main's again (the router branch edits it); the oracle rewrite is
  `tools/hourglass_live_oracle.py`.
- `o.flow`: new counters run 2 ticks before the window (a counter wired to a full tile counted
  its 8 items once: a 60 s window read 15.133 for 15); `strict=False` reads None where a counter
  has no room.

### tools/judge_vs_oracle.py (SPEC C5)

The offline judge (`fkcore.routed.solve`, the throughput model on the lane graph) against the
game, both fed the same way (stated drivers metered, consumers capped), the game settled.

A per-tile comparison was tried first and dropped: on a many-to-many net many flow solutions give
the same end figures, so the judge's and the game's per-tile flows may differ while every end
agrees (the lead's point). Worse, on the 8to8 control the game's per-tile counts are not
consistent along a plain chain (b17 5.58, b18 6.93, b19 4.78, while all 6.4/s enters the trunk):
the belt's pulse reading there counts more than can pass (nothing joins between b17 and b18).
The cause is not checked; stop-and-go movement where arms pick from a backed-up belt is the guess.
On a free-flowing or steadily drained line it is exact: 15.000 and 6.000 on every tile. `flow` is documented as exact only where the
belt does not stop; per-tile output stays behind `--tiles` as not determined.

What the tool reports now: the ends first (judge against game, both roles); if they agree,
`all ends agree` and nothing else. For each end that differs, only determined elements: its own
arm(s) (the judge's moved rate, the game's status and hand), the lane each arm serves as far as
it runs without a branch (the judge's flow into it; the game's items held on it at the window's
end, a snapshot), whether it is a dead end, and the other arms on that lane (judge rate, game
status, what they pick from and drop on). 60 s windows, settled:

| Entry | Ends differing | What it points at |
|---|---|---|
| hourglass-8to8 (control) | 0 of 16 | `all ends agree` |
| hourglass-16to16 (branch layout) | c14 1.300, c15 0.000, p1 0.300, p2 1.000 (judge 1.4 each) | p1's arm `~plates/li1` waits for space; its drop lane is the **R lane of `~plates/b6..b54`, a dead end that leaves only by arms**; the judge sends 1.4/s into it and credits every consumer arm 0.7/s from it; the game's lane holds 161 items (full, 4 a tile) while those arms wait for source items. p2's L lane, the same pattern from the other side. |
| hourglass-16to16 (`candidates/main-m2m.fkp`) | p4 0.950, p9 0.900 (judge 1.4, 0.5) | both arms wait for space; p4's L lane of `b22..s1` (judge 7.0/s into 3 tiles, game full), p9's R lane of `b4..s2` (17 tiles, game full) |
| hourglass-24to24 | c0 1.900, c23 1.167, p9 1.550, p10 1.533 (judge 2.0) | c0's arm takes only from the R lane of `b16..b64` (the judge credits L 0, R 2.0); p9's drop lane R of `s11..s8` full |
| hourglass-32to16 | c0 2.900 (judge 4.0), c15 4.000 (judge 3.75), p6 1.717, p7 1.567, p9 2.000 (judge 1.75) | c0's two arms on lanes the judge fills at 3.75 and 1.5 that hold 4 and 0 items in the game |

The 16to16 reading is the corpus agent's hand-found fault (p0-p2 drop on a lane whose only exits
are consumer arms; p1 waiting for space), found mechanically. The chain the tool names runs
past `b27` to `b54` because the lane runs on without a branch that far; the tool does not cut
it at the consumers' columns.

Not done: ends of port designs (bays, chains) are not judged here (the judge's port rows are
`tools/corpus.py`'s `port_rows`; this tool uses `routed.solve` and finds no node for a port).

## Settling machine designs; ports entered from the side (tenth round, 12-08)

- **Settle on the asked rows, over three steps.** From the corpus run: `warm="settle"` never
  settled a machine design (8 of 10 chains ran all 120 windows: machine rows step by whole
  crafts, over 1% a window), and could stop on a plateau (hourglass-32to32 c0: two equal windows
  while a buffer upstream still filled). Now the settling rows are the rows with an ask
  (consumers and stated drivers), else every chest, belt, port and fluid end's rows; a machine's
  own rows never hold it back. And `settle_n` (default 3) agreeing steps in a row are needed,
  not one pair. A 40-tile belt from empty: 5 windows with `settle_n=1`, 7 with 3. The gear
  cell (one craft is 7% of a 10 s window) now settles. With 60 s windows, hands 4/12:
  chain-redchain 5 windows, 7.7 s wall (red 8.333 of 8.333); bay-efbay 6 windows, 7 to 13 s
  wall (its out 0.75 of 2.2: the bay's matter).
- **A port whose inside belt does not run straight out of the edge** is fed: chain-bluchain
  `sulfur_in` enters from the south onto `~bluchain/sul/b0`, an express belt facing west (a
  turn, nothing behind it), so b0's own tail is on its east side and no belt end sat at the
  port's edge. Not a tile-rounding fault and not a stale layout: the belt is on the port's
  inside tile (104, 63), the edge's outside tile is (104, 64). The oracle now stands the loader
  on standin.feeds' tiles along the port's own direction whenever a belt stands on the inside
  tile, which also covers a port that side-loads a belt running along the edge (bay-efbay's
  s2n/s2s: fed now, 18.65 iron ore/s each).
- **judge_vs_oracle as data**: `--json FILE` writes `{entry, layout, factorio, hands, settled,
  windows, ends: [{end, role, item, asked, judge, game, differs}], elements: [{end, role,
  judge_end, game_end, element, kind (arm | lane), judge, game, why, ...}]}` (16to16: 4 ends
  differ, 42 elements).

## The judge for port designs; settling over spans (eleventh round, 12-08)

- **judge_vs_oracle uses the corpus's judge** (`tools/corpus.py` `judge_rows`): `routed.solve`
  for chest designs, `port_rows` for port designs. Ends are named as asks.json names them
  (`ct._named`). A consumer port's judged figure is its capacity with an open sink, compared up
  to its ask. Fluid ports have no judged figure (`port_rows` skips them): shown as `-`, never
  as 0. The walk for a port end starts at the port's own lanes (`port_solve`, the same calls
  as `port_rows`, kept to read the lane flows) and reports the lanes and the arms on them.
- **Settling over spans** (corpus: yelchain ran 60 windows unsettled: a few packs a window
  jitter over 1%): with `settle_n=k` (default 3) the mean of the last k windows is compared
  with the mean of the k before (tolerance 1% or one item over k windows), and the returned
  Measurement is the mean of the last k (`ticks` = k windows, `start` = their first tick).
  `settle_n=1` is window against window. A 40-tile belt: 5 windows (n=1), 9 (n=3).
- A crafting machine's merged fluid-box prototypes come back as a Lua table, a single one as a
  LuaObject; indexing the object by number failed on rfchain and puchain, fixed.

The chains (60 s windows, hands 4/12):

| Chain | Windows | Wall | Ends differing (judge, game) |
|---|---|---|---|
| yelchain | 7 | 11 s | none: `all ends agree` |
| pmchain | 18 | 31 s | coal_in (driver, free) 2.586 against 2.733 (5.7%); pm 0.757 against 0.761 agrees |
| rfchain | 15 | 36 s | frames 0.866 against 0.750 (ask 2.25: both short); the drivers follow (cu 4.043/4.344, fe 9.699/10.939) |
| puchain | 9 | 22 s | **chips: judge 0.000, game 2.250**: the out lane `~puchain/out/b0` gets nothing in the judge while its arm `~puchain/out/i0` (from `puchain/pick/c0`) feeds the ask in the game; coal 2.441/2.861, cu 40.271/45.000, fe 29.862/31.828 |

(The fluid drivers' `judge 0.000` in the first runs of rf, pm and pu were the missing fluid
figure, now shown as `-`.)

- **Per-lane flow** in `o.flow`: not done. The game's pulse reading has no lane, and a belt's
  transport lines give contents, not a count of what passed; a lane's flow could only be
  estimated from its occupancy and the belt speed, which is not exact on a belt that stops.
  `inspect`'s lanes stay the per-lane evidence (a snapshot).

### judge_vs_oracle `--json`: the format (stable; the spine takes it at A6)

```
{"entry": str, "layout": str (relative to the entry), "factorio": str (mods and versions),
 "hands": {hand, bulk_hand, belt_stack}, "settled": bool, "windows": int,
 "ends": [{"end": str (asks.json's name), "role": "driver" | "consumer", "item": str,
           "asked": float | null, "judge": float | null (null: the judge has no figure),
           "game": float, "differs": bool}],
 "elements": [{"end", "role", "judge_end", "game_end",
               "element": str (an arm's key, or "<L|R> lane of <first>..<last> (n tiles)"),
               "kind": "arm" | "lane", "judge": float (items/s the judge moves or admits),
               "game": {"status", "held"} for an arm | {"held", "fullest"} for a lane,
               "why": str, and for a lane "tiles": [keys], "lane": "L" | "R",
               "dead_end": bool (a driver's lane that leaves only by arms)}]}
```

Elements appear only for ends that differ, nearest first. Differs: beyond 5% (`--tol`) and one
item over the window.

## Oracles in parallel; the smelter stacks (twelfth round, 12-08)

- **What could limit several oracles at once**, checked:
  - folders: each oracle has its own `mkdtemp` folder (config, write-data, scenario copy,
    mod-list, log), so there are no shared paths, no shared lock files and nothing written in
    the install;
  - ports: random free ports were picked by binding port 0 and letting go, so two oracles of
    one process could in principle draw the same one. Now a process-wide registry never hands a
    port out twice; a port another process takes between the pick and the game's bind makes
    the game exit, and the boot is retried (3 times) with new ports;
  - environment: nothing process-wide is set (`LaptopServer`'s `FK_SCRIPT_OUTPUT` is not used);
  - CPU: one 2.1.26 headless game is one process, about one core while it runs ticks; this
    laptop has 20 logical cores.
- **`oracle.pool(fn, items, n=4)`**: runs `fn(item)` n at a time in threads, each `fn` opening
  its own Oracle; results in order, an exception returned in place of a result. Threads, not
  processes: an oracle mostly waits on its game, and no second Python (or console window) is
  started. Every game is started with `CREATE_NO_WINDOW` and each oracle kills only its own.
- `tools/oracle_pool_bench.py`: the twelve entries that are not bays, chains or mods (nine
  hourglass cases, two balancers, smelter-stack), each as the corpus admits it, settled with
  60 s windows: **serial 203 s, four at once 64 s** (3.2 times). Every entry gave the same
  windows and the same consumer count at ask both ways (8to8 7 windows, 32to32 21,
  smelter-stack 23; 16to16 14/16 at ask, 24to24 23/24, 32to16 15/16, 32to32 31/32). The bench's
  smelter-stack line reads 0/0 consumers: its rows did not meet asks.json's names in the bench's
  own count (not looked into).
- Other processes' oracle folders were in `%TEMP%` while this ran (the corpus agent's
  `fk-oracle-corpus-*`, and `fk-oracle-hands-*` / `-layouts-*` from a test run): left alone.
- **The smelter stacks** (`tools/measure_lanes_oracle.py stack`): measure_lanes' `t_stack` as a
  layout (Rory's unit from `games/v2-bench/smelter-stack-ghosts.json`, bands repeated, his
  medium poles), ore supplied free at every unit's ore belt, plates taken at every plate belt,
  coal from the east, settled; hands 1, 2 min 24 s for the three:
  - 1 unit x 13 bands, coal on a full belt: 14.989 plates/s (52 furnaces could make 16.25; the
    yellow plate belt carries 15);
  - 2 x 12, coal on a full belt: 15.0 and 15.0;
  - 3 x 12, coal from one fast inserter: 9.828, 9.817 and 15.0 (144 furnaces need 3.24 coal/s;
    one fast inserter puts 2.5 a second on a belt (rates above); the unit nearest the coal is
    full).

## End names (B18)

| End | Name | Role |
|---|---|---|
| a chest or crafting machine an inserter or loader reaches | its .fkp entity key, the netlist's end key (`c3/c0`, `geart/a/m0`); asks may also use the instance (`c3`) | an arm dropping in: consumer; picking out: driver; a machine is often both (two nets) |
| a belt tail nothing feeds / a head that feeds nothing | `<key>.in` / `<key>.out`; splitter halves `<key>.in.left`, `.out.right`, ... | driver / consumer |
| the belt end at an open port of a top-level sealed module (given the Flat) | the port key `<inst>/<port>` (`geart/pin`); `p.alias` maps the belt name to it | in port: driver; out port: consumer |

Roles come from the game: after the paste, each inserter's `pickup_position` and
`drop_position` (and each loader's container) are read and matched to the layout's tiles. A belt
end is "open" (fed by `feed`) only when no inserter drops on that tail (or picks from that head),
its net has no holder end with the same role, and its three feed tiles are clear.

## Stand-ins and sinks

- Logistic chests (requester, passive/active provider, storage, buffer) are pasted as steel
  chests at their position (`End.entity` keeps the layout's, `End.stand` says what stood).
- **Supply.** `supply(p, end)` empties the stand-in chest and keeps it topped up to 20 stacks at
  every boundary (free); `rate=` inserts that many items a second instead (fraction carried, at
  most one item). A belt or port end gets a steel chest and a loader. A machine with no consumer
  role gets its ingredients topped up.
- **Sinks (Rory 12-07).** With an ask (`cap=`, or `feed`'s `asks`, or the entity's `rate=`): at
  most the ask a second is removed at each boundary, the chest has one usable slot padded with
  the item so only `ceil(ask x 2 s) + 2` items fit above the pad; past that the inserter stops and
  the route backs up to the ends behind. An end marked `intermittent` (`sink(..., intermittent=True)`,
  and `feed`'s treatment of an end whose rate is None): connected, owed no rate, tested as not
  drawing: room for exactly one
  item of the end's item, given back only at the start of each measured window, so at most one
  item a window (1/60 items/s over a 60 s window: 0.2% of a yellow lane). Its row has
  `asked=None` and `connected`. `cap=math.inf` is a diagnostic that drains everything at every
  boundary; it is used here only for the belt-capacity tests and the 8to8 comparison.
- **Got.** Consumer chests: arrivals = drained + change in contents, summed boundary by
  boundary; driver chests: what left; machines: `products_finished` difference x the recipe's
  amounts. `connected` is "an item of that kind arrived in the window".
- **Loader geometry, re-read on 2.1.26:** an input loader facing east has its container on the
  east (in front), an output loader facing east has it on the west (behind), as `standin.feeds`'
  comment says for 2.0.77. But a loader created next to an existing chest does not see it until
  `update_connections()` is called (`loader_container` was nil); the oracle calls it and checks
  the loader's container is its chest.
- `game.get_entity_by_unit_number` returns nil for chests on 2.1.26 (the prototype lacks the
  get-by-unit-number flag); the oracle finds its entities by name and position.

## Measured (Factorio 2.1.26, no research, hands 1)

| Test | Result |
|---|---|
| boot to ready (tick 600) | 10.5 s cold (first start after a while), 1.6 s warm |
| one yellow belt, free supply, take-all sink, 60 s after 10 s warm | 15.000/s exactly, in and out |
| one fast belt, same | 30.000/s |
| yellow belt, sink capped at an ask of 6/s | 6.000/s, connected |
| yellow belt, head intermittent | 0.017/s (1 item in 60 s), connected |
| assembler 2 on gears, 2 fast inserters each side | 3.000 plates/s in, 1.500 gears/s out (asm 2 speed 0.75, 0.5 s recipe) |
| assembler 1 on copper cable | 1.0 plate/s in, 2.0 cables/s out: `products_finished` counts crafts |
| GearT sealed module alone, ports fed (asm 1 on gears) | `geart/pin` 2.000 plates/s, `geart/gout` 1.000 gears/s at a rate of 1; intermittent, gout reads connected, at most 1 item |
| 8to8 (m2m), two separate oracles, 60 s warm + 120 s | identical rows, identical start tick (O4) |
| a 60 s window of one belt | 0.9 s wall; 8to8's 300 game seconds: 3.3 s wall |

### Hourglass 8to8 (m2m), 120 s warm + 180 s counted

| Set-up | consumers (ask 0.8 each) | producers |
|---|---|---|
| free supply, sinks capped at the ask (`feed`'s default) | all eight 0.800 | p0 2.5, p5 1.4, p6 2.5, the other five 0.0 |
| producers metered at 0.8, sinks capped | all eight 0.800 | all eight 0.800 |
| producers metered at 0.8, take-all sinks (diagnostic) | three consumers take the whole 6.40/s (the highest 2.50/s), five get 0.000, not connected | 6.40/s in all (metered) |
| free supply, take-all sinks (diagnostic) | c0, c1, c2 2.500; c3-c7 0.000, not connected | p0 2.5, p5 2.5, p6 2.5 |

The take-all reading is the evidence for the spec wording: with sinks that take everything, the
three consumers nearest the belt's head each take a fast inserter's full 2.5/s (7.5/s, the whole
belt) and the five behind them get nothing, on a layout whose max-flow is 6.4 and that serves
every consumer its 0.8 when the sinks take only their ask.

### All nine hourglass cases, three routers (`python tools/hourglass_oracle.py --big --routers m2m,today,balancer`)

120 s warm + 180 s counted, one fresh oracle per case and router (24 oracles, 6 min 20 s wall in
all, boots 1.7-2.6 s, 11-21 s a case). `free` = feed's default (free supply, sinks at the ask),
`meter` = producers metered at their rate, `all` = take-all diagnostic sinks. Run before the
`intermittent` rename (no end here is intermittent: every consumer has a rate).

```
8to8    m2m      free  demand   6.4  got   6.40 ( 100%)  low 1.00 high 1.00  at ask 8/8 (1%) 8/8 (5%)  nothing 0
8to8    m2m      meter demand   6.4  got   6.40 ( 100%)  low 1.00 high 1.00  at ask 8/8 (1%) 8/8 (5%)  nothing 0
8to8    m2m      all   demand   6.4  got   6.40 ( 100%)  low 0.00 high 3.12  at ask 3/8 (1%) 3/8 (5%)  nothing 5
8to8    today    free  demand   6.4  got   6.40 ( 100%)  low 1.00 high 1.00  at ask 8/8 (1%) 8/8 (5%)  nothing 0
8to8    today    meter demand   6.4  got   6.40 ( 100%)  low 1.00 high 1.00  at ask 8/8 (1%) 8/8 (5%)  nothing 0
8to8    today    all   demand   6.4  got   6.40 ( 100%)  low 0.00 high 3.12  at ask 3/8 (1%) 3/8 (5%)  nothing 5
8to8    balancer free  demand   6.4  got   6.40 ( 100%)  low 1.00 high 1.00  at ask 8/8 (1%) 8/8 (5%)  nothing 0
8to8    balancer meter demand   6.4  got   6.40 ( 100%)  low 1.00 high 1.00  at ask 8/8 (1%) 8/8 (5%)  nothing 0
8to8    balancer all   demand   6.4  got   6.40 ( 100%)  low 0.00 high 3.12  at ask 2/8 (1%) 2/8 (5%)  nothing 4
16to16  m2m      free  demand  22.4  got  22.40 ( 100%)  low 1.00 high 1.00  at ask 16/16 (1%) 16/16 (5%)  nothing 0
16to16  m2m      meter demand  22.4  got  21.36 (  95%)  low 0.35 high 1.00  at ask 14/16 (1%) 14/16 (5%)  nothing 0
16to16  m2m      all   demand  22.4  got  21.46 (  96%)  low 0.00 high 2.00  at ask 8/16 (1%) 8/16 (5%)  nothing 7
16to16  today    free  demand  22.4  got  15.00 (  67%)  low 0.00 high 1.00  at ask 9/16 (1%) 9/16 (5%)  nothing 4
16to16  today    meter demand  22.4  got  14.50 (  65%)  low 0.00 high 1.00  at ask 9/16 (1%) 9/16 (5%)  nothing 5
16to16  today    all   demand  22.4  got  14.49 (  65%)  low 0.00 high 1.80  at ask 5/16 (1%) 5/16 (5%)  nothing 9
16to16  balancer free  demand  22.4  got  22.40 ( 100%)  low 1.00 high 1.00  at ask 16/16 (1%) 16/16 (5%)  nothing 0
16to16  balancer meter demand  22.4  got  22.40 ( 100%)  low 1.00 high 1.00  at ask 16/16 (1%) 16/16 (5%)  nothing 0
16to16  balancer all   demand  22.4  got  22.40 ( 100%)  low 0.00 high 1.95  at ask 8/16 (1%) 8/16 (5%)  nothing 4
16to4   m2m      free  demand   8.8  got   8.80 ( 100%)  low 1.00 high 1.00  at ask 4/4 (1%) 4/4 (5%)  nothing 0
16to4   m2m      meter demand   8.8  got   8.80 ( 100%)  low 1.00 high 1.00  at ask 4/4 (1%) 4/4 (5%)  nothing 0
16to4   m2m      all   demand   8.8  got   8.80 ( 100%)  low 0.59 high 1.16  at ask 3/4 (1%) 3/4 (5%)  nothing 0
16to4   today    free  demand   8.8  got   7.76 (  88%)  low 0.53 high 1.00  at ask 3/4 (1%) 3/4 (5%)  nothing 0
16to4   today    meter demand   8.8  got   7.75 (  88%)  low 0.52 high 1.00  at ask 3/4 (1%) 3/4 (5%)  nothing 0
16to4   today    all   demand   8.8  got   8.79 ( 100%)  low 0.52 high 1.19  at ask 3/4 (1%) 3/4 (5%)  nothing 0
16to4   balancer free  demand   8.8  got   8.80 ( 100%)  low 1.00 high 1.00  at ask 4/4 (1%) 4/4 (5%)  nothing 0
16to4   balancer meter demand   8.8  got   8.80 ( 100%)  low 1.00 high 1.00  at ask 4/4 (1%) 4/4 (5%)  nothing 0
16to4   balancer all   demand   8.8  got   8.80 ( 100%)  low 0.86 high 1.14  at ask 2/4 (1%) 2/4 (5%)  nothing 0
4to16   m2m      free  demand   8.8  got   8.80 ( 100%)  low 1.00 high 1.00  at ask 16/16 (1%) 16/16 (5%)  nothing 0
4to16   m2m      meter demand   8.8  got   8.80 ( 100%)  low 1.00 high 1.00  at ask 16/16 (1%) 16/16 (5%)  nothing 0
4to16   m2m      all   demand   8.8  got   8.80 ( 100%)  low 0.00 high 4.55  at ask 4/16 (1%) 4/16 (5%)  nothing 11
4to16   today    free  demand   8.8  got   8.80 ( 100%)  low 1.00 high 1.00  at ask 16/16 (1%) 16/16 (5%)  nothing 0
4to16   today    meter demand   8.8  got   8.80 ( 100%)  low 1.00 high 1.00  at ask 16/16 (1%) 16/16 (5%)  nothing 0
4to16   today    all   demand   8.8  got   8.80 ( 100%)  low 0.00 high 4.61  at ask 4/16 (1%) 4/16 (5%)  nothing 11
4to16   balancer free  demand   8.8  got   8.80 ( 100%)  low 1.00 high 1.00  at ask 16/16 (1%) 16/16 (5%)  nothing 0
4to16   balancer meter demand   8.8  got   8.80 ( 100%)  low 1.00 high 1.00  at ask 16/16 (1%) 16/16 (5%)  nothing 0
4to16   balancer all   demand   8.8  got   8.80 ( 100%)  low 0.00 high 4.55  at ask 4/16 (1%) 4/16 (5%)  nothing 12
uneven  m2m      free  demand   9.2  got   9.20 ( 100%)  low 1.00 high 1.00  at ask 8/8 (1%) 8/8 (5%)  nothing 0
uneven  m2m      meter demand   9.2  got   9.20 ( 100%)  low 1.00 high 1.00  at ask 8/8 (1%) 8/8 (5%)  nothing 0
uneven  m2m      all   demand   9.2  got   9.20 ( 100%)  low 0.00 high 2.30  at ask 4/8 (1%) 4/8 (5%)  nothing 4
uneven  today    free  demand   9.2  got   9.21 ( 100%)  low 1.00 high 1.00  at ask 8/8 (1%) 8/8 (5%)  nothing 0
uneven  today    meter demand   9.2  got   9.18 ( 100%)  low 0.99 high 1.00  at ask 7/8 (1%) 8/8 (5%)  nothing 0
uneven  today    all   demand   9.2  got   9.20 ( 100%)  low 0.00 high 2.23  at ask 3/8 (1%) 4/8 (5%)  nothing 3
uneven  balancer free  demand   9.2  got   9.20 ( 100%)  low 1.00 high 1.00  at ask 8/8 (1%) 8/8 (5%)  nothing 0
uneven  balancer meter demand   9.2  got   9.20 ( 100%)  low 1.00 high 1.00  at ask 8/8 (1%) 8/8 (5%)  nothing 0
uneven  balancer all   demand   9.2  got   9.20 ( 100%)  low 0.00 high 2.35  at ask 4/8 (1%) 4/8 (5%)  nothing 3
wall    m2m      free  demand  12.0  got  12.00 ( 100%)  low 1.00 high 1.00  at ask 12/12 (1%) 12/12 (5%)  nothing 0
wall    m2m      meter demand  12.0  got  12.00 ( 100%)  low 1.00 high 1.00  at ask 12/12 (1%) 12/12 (5%)  nothing 0
wall    m2m      all   demand  12.0  got  12.00 ( 100%)  low 0.00 high 2.50  at ask 6/12 (1%) 6/12 (5%)  nothing 6
wall    today    free  demand  12.0  got  12.00 ( 100%)  low 1.00 high 1.00  at ask 12/12 (1%) 12/12 (5%)  nothing 0
wall    today    meter demand  12.0  got  12.00 ( 100%)  low 1.00 high 1.00  at ask 12/12 (1%) 12/12 (5%)  nothing 0
wall    today    all   demand  12.0  got  11.99 ( 100%)  low 0.00 high 2.58  at ask 5/12 (1%) 5/12 (5%)  nothing 6
wall    balancer free  demand  12.0  got  12.00 ( 100%)  low 1.00 high 1.00  at ask 12/12 (1%) 12/12 (5%)  nothing 0
wall    balancer meter demand  12.0  got  12.00 ( 100%)  low 1.00 high 1.00  at ask 12/12 (1%) 12/12 (5%)  nothing 0
wall    balancer all   demand  12.0  got  12.00 ( 100%)  low 0.00 high 2.75  at ask 5/12 (1%) 5/12 (5%)  nothing 6
24to24  m2m      free  demand  48.0  got  46.49 (  97%)  low 0.49 high 1.00  at ask 22/24 (1%) 22/24 (5%)  nothing 0
24to24  m2m      meter demand  48.0  got  45.83 (  95%)  low 0.22 high 1.00  at ask 21/24 (1%) 21/24 (5%)  nothing 0
24to24  m2m      all   demand  48.0  got  46.85 (  98%)  low 0.00 high 1.39  at ask 17/24 (1%) 17/24 (5%)  nothing 3
24to24  today    free  demand  48.0  got  15.01 (  31%)  low 0.00 high 1.00  at ask 6/24 (1%) 6/24 (5%)  nothing 15
24to24  today    meter demand  48.0  got  13.49 (  28%)  low 0.00 high 1.00  at ask 6/24 (1%) 6/24 (5%)  nothing 16
24to24  today    all   demand  48.0  got  13.51 (  28%)  low 0.00 high 1.27  at ask 5/24 (1%) 5/24 (5%)  nothing 17
24to24  balancer not laid (FAILED    plates: in 3: UNREACHED p9/c0; UNREACHED p10/c0; balancer of 8 belts, )
32to16  m2m      free  demand  64.0  got  63.19 (  99%)  low 0.80 high 1.00  at ask 15/16 (1%) 15/16 (5%)  nothing 0
32to16  m2m      meter demand  64.0  got  61.64 (  96%)  low 0.70 high 1.00  at ask 14/16 (1%) 14/16 (5%)  nothing 0
32to16  m2m      all   demand  64.0  got  62.54 (  98%)  low 0.00 high 1.39  at ask 9/16 (1%) 9/16 (5%)  nothing 1
32to16  today    free  demand  64.0  got  14.99 (  23%)  low 0.00 high 1.00  at ask 2/16 (1%) 2/16 (5%)  nothing 11
32to16  today    meter demand  64.0  got  13.51 (  21%)  low 0.00 high 1.00  at ask 2/16 (1%) 2/16 (5%)  nothing 11
32to16  today    all   demand  64.0  got  13.50 (  21%)  low 0.00 high 1.27  at ask 2/16 (1%) 2/16 (5%)  nothing 12
32to16  balancer not laid (FAILED    plates: in 1: UNREACHED p2/c0; UNREACHED p3/c0; balancer of 16 belts, )
32to32  m2m      free  demand  64.0  got  63.00 (  98%)  low 0.75 high 1.00  at ask 30/32 (1%) 30/32 (5%)  nothing 0
32to32  m2m      meter demand  64.0  got  60.32 (  94%)  low 0.00 high 1.00  at ask 29/32 (1%) 29/32 (5%)  nothing 1
32to32  m2m      all   demand  64.0  got  61.16 (  96%)  low 0.00 high 1.38  at ask 21/32 (1%) 21/32 (5%)  nothing 5
32to32  today    free  demand  64.0  got  15.01 (  23%)  low 0.00 high 1.00  at ask 6/32 (1%) 6/32 (5%)  nothing 23
32to32  today    meter demand  64.0  got  13.49 (  21%)  low 0.00 high 1.00  at ask 6/32 (1%) 6/32 (5%)  nothing 24
32to32  today    all   demand  64.0  got  13.51 (  21%)  low 0.00 high 1.27  at ask 5/32 (1%) 5/32 (5%)  nothing 25
32to32  balancer not laid (FAILED    plates: in 4: UNREACHED p11/c0; UNREACHED p12/c0; balancer of 11 belts)
[exited with code 0]
```

Read off it: with sinks at the ask, the m2m and balancer layouts serve every consumer of the six
ordinary cases at its ask (to 1%), and `today` falls short on 16to16 (67%), 16to4 (88%) and the
big cases (21-31%: one yellow belt, 15/s). Metering the producers lowers some totals against free
supply (16to16 m2m 95% against 100%; 32to32 m2m 94% against 98%): a producer's ask then bounds
what it can put on; with free supply another producer can make up for one the route serves badly
(a reading of the numbers, not checked entity by entity). Take-all sinks leave 3 to 12 consumers with nothing in every case but 16to4.


## What is not done

- **Fluids**: an open pipe end's side is the one opposite its only neighbour, not the side a
  designer meant (a pipe has no direction).
- Intermittent sinks prove connection with one item, the end's first expected item only.
- **Per-lane rows.** Rows are per end and item, not per lane.
- Splitter belt ends and ports on rotated instances have no test.
- `tools/measure_lanes.py`'s drill, protos, burner-rate and stack parts are not ported (above);
  `tools/balancer_game.py` is left alone (balance is not measured).
- The judge's table shape is not written down (B8), so O5's "same shape" is matched only in
  spirit: Row(end, item, asked, got, connected).

## SPEC O1-O5 (and C2, C5): ambiguities found

1. **O2 "unlimited sinks"** contradicts A1/A4/C2. An ask is a capacity, and C2 admits a design
   when every consumer is within 5% of its ask; with take-all sinks the upstream consumers take
   more than their ask and the ones behind get nothing (8to8 above: 3 at 2.5/s, 5 at 0). Rory's
   12-07 wording, as built: every end has a rate, written or derived, and its sink takes at most
   that; an end the designer marks `intermittent` is connected, owed no rate and tested as not
   drawing (one item a window, `connected`, never short). There is no "no ask" and no
   "unlimited" state; take-all (`cap=math.inf`) is a diagnostic only. A6 ("an end with no
   figure ... is owed connection only") and P1 should use the same word.
   O2 needs those words in place of "unlimited".
2. **O2 "free supply"** at the drivers lets the upstream producers fill the belt (8to8: three
   producers at 2.5, 2.5 and 1.4, five at 0) while every consumer still gets its ask. A
   driver's row then says what it supplied, not whether the route can carry its ask alone (A4's
   first half). Testing a driver's ask needs metered supply (`supply(rate=)`) or a test per
   driver. The spec does not say which, or whether drivers' rows count for C2 (C2 names only
   consumers).
3. **C2's 5% and A7's 1%** are two tolerances. The oracle counts whole items, so a window of T
   seconds resolves 1/T items/s: 1% of a 0.8/s ask needs a window of at least 125 s. The spec
   should say the window (or that the window is chosen from the tolerance).
4. **O4 "same layout, test, tick count and game version"** is not enough to fix the result: the
   mod set (Space Age changes the recipes and loaders on offer), the force's research (inserter
   hands, belt stacking) and the absolute start tick also enter. The oracle records the mods
   (`o.game`) and the hands (`o.hands`) and starts every game at tick 600. C3's "version" should
   name these.
5. **O3 "declared ends"**: a `.fkp` layout records no nets or ends; the oracle finds them from
   the game (which arm reaches which holder) and, given the Flat, the ports. Either the layout
   should carry its ends or the oracle should always be given the Flat. Belt ends (`.in`/`.out`)
   have no netlist key at all; the spec's "belt end" (part 1) has no name in the netlist.
6. **O5 "same shape as the judge's table"**: the judge's table is not specified (B8 is open). A
   machine is an end of two nets, so a row needs the item (or the net) beside the end.
7. **O2 "bare world"** says nothing about what stands in for things the design gets from
   outside the layout: power (free here), logistic robots (requester and provider chests become
   steel chests here), and what a machine driver with nothing routed into it is given (its
   ingredients here). These choices change measurements and belong in the spec or in a named
   default.
8. **C5** compares the judge's figure with the oracle's within 5%: which oracle figure, the
   capped one (which can never exceed the ask) or a take-all one? Only a capped reading below
   the ask, or a per-end test, says anything about capacity.
