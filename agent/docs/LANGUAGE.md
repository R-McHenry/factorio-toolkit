# The factory language (`.fk`): reference

A factory file says what the factory is: its machines and its nets. Where everything goes on the
ground, the belts, the inserters and the poles are the toolkit's job; you give each machine or line
a position. This page is the reference: every construct in a row with a two-line snippet and the
chapter of `EXAMPLES.md` that uses it. Learn from the chapters; look things up here.

```
import FurnaceCell from "cells.fk"
ore = MinerRow<n=4, resource=iron-ore> @(15, 8, rot 2)                          # 4 drills, turned 180
col = Stack<cell=FurnaceCell, n=8, plate=iron-plate, ore=iron-ore> @(10, 12)   # 8 furnaces in a line
box = Chest<provider, limit=4> @(30, 40)
net ore_:   ore -> col.ore_in             # the drills' ore goes up the line
net plates: col.pl_out -> box             # the plates into a provider chest
```

## Statements

| statement | snippet | chapter |
|---|---|---|
| instance | `name = Kind<param=value, ...> @(x, y)` or `@(x, y, rot r)`: x and y are whole numbers naming a cell (a tile of the factory's plot), and the instance's origin cell (its (0, 0)) goes on that cell; `rot` turns it r quarter turns clockwise about that cell, which stays put, so a row or module that grows never moves what stood. A single machine (a chest, a pump, an assembler) is placed by the cell its centre rounds down to when it faces north: a 3x3 assembler by its middle tile, a 2x2 furnace by the bottom-right of its four, a 1x2 pump by its lower tile. It turns about that cell like everything else, so a machine with an even side moves over by a tile when turned: `f = Machine<machine=stone-furnace, ...> @(5, 5)` covers tiles 4..5 across and 4..5 down, and at `rot 1` it covers 5..6 across and 4..5 down; `p = Pump @(4, 1, rot 1)` covers tiles 4,1 and 5,1. A Literal's origin is its file's (0, 0). An instance without `@` is unplaced (nothing lays it, its nets stay unrouted) until `fk layout` places it and `--write` puts the hint on its line (chapter 9); sealed modules without `@` are placed as territories, each a cell sized to its need | 1, 9 |
| `@patch(iron-ore)` | `ore = MinerRow<n=4, resource=iron-ore> @patch(iron-ore)`: a miner row on that ore instead of a position (`@patch("iron-ore#2")` for a numbered patch). Every drill's body stands on the ore and no drill's mining area (5x5) reaches another resource; on a mixed patch with no such spot the row goes where the fewest drills do, and those are left out (a drill the game's facts give resource filter slots would be filtered to the row's resource instead; none of the game's drills has any, 2.1.24): the `mixed-patch` check line names them. With `n=auto` the count is what the patch holds. The ore comes from the terrain file the surface names (`terrain patch`, `patch.terrain.json`), never from the world | 3 |
| `net` | `net NAME: drivers -> consumers`: one belt (or pipe; one lane of a shared belt, `lanes`). A ref names an instance (`gears`), a port (`line.c_in`), a cell's port (`cols[2].pl`, `cols[*].pl`) or a Literal's named machine (`std.asm1`). Options below | 1 |
| `net ... items a, b:` | `net s items iron-plate, coal: ...`: the items declared; else what the drivers make | 7 |
| `net ... width 2:` | `net plates width 2: smelt -> users`: both lanes of its belt (15/s on yellow); `width 8` is four belts side by side, a ribbon. 1, 2 or an even number | 8 |
| `net ... lane L:` | `net su lane L: sulf -> blue.t_in`: the lane its items end on where the net ends on a belt (`L` or `R`, looking downstream); into a machine by inserter it does nothing | 11 |
| `net ... any:` | `net pass any: a_in -> m1, m2, a_out`: connected when each driver reaches some consumer and each consumer is reached by some driver (a belt passing through a module; an output split to two ends). It changes the check, not the route | 6 |
| `net ... reach / balance:` | `net ore width 8 balance: drills -> bal -> furnaces`: what reaching the consumers means, after `width` and `lane`. `reach` (`reach belt`): every driver's items reach every consumer (a plain net's own; on a wide net it asks that instead of the ribbon's one belt each). `reach lane`: both lanes of every consumer's belt. `balance` (`balance belt`): each driver's items reach every consumer in one share (what passes its belt, shared by the consumers on that stretch). `balance lane`: one share on each lane. Splitters keep left on left, so the lane modes need a side-load (a mixer). They are judged, not laid (`unreached`, `unbalanced`, `one-lane`), except through a `Balancer` piece in the chain | 8 |
| `net ... hold:` | `net fe hold: plates -> mall`: the net's route is pinned. Once it has a route in its net file (`out\design\<factory>\nets\fe.net`, where the carriers stay and where you edit them), every build lays that route as it is and searches nothing for it; the first build routes it. A held route is still judged: one that no longer joins the net's ends is `FAILED` in route.txt with its carriers standing. Taking the word off the line lets the router have the net again; `fk hold NET` does the same from the command line without the source saying so | 9 |
| `net ... END rate=R`, `END intermittent` | `net p: smelt -> box rate=2/s, spare intermittent`: what an end is owed, written on the end itself. `rate=` on any end is its figure in the ask table (`out\asks.txt`): on a consumer what it must be able to take, on a driver what it supplies, on a port what crosses it. `intermittent`: the end is owed connection only, and the net's other ends are owed their figures with it not drawing. An end with neither gets its figure from the net (the lesser of what its drivers make and its consumers need); a consumer with no figure of its own that shares its net with others is a check, and is treated as intermittent. The route and the judge size every end to this table | |
| `net ... straight:` | `net thru straight: a_in -> a_out`: the net's belt has no turn (a hand at each machine end, belts and tunnels in one line). Where no straight route fits the net fails; nothing bent is laid in its place. The word is judged on whatever carriers the net has: a route laid before the word was there is routed again when it has a turn, and a held or manual route with a turn is `FAILED` (`its route has a turn`), its carriers standing. For a net on one belt (not `width`, `split` or a `lanes` pair). After `any`, before `split` and `limited`; with `hold` in either order | 9 |
| `net ... split:` | `net blue split: req -> engine, adv`: each item of a mixed net gets a lane and a filtered inserter of its own, one net per item (`blue_engine_unit`), paired two to a belt; a full lane never stops the other | 9 |
| `net ... limited "why":` | `net l1 limited "the gates hold the loop": g1.s_out -> g2.s_in`: your design limits what goes on the net, and the string says how. It quiets `CLOG` and `no-limit` for that net and limits nothing itself; a bare `limited` works and `fk check` asks for the string (`limited-why`) | 9 |
| `net ... when COND` | `net s: s_in, src -> s_out when lw.iron-plate < 160`: a gated net; every inserter and pump of its route moves items only while COND holds, and a route with neither is switched at its trunk belt. COND is below | 9 |
| `net ... within "FP"` | `net coal: mine -> boilers within "north-lane"` (or `avoid "water^2"`): the net's route stands only on that footprint and beside its own ends (or never on it); a footprint is `fk fp`'s, in map tiles (TOOLKIT.md, Footprints). After the drivers and consumers, and after `when` | 15 |
| `net each` | `net each plates: cols[*].pl -> box`: one net per cell, cell k of the Stack with port k of the other side (a Stack's cells or a sealed module's ports), named `plates_0`, `plates_1` ..., laid as one ribbon. Both sides need the same count, neither `n=auto` | 8 |
| chained net | `net gear: gears -> wp -> red, belts`: the net runs through the piece `wp` (a module with `inout` ports, `game\routing.fk`); one net laid in segments `gear` and `gear@wp`; `sp.b -> wp2 -> red` on the next line branches one way out | 11 |
| `X.*` | `net out: mall.* -> chest`: X's free endpoints, the ones no other net holds yet | 9 |
| `lanes A \| B` | `lanes ore_ \| fuel`: two nets on one belt, A on the left lane, B on the right (looking downstream); every machine on either gets the shared belt and one inserter takes both. A net shares with one other at most; fluids have no lanes. The `.fkp` writes the belt `net=ore_\|fuel`. A pair that leaves one module's paired port for another's (a tap, no machine on the way) runs as one belt wherever the router takes it; inside a stack cell it runs straight on past the machines | 4 |
| `bundle` | `bundle ab: a, b`: a ribbon of nets you declared, belt 0 carrying `a`; they must run the same way | 8 |
| `assert` | `assert red.rate >= 9/min` (`/s`, `/h`): checked by the rate model, `PASS` or a `rate-not-met` line; `n=auto` lines are sized to meet it. `cols[2].rate` is one cell's, `cols[2].pl.rate` one port's | 5 |
| `set` | `set ins.out -> ibox: logistic=inserter<50`: a property on an object (Properties, below) | 9 |
| `seed NET "PIECE", ...` | `seed iron1 "splitter 9,30.5 S", "transport-belt 10,31 E"`: these pieces of the net stand where you put them and the router lays the rest of the net through them, a wide net too; at the file's top level, the net by its full name (`"mall/fe"`). A piece is written as a net file writes its carriers: `NAME X,Y DIR [ug=in\|out]`. The same as `fk seed` | 11 |
| `unroute NET` | `unroute coal`: discard the net's route; the build lays it again. The same as `fk unroute` | 11 |
| `dnp` | `dnp mall1, sci3.packs`, or `dnp` on an instance line: laid out and routed, not built (DNP, below) | 12 |
| `signal` | `signal A = signal-A`, or `signal stop` (the build picks one and says which) | 10 |
| `wire` | `wire level green: acc -> shed.latch.in`: one network of one colour, drivers -> consumers (Circuits, below) | 9, 10 |
| `power` | `power labs: cover field`: a power domain (Power, below) | 10 |
| `copper` | `copper load: sw.right -> labs`: a copper wire between domains or to a switch's side | 10 |
| `behave` | `behave fuel_saver on fuel_ctl { ... }`: what a control loop is meant to do (Circuits, below) | 9 |
| `import` | `import SmelterPair, AsmCell1 from "cells.fk"`: modules and kinds from another file, with the modules and kinds they are built of. `import Gears from "gears.fk"` in the world design makes a file with no module a plot | 7, 12 |
| `module` | `module NAME<p, q=default> [buffer] [box (x0,y0) (x1,y1) \| shape (x,y) (x,y) ...] { ... }`: a reusable part written like a factory; its area a box or a polygon about its origin cell (Modules and Areas, below) | 6 |
| `box` | `module IronLine box (-16,-24) (11,11) { ... }`: an area as its first and last cells about the thing's origin cell, which may stand anywhere inside or outside it (this one is 28 wide and 36 tall, the origin 16 cells in from its west side). On a module line, an instance line (a plot's area) or a file's top level. Inside, hints are the module's own cells as anywhere; a pinned port names its cell there too (`@(-16, -24, n)` is the north side of the box's north-west cell). the old `size` of W columns and H rows is gone: write `box (0,0) (W-1,H-1)` (Areas, below) | 6 |
| `port` | `port NAME : in\|out\|inout ITEM [\| ITEM2] @side[L\|R]` or `@(x, y, side[L\|R])` inside a module (Modules, below); after the side, `rate=R` (what crosses it) or `intermittent` (joined, owed no rate), not both | 6 |
| `stack` | `stack c_in -> c_out, p_out -> p_in` inside a cell: pairs each NEAR port with its FAR port (Stacks, below) | 6 |
| `keep-out` | `keep-out "water^2 + box:400,-200,459,-181"` at the top of a factory's file: nothing the build lays stands on that footprint (map tiles). Not inside a module: a module's inside keeps to its `shape` | 15 |
| `kind` | `kind Plastics = Machine<entity=chemical-plant, recipe=plastic-bar>`: a name with defaults; `kind CopperCell = FurnaceCell<plate=copper-plate, ore=copper-ore>` a kind of a module. The instance's own parameters win. At the top of a file; not of `Literal` or `Bus`, not inside a module, no loops | 6, 7 |
| `tiers` | `tiers Assembler: assembling-machine-1, assembling-machine-2, assembling-machine-3`: what `machine=auto` may pick for that kind, the first the default; every entity on a line has the same size, energy and fluid boxes | 5 |

A module instance's machines are named with a dot (`left.smelt`); a Stack's cells are `line/0`,
`line/1` in reports, `line[0]` in source. A refusal is not a check: a design the language can't
take stops `fk check`, `fk rates` and the build with one error line naming the file, the line and
the fix.

## Instance parameters

| on | parameter | what |
|---|---|---|
| any instance | `duty=0.5` | caps it: a machine that runs only part of the time (chapter 12's mall) |
| any instance | `dnp` | laid out, not built |
| a machine or row | `modules=speed-module`, `modules=productivity-module\|speed-module` | every slot, or slot by slot; the paste asks for them and `fk rates` counts their speed, productivity and quality (a quality module's products come out at several qualities, each its own item: see Quality below). Slots: assembling-machine-2 2, -3 4, electric-furnace 2, chemical-plant 3, oil-refinery 3, electric-mining-drill 3, pumpjack 2, lab 2, beacon 2 (chapter 6) |
| a machine | `entity=assembling-machine-3@legendary`, `recipe=iron-gear-wheel@rare`, `modules=quality-module-3@epic` | an entity, recipe or module at a quality: see Quality below |
| a machine or row | `beacons=8`, `beacon=speed-module-3` | the beacons that reach it when the layout can't say (a row, beacons placed in another module), and what `cover_beacons` lays for it; a placed `Entity<name=beacon, modules=...>` within 3 tiles of a machine's box counts by itself (chapter 6) |
| a machine | `when COND` | the machine runs only while COND holds (chapter 9) |
| a machine | `guard` | its inserters take only its recipe's ingredients, from a red wire the machine drives; every inserter filters, plain ones too (`cannot-filter` only for a hand the catalog gives no filter slots) |
| a machine | `fill=50` | = `set NAME.out -> CHEST: if=ITEM<50` and `set NAME.in: if=ITEM<50` on the chest's red wire: the machine stops at most one craft past N, no robots |
| a row | `inserter=inserter`, `inserter=any` | plain hands, or the lowest hand the network can build, raised by the `hands` step where the flow needs it (the default; with no stock read, the build script's `read_surface(..., unread={"hand": ...})`, else the build stops and says so); `inserter=fast-inserter` means fast and nothing else. On a single machine, `inserter=` names the hand at each of its ends: the router's short hands there become that inserter and stay the design's; a long-handed one the route needs stays, with a `named-hand` line |
| a sealed instance | `box (x0,y0) (x1,y1)`, `gap N`, `retired`, `temporary until ...` | its area about its origin (a plot's ground), tiles kept free round it, its lifecycle (chapter 12) |
| any kind | `cb.FIELD=`, `bp.FIELD=` | any setting of any building, as the game's blueprint names it (Circuits, below) |

## The library

The language has a small core, and the everyday kinds are source you can read and change: the
**prelude** (`game\prelude.fk`, over the toolkit's) names the kinds every file gets; your
**`game\cells.fk`** holds the cells your lines are made of (chapter 7 lists them, and a test keeps
that list equal to the file); **`game\routing.fk`** holds pieces for steering the router.

### Core kinds

| kind | what | belts |
|---|---|---|
| `Machine<entity, recipe>` | one machine of any crafting building: `Machine<entity=centrifuge, recipe=uranium-processing>`; `machine=` is the same as `entity=`; a furnace may take `ore=` for `recipe=`; a burner takes `fuel=`, required where more than one fuel fits (a stone furnace: `fuel=coal`, `wood`, `solid-fuel`, ...; without it: `fuel= is required: the fuel its stone-furnace burns, from ...`), taken as it is where only one does (a biochamber's nutrients). Size, power, fluid boxes and rates come from the game's data; a recipe with a fluid the building has no box for is refused (`no-fluidbox`). An ingredient or fuel that spoils comes out of the machine as what it spoils into, so the machine may drive that item at 0/s (a biochamber drives `spoilage`, a bacteria cultivator `iron-ore`); give it a net that carries only that item and every other hand out of it leaves the item behind (Spoilage, below) | the router lays its inserters and pipes (chapter 6) |
| `Entity<name=...>` | any building that moves no items: a lamp, a speaker, a display panel, a beacon, a solar panel, a radar, a roboport on a wire. Placed, powered and wireable; a crafter is refused (write `Machine`) | none (chapter 9, 10) |
| `Balancer<belts=4>` | a belt balancer, belts in on its west edge (`bal.i0` north) and out on its east (`bal.o0` north), `@(x, y, rot r)` turned as any Literal (rot 1: the flow heads south). `belts=` 2, 4 or 8; `mix`: a lane mixer on each output (`balance lane` holds); `small`: log2 N columns of splitters, balanced but not throughput-unlimited (without it, any k inputs can fill any k outputs); `tier=red|blue|turbo`. Laid by the router once, each a template: 4 belts are 17x6 tiles (6 splitters), with `mix` 26x15; 8 belts 39x14 and 50x31. In a chain, `net ore width 8 balance: drills -> bal -> furnaces` is `ore` (the drills dealt to its inputs, a ribbon) and `ore@bal.o0` .. `ore@bal.o3` (one net per output belt, the furnaces dealt to them in order); fewer consumers than outputs is `balancer-spare` | its inputs' and outputs' nets |
| `Chest<provider, limit=4>`, `Chest<requester, item=iron-plate, rate=2/s, request=400, max=>`, `Chest<storage>`, `Chest<plain>` | a logistic chest, the robots' end of a net (`plain`: an iron chest off the network). `limit=` the slots it fills; `rate=` what the robots bring a second (the model's bound); `request=` how many it asks for; a requester takes several items (`item="iron-plate,copper-plate"`) and `trash` sends back what it no longer asks for. A requester can drive a net; a provider or storage chest is only a net's end. `chest=` picks the entity for any role: `Chest<provider, chest=active-provider-chest>` is an active provider (robots empty it into storage), `Chest<plain, chest=steel-chest>` a steel chest. `Chest<infinity, item=iron-ore, rate=45/s>` is a god-mode source where things are free (the lab, chapter 13): the stand-in for a mine or a feed that the design itself declares, so the paste lays it and the diff knows it; `rate=` bounds the model | an inserter (chapter 1, 2) |
| `Lab`, `Lab<rate=2/min>` | one lab, its inserters laid like an Assembler's | inserters (chapter 2) |
| `Pole`, `Pole<pole=small-electric-pole>` | one pole, pinned, for a cell packed so tight that its pole's tile is part of the design; the power step keeps it and adds the rest | none (chapter 11) |
| `Roboport` | one roboport, 4x4; it takes robots from a net by an inserter (`net load: chest -> port`); `cover_robots` counts it | an inserter (chapter 2) |
| `MinerRow<n, resource>` | n electric drills facing a belt between them, 3 tiles a pair, 7 tall; `drill=burner-mining-drill, fuel=coal` burner drills with a fuel belt (a burner drill needs its `fuel=`). On uranium each drill takes acid: the library's `AcidDrillCell`. In a cell whose frame its belt would leave it lays no belt and drops onto the cell's through-belt | the ore leaves at the row's head (chapter 3) |
| `OffshorePump<rate=1200/s>` | water from the lake; it stands on the shore, open to the water (`rot 3` faces west, water west of it) | pipes (chapter 10) |
| `Boiler<fuel=coal>` | `fuel=` is required (any chemical fuel); 3x2, water in and out at its short ends, steam out of its north side (rot 0), coal by an inserter; 60 steam/s on 0.45 coal/s | pipes (chapter 10) |
| `SteamEngine` | 3x5 standing, steam at both short ends; 900 kW on 30 steam/s, two per boiler | pipes (chapter 10) |
| `Pumpjack<n>` | crude oil. A machine that makes several fluids (`Refinery<recipe=advanced-oil-processing>`) puts each on the net whose consumers take it | pipes, one per fluid |
| `Reactor<read=temperature, signal=S>`, `HeatExchanger`, `SteamTurbine` | nuclear power (a reactor burns the one nuclear fuel, a uranium fuel cell, with no `fuel=`): a reactor heats the exchangers it touches (`net heat items heat: reactor -> hx`, no route), 10 MW each, 103 steam/s for 1.7 turbines | pipes, an inserter for the cells |
| `Reactor<machine=heating-tower, fuel=spoilage>` | a heating tower: any chemical fuel, named by its required `fuel=`, at up to 40 MW (160 spoilage/s), 100 MW of heat; the end of a spoilage belt (Spoilage, below) | an inserter for the fuel |
| `InfinityPipe<fluid, rate=>` | a fluid from nowhere: a stand-in where things are free (the lab); in the base the fluid comes from a net | pipes (chapter 6) |
| `Pump<fluid=lubricant>` | one pump, 1x2, ending two nets: `net a: x -> pm` in at its back, `net b: pm -> y` out at its front (rot 0 pushes north). A pipe segment past 320x320 tiles carries nothing (`pipe-too-long`); a pump starts a new one; in a chain, routing.fk's `InlinePump` | pipes |
| `Constant<signals="S=N, T=M">`, `Decider<if, out>`, `Arithmetic<calc, out>` | combinators (Circuits, below) | wires (chapter 9, 10) |
| `Literal<file="x.json">` | entities exactly as given: a blueprint string (`.txt`), JSON `{"bp": "0e..."}`, or an entity list `[{"name": "roboport", "x": 2, "y": 2, "direction": 0}]`, each setting itself (`"request"`, `"recipe"`, `"config"`, `"control_behavior"` and the game's other fields, kept as its `cb.`/`bp.` settings; a field the build writes itself, like `"tags"`, is a `literal-dropped` line). Its frame is its entities' box. `fk capture` writes one from anything built (Literals, below) | none (chapter 13, 14) |
| `Bus<belts=4, length, item, load=s11, tap=n26\|s33>` | a bus: `belts` belts of one item running east at rot 0, loads and taps as ports (A bus, below) | one belt per port (chapter 8) |
| `AsmRow<n, recipe>`, `SmelterRow<n, recipe, fuel>`, `LabRow<n>`, `SmelterArray<n, recipe, fuel>`, `CircuitStack<n>` | rows the toolkit lays for you (a row of stone or steel furnaces names its `fuel=`; electric furnaces take none). Each has a library cell that replaces it, and `fk check` names it (`row-cell`); new lines are Stacks of cells. A row is counterflow: its belts attach at its head, the west end at rot 0 | at the head (chapter 1, 3, 5) |
| `TurretRow<n, ammo=firearm-magazine>` | n gun turrets taking ammo from a net (a sink) | an inserter each |

### The prelude

| kind | is |
|---|---|
| `Assembler`, `Furnace`, `ChemPlant`, `Refinery` | `Machine`s: an assembling-machine-1, a stone furnace on coal (the prelude says `fuel=coal`), a chemical plant, an oil refinery on basic oil processing. `Assembler<recipe=gear, machine=assembling-machine-2>` changes the building |
| `Buffer` | `Chest<plain, hold, chest=steel-chest>`: a chest that is a buffer (Buffers, below) |
| `Void` | `Chest<void>`: a buffer that can only be dumped into, on lava or off a platform's edge; never built (Voids, below) |
| `PowerSwitch`, `Accumulator<read=S>` | for power domains (chapter 10) |
| `RobotCounter` | a roboport that puts its robots on its wire: `signal-X`/`-Y` logistic free/total, `signal-Z`/`-T` construction, `signal-R` roboports |
| `ColourLamp` | a small lamp that takes its colour from `signal-red`, `-green`, `-blue` |
| `Alarm` | a programmable speaker: a siren heard everywhere and an alert on the map; give it `cb.circuit_condition` and its own `alert_message` |
| `Display` | a display panel, always shown, on the map too; give it `bp.text` or `cb.parameters` |

The last four are `Entity` with raw settings. The prelude's `tiers` lines: `Assembler` and
`AsmRow` (the three assemblers), `Furnace`, `SmelterRow` and `SmelterArray` (stone, steel),
`CircuitStack`. A kind or tiers line of the same name in your file wins for that file, in your
`game\prelude.fk` for the run.

### Your `game\routing.fk`

| piece | what | ports |
|---|---|---|
| `Waypoint<item>` | one belt, 1x3: the net passes here | `i`, `o` (inout) |
| `Merge<a, b>` | two belts into one by a splitter; each item stays on its lane | `a`, `b` in, `o` out |
| `Split<item>` | one belt into two by a splitter | `i`, `a`, `b` (inout) |
| `InlinePump<fluid>` | one pump in a pipe, 1x2: `net lub: oil -> pp -> engines` | `i`, `o` (inout) |

They run north to south; `rot 1` turns one to run east to west, `rot 3` west to east. A chained
net's middle stages are such pieces (`net gear: gears -> wp -> red`), one net laid in segments
that the route step's `chain` line and `fk status` show together. Merge is not a chain piece: it
joins two nets.

## Quality

An item at another quality is another item. `iron-plate` is the normal plate and `iron-plate@rare`
the rare one; `iron-plate@normal` is the same as `iron-plate`. Write the quality straight after
the name, with no space, anywhere an item goes: a net's `items`, a chest's `item=`, a filter, a
port. Fluids have no quality.

- `Chest<provider, item=iron-plate>` takes normal plates only: a rare plate on its net goes
  nowhere, and `fk rates` says so.
- `recipe=iron-gear-wheel@rare` crafts with rare plates and makes rare gears; the paste sets the
  recipe's quality. A recipe whose ingredients are fluids (casting, oil) has normal quality only.
- `entity=assembling-machine-3@legendary` is a legendary machine: crafting speed x1.3, 1.6, 1.9 or
  2.5 from uncommon up. `modules=quality-module-3@legendary` is a legendary module (6.25% quality).
- A machine with quality modules makes its products at several qualities: with 10% quality, 90%
  stay at the recipe's quality, 9% go one tier up, 0.9% two, and so on (the game's
  `get_roll_chances`, read on 2.1.25). Speed modules take quality away (-2.5% each at Q3, through
  beacons too); the total never goes below 0, and quality never goes down. A roll stops at the
  highest quality your force has researched.
- Labs take packs at any quality.

`fk quality ITEM RATE` plans the loop that turns normal ingredients into a quality item (TOOLKIT.md).

## Counts the build chooses: `n=auto`, `machine=auto`, `modules=auto`

| | |
|---|---|
| `Stack<cell=FurnaceCell, n=auto>`, `MinerRow<n=auto>`, a row `n=auto` | the `size` step gives it the fewest cells or machines that meet the surface's `target` lines, the factory's `assert` lines and what its consumers take (a net it drives, a chest or labs with a `rate=`); `n=auto 4..30` bounds it; `out\size.txt` says what each count serves (chapter 5). A `MinerRow<n=auto> @patch(RES)` takes its count from the patch instead: the most drills, within the bounds, standing on the ore with their mining areas off every other resource, laid along the patch's long axis; `size.txt` says what the patch gave. Several rows for a wide patch are yours to write |
| `built=8`, `built=auto` on a Stack | 12 cells laid out, 8 built (DNP, below), or as many as the targets take |
| `machine=auto` | picks from the kind's `tiers` line; one choice for every copy of a cell |
| `modules=auto` | no modules, speed or productivity where the recipe allows; the cheapest pick in raw resources that meets every target (`size(d, payback="2h")` in the build script also counts what it draws over two hours) |
| `size`, `does-not-fit` | a line that can't meet what is asked; a sized line past its plot or into another frame (the build stops at `place` when entities would overlap) |

Lines grow from their head, so leave them room. Counts sized to a rate balance a net exactly, so
`fk rates` may name either side of it as what binds.

## Laid out, not built: `dnp`

`gears = Assembler<recipe=iron-gear-wheel, dnp> @(25, 13)`, `dnp mall1, sci3.packs`, or
`Stack<..., built=8>`. A DNP piece keeps its place and its routes, so nothing moves round it; it
is not built and makes, takes and asks for nothing. `out\route.txt`: `dnp N entities laid but not
built`. It is how a staged build takes something down too: a built thing on a DNP piece is
ordered out by the next apply, and robots take it up. `fk dnp FILE INST` writes the line (`--off`
takes it off).

## Modules

```
module GearRib box (0,0) (15,9) {
  port iron : in iron-plate @w        # plates in at the west edge
  port gear : out iron-gear-wheel @e  # gears out at the east edge
  g = Assembler<recipe=iron-gear-wheel> @(5, 4)
  net fe: iron -> g
  net g: g -> gear
}
```

| | |
|---|---|
| sealed | a module with `port` lines or a declared area (`box`, `shape`) is sealed: its nets are its own, and the only way in or out is a port; a crossing elsewhere is `crosses-frame`; a machine or belt past the frame is a `FRAME` line. Its inside routes once and is stored (chapter 11). A level (the top of a file, or one sealed module) that routes more than 60 nets is `flat`: seal a sub-unit |
| `port NAME : in\|out\|inout ITEM [\| ITEM2] @side[L\|R]` or `@(x, y, side[L\|R])` | a lane of one belt end on the frame's edge (it takes no tile): `item \| item2` the two lanes, the same item twice one item on both lanes; pinned, it is the edge of a cell: `@(5, 9, s)` is the south side of cell (5, 9), a cell of the module's own frame that lies on its south side (any other cell is a syntax error); with the side alone (`@s`) the build picks the cell facing what it connects to; the belt crosses from the tile outside to the tile inside. `inout` is a pass-through for a chain piece. A net names a port only in the module that declares it; from outside it is `inst.port` |
| fluid port | `port gas_in : in petroleum-gas @(5, 9, s)`: one pipe across the edge, one fluid, `in` or `out`, no lanes (chapter 6) |
| wire port | `port gear_ctl : wire red\|green @(7, 0, n)`: a circuit connection point on the frame's edge, placed and turned as an item port is. Inside, it is a wire named `gear_ctl`: `when gear_ctl.S < N` on a machine or a net, `wire gear_ctl red: a -> b` to join more ends to it. From the parent, `inst.gear_ctl` is an end of any wire of its colour, and the two wires are one network (Circuits, below; chapter 9) |
| width | a port is as wide as the belt inside carries its item: both lanes there make it a both-lane port (15/s on yellow) |
| parameters | `module FurnaceCell<plate, ore=iron-ore> box (0,0) (6,2)`: a parameter without a default is required. `$p` stands for its value wherever a word may stand (a port's item, a net's `items`, a parameter value, a signal, a `set` value, inside a quoted string: `if="green.$in < $lo"`), never for an instance, net or port name, a position or an area. Values are words, numbers or lists; `ins=a\|b` is a list, `$ins[0]` one item of it; there is no arithmetic (chapter 6, 7) |
| `duty=`, `dnp` | every module takes them; any other parameter it doesn't declare is refused |
| `buffer` | `module LoopEnd buffer box (0,0) (0,2) { ... }`: its ports are a buffer's ends (Buffers, below) |
| overlap | two sealed frames may overlap: an `overlap` warning (declared frames that share tiles warn too, while the hulls don't meet), and the shared tiles are both modules' to route on; `place(d, overlap=[("a", "b")])` in the build script says a pair is meant (compaction): a line in place of the warning, and `overlap-clash` per tile both lay an entity on |
| `shape` | `module Mod shape (0,0) (23,0) (23,11) (15,19) (8,19) (0,11) { ... }`: the area as a closed polygon where `box` stands, its corners cells about the module's origin cell, in any quadrant; a cell is in the frame when its centre is on or inside the polygon through the corner cells' centres, so every corner and every cell an edge passes through the middle of is in, and the rest of its box is the parent's ground. a pinned port names a cell on the shape's boundary: `@(12, 0, n)` is its outermost cell in column 12 on the north side, and a cell that is not that one is a syntax error; a self-crossing or flat polygon is `bad-shape` and the module is read as its box. `@(x, y, rot r)` turns the polygon about its origin as it turns a box (chapter 6) |
| the frame read | a sealed module's frame is read in three steps, each refining the last: the **hull** it achieved when it was last built (`out\frames.json`, written by the build: its machines and belts, one tile around, clipped to the frame it was built in; dropped when the module's inside changes), else the **territory** `fk layout` assigned the instance (`out\territories.json`), else the declaration. The parent's layout and build read the hull, so what a module leaves free is its parent's ground; `fk layout FILE MODULE` lays the inside out in the declared or assigned frame; `fk explain FILE INST` prints frame, territory and hull as rows of `#` and `.` (chapter 6) |
| `fk explain FILE INST` | an instance as its entities and nets, with its box; a module's internals are its own and a parent change never re-routes them |

### Areas: a box about the origin

Every area is a box (its first and last cells) or a shape about its thing's origin cell, and the
origin may stand anywhere inside or outside it. `@(x, y, rot r)` puts that origin cell at (x, y)
and turns the area about it; nothing is placed by a corner, and no area is written as a width and
height. A box from the origin is the plain case:

```
module Cell box (0,0) (6,2) { ... }          # 7 x 3, its origin its north-west cell
```

A box round the origin keeps a machine's middle on it, so a turn spins the module in place:

```
module Hub box (-3,-3) (3,3) {                # 7 x 7, the origin its middle cell
  port fe : in iron-plate @(-3, 0, w)         # the west side's middle cell
  a = Assembler<recipe=iron-gear-wheel> @(0, 0)
  net f: fe -> a
}
h = Hub @(20, 20, rot 1)                      # turns about cell (20, 20): the box stays put
```

A box wholly behind the origin, and a design that stands in negative cells:

```
module Tail box (-11,-9) (0,0) {              # the origin is the south-east cell
  port fe_in : in  iron-plate      @(-8, -9, n)
  port g_out : out iron-gear-wheel @(0, -7, e)
  g = Assembler<recipe=iron-gear-wheel> @(-8, -6)
  net fe: fe_in -> g
  net gw: g -> g_out
}
t   = Tail @(-60, -40)                        # covers cells -71..-60, -49..-40
src = Chest<requester, item=iron-plate, rate=1/s> @(-68, -55)
net feed: src -> t.fe_in
```

A plot's area is a box in the factory's own cells about its origin too, so a factory can reach
behind it: `place base = base origin 80,80 rot 0 box -40,-40 39,39`, or on the root design's line,
`base = Base @(80, 80) box (-40,-40) (39,39)`. The old `size` line (W columns and H rows from the
origin) is refused wherever it was written, with the line to write: `box (0,0) (W-1,H-1)`.

### Stacks: a line of cells

```
module Cell box (0,0) (8,2) {
  port f_in  : in  iron-plate      @(1, 2, s)       # the feed: in at the south edge,
  port f_out : out iron-plate      @(1, 0, n)       # on to the next cell at the north edge
  port g_in  : in  iron-gear-wheel @(7, 0, n)       # the product: from the cell beyond,
  port g_out : out iron-gear-wheel @(7, 2, s)       # back toward the head
  stack f_in -> f_out, g_out -> g_in
  a = Assembler<recipe=iron-gear-wheel> @(4, 1)
  net f: f_in -> a, f_out
  net g: g_in, a -> g_out
}
line = Stack<cell=Cell, n=12> @(0, 4)
net fe:  feed -> line.f_in
net out: line.g_out -> box
```

| | |
|---|---|
| a cell | a sealed module whose ports come in pairs on opposite edges; `stack NEAR -> FAR` pairs a port on the edge toward the head with the one opposite at the same tile. One cell's FAR meets the next one's NEAR and the net between them lays nothing. Inside, each belt runs straight across, one inserter per machine (chapter 6) |
| `Stack<cell=CELL, n=N, head=HEAD>` | N cells edge to edge, growing toward the FAR edge, an optional head before the first (a head has a FAR port of each pair). The head, else cell 0, stands at the Stack's origin, and the cells grow from there whichever way the FAR edge faces, so raising n never moves the first cell (5.1; before, a Stack growing north or west put cell 0 farthest out). Every other parameter goes to the cells; `cell=` may name a kind of a module (chapter 7) |
| `line.P` | the head's port P; with no head, the first cell's NEAR port P or the last cell's FAR port P. The last FAR ports are ends: nothing need come out of them |
| `line[2].P`, `line[-1].P`, `line[*].P` | one cell's port, the last cell's, every cell's (one net with all of them, or `net each`); `[k]` follows a Stack only, `[*]` only in a net (chapter 8) |
| fluid pairs | `stack acid_in -> acid_out` runs one pipe through each cell (`AcidDrillCell`, chapter 6) |
| drills | a drill drops its ore on the tile in front of it, so a cell's through-belt over that tile takes it with no inserter (`DrillCell` 3x4, `DrillPair` 3x7); a drill whose drop tile is a chest or machine of its net feeds it straight |
| a two-item port | `port f_in : in iron-ore \| coal` is a `lanes` pair: two nets may feed its two lanes, one item each, and the module's own `lanes` line inside is enough |
| cells within cells | a cell may hold a Stack (`SmeltColumn`); the outer Stack's `n=auto` counts its cells, the inner takes a number. Where the foot splits into a column, the column gets half of what reaches it (chapter 8) |
| `Pole` | pinned where a cell is so tight no other tile reaches its inserters; a straight belt tunnels under it (`blue6.fk`, chapter 11) |

On a short line the cells nearest the feed run full and the last ones get what is left, and
`fk rates` says so cell by cell (chapter 6's furnace column).

## Nets: the rules

- A machine is on at most one net per item and direction, except that a single machine may
  take one item from several nets, each carrying only that item (`CircuitCell`'s circuit
  assemblers take cable from two cable assemblers). `two-nets` says where this is broken.
- Several drivers join a net on one belt: the first driver's belt runs to every consumer and
  each other driver joins it where that is cheapest, side-loaded onto it, into the back of a
  belt nothing feeds, or by an inserter straight onto it (the route line says `lane search (N
  drivers on one tree: ...)`). Several consumers split off it; the router lays the splitters. A
  net that carries more than one lane (7.5/s on yellow) is laid on both lanes of its belt: its
  drivers fill one lane and then the other, and both lanes run to every consumer; `width 2` asks
  for it outright. One driver brings one lane, except a two-sided MinerRow. A net added to later
  (a new driver in the next build) joins what stands the same way.
- Two or more items on one net is a **sushi** net: it runs while each item comes no faster than it
  is used (`CLOG` otherwise); into a machine it must take every item (`SUSHI_SINK`); into a chest
  the chest goes best without `limit=` (`SUSHI_LIMIT`) with the limit at each maker. One inserter
  from the source straight into each sink can't clog. Chapter 9 has the loop that works.
- Two single-item nets feeding the same machines on two belts are the case for `lanes`
  (`could-pair`); `SmelterArray` and `CircuitStack` side-load two nets onto their own feed belts
  and want them apart.
- A **ribbon** (`net each`, `bundle`, `width 8`) is laid as one: belts adjacent and in order, turns
  nested, each belt going under only what blocks its own line with a tunnel of its own (a tunnel
  reaches as far as the fastest tier the route call's `ug=` allows: yellow 5, red 7, blue 9, turbo 11; `ug="any"` follows the `allow` list of a `tier` step before the route), each
  belt joining and leaving from the side. A ribbon that finds no path is reported unrouted, every
  net of it. Refused: nets running different ways, a net in two ribbons, a fluid net, a `lanes`
  pair, a bus, a bundle of one, an odd width (chapter 8).
- A ribbon deals its drivers out, one belt each, so `width 8` alone joins each driver to one belt's
  consumers. `reach` or `balance` on it asks more, and says where it isn't met; a `Balancer` piece
  in the chain (`drivers -> bal -> consumers`) meets it. Inserters take from both lanes, so belt
  balance covers most uses; a row of inserters drains the near lane first, which is what
  `balance lane` and a `Balancer<..., mix>` are for. The judge follows one unit of each driver's
  items with every splitter halving it (no back-pressure): a balancer's split.

## Buffers

```
b = Buffer                          # a steel chest; Buffer<chest=iron-chest, bar=20, item=>
net ore_: drills -> b               # BUFFER b: +60.0/min iron-ore (filling: in 60.0, out 0.0)
net feed: b -> smelt                # draining when smelt takes more than the drills bring
```

A buffer is a role: one net fills it, another drains it. The rate model treats it as an unlimited
supply to the nets it drives and an unlimited sink to the nets that feed it, and gives what it
gains or loses a minute as a `BUFFER` line. `module NAME<p> buffer box (0,0) (2,4) { ... }` makes a
module whose ports are a buffer's ends (its inside is yours; it needs ports). A buffer never gets
`no-taker` or `no-rate`; a buffer whose nets are all `limited` gets no `SUSHI_LIMIT`; a sushi net
with a buffer on it gets no `SUSHI_SINK`; `CLOG` stays. A buffer fed by an unbounded source fills
without end on paper unless that net is gated (`when`): then the gate tops up what goes out and the
line says `steady` (chapter 9).

**The amount.** `when W.ITEM < auto` on a sushi gate works the number out from the netlist: every
machine on the loop that takes ITEM adds 40 s of its take, and at least two crafts; `fk check`
says it (`advice gate-auto`). A condition may compare with a module parameter (`< $amount`). A
mall whose recipes change by circuit fixes none in the netlist: write the amount. `auto` on a
machine's own `when` is refused.

## Voids

```
v = Void @(20, 10)                  # on a lava tile, or empty space off a platform's edge
net waste: crusher -> v             # Void<item=stone> takes only stone
```

A `Void` is a buffer that can only be dumped into: the end of a net where items are destroyed.
The build lays it out and routes to it as a 1x1 chest, so belts and inserters reach it, but it
never builds the chest (it is `dnp`). The inserter that feeds it drops onto the bare tile, and on
lava (or lava-hot), or on empty space off a platform's edge, the game destroys every item it
drops, at the hand's full rate: 2.4 a second for a burner inserter up to 40 for a stack
inserter (measured). On any other ground the first item lands and the hand stops: `fk build`'s
`void-ground` line says so when the terrain shows the Void on plain ground, water or a cliff. The
rate model takes a Void as an unlimited sink. Nothing takes from it: a net it drives is
`cannot-carry`. It takes `item=` only (`a|b` for several). In a hand file, `void X Y` is the
same end: an inserter dropping there is meant, so `fk hand check` gives no `VOID` line for it.

## Spoilage

```
net s  items yumako, yumako-mash, nutrients, spoilage: s_in, a -> a, s_out   # a sushi loop
net sp items spoilage: sp_in, a -> sp_out                                     # a's spoilage belt
tw = Reactor<machine=heating-tower, fuel=spoilage>
```

What spoils in a machine comes out with its products. A machine that drives a net carrying only
what it spoils into gets a hand onto that net filtered to it, and its other hands are filtered to
leave it behind: above, `a` puts its mash back on the loop and its spoilage on `sp`. Without such
a net its spoilage goes out on a product net that lists `spoilage`, and stays in the machine when
none does, until its output is full and it stops: `fk check` says `no-taker`.
A chest of a spoiling item holds its spoilage too: filter the hand that loads from it (`set
src.out: filter=nutrients`). The rate model leaves spoil times out: what spoils is a 0/s product,
and a buffer or loop is taken to hold enough (bacteria that spoil into ore on a belt stay bacteria
on paper). Chapter 16 has a sushi loop with a spoilage belt and a loop of iron bacteria.

## A bus

```
bus = Bus<belts=4, length=54, item=iron-plate, load=s11, tap=n26|s33> @(0, 10)
net iron1: smelt -> bus.load1          # a smelter line loads the bus
net fe:    bus.tap1 -> gears, belts    # a tap feeds machines
```

| | |
|---|---|
| frame | `belts` + 2 tall: the belts are rows 1..4, rows 0 and 5 where the ports' belts meet it. A port is a side of the bus's own frame and a tile along it from its head: `s11` a load on its right (the south at rot 0) at x 11, `n` its left, at any rot (5.1; before, a compass side of the frame the bus stands in, `e`/`w` for a bus running south or north). Nets name the ports in order: `bus.load1`, `bus.tap1`, `bus.tap2` |
| staircases | a load merges into every belt by a staircase of splitters, one per belt, filling the far belt first; a tap takes from the far belt first. Each staircase takes `belts` tiles along the bus beside its port; no two ports share one |
| the router | lays the belts to a load and from a tap, never the bus itself; a port no net names keeps its staircase |
| the model | the bus is a net of its own, named as the instance, a pool: what the loads bring is what the taps share. In the game the first tap along the bus takes its fill first, and a load after a tap never reaches it (`partly-connected`) |
| connection list | `Bus<belts=4, item=iron-plate>(in1: smelt.plate, fg: gears.iron, fb: belts.iron)`: each entry a named net in port order, direction from the netlist. `in1..in{belts}` is a mouth (the belt's own end at the head); every other entry is a staircase standing in front of what it connects to, on the bus's north side at rot 0. `left NAME:` / `right NAME:` choose a one-lane underground tap (`dual` the belt strap). A tap before any load is `tap-too-early` (chapter 8, `bus4ribs.fk`) |
| `fk contract FILE` | every sealed module's ports with the rate each needs and gets (chapter 8, 12) |

A yellow belt carries 15/s on its two lanes; a line that puts its plates on one lane brings 7.5/s
to a load (the routed rates' `too-thin` note says where a lane is full). A second item is a second bus beside it.

## Circuits

Wires, conditions and limits are written like nets; the build lays them and pastes them with the
rest, and the next build writes a changed one onto what stands.

### Properties on objects: `set`

```
set belt.out -> bbox    : logistic=transport-belt<200   # a stock limit: only the hand into bbox
set ins.out -> ibox     : if=inserter<50                # the same on the chest's own count (a wire)
set belt.out            : logistic=transport-belt<200   # every hand that takes belts out
set ins                 : logistic=inserter<50          # the machine itself (stops crafting)
set s                   : read=hold-all                 # a net's belt, read whole by its wire
```

| selector | what |
|---|---|
| `NAME` | the instance's buildings (a Literal's: every machine of it, the crafters, drills, labs and chests with a role, and none of its other entities) |
| `NAME.PART` | one building inside it: a Literal's named entity (`set am.asm1: cb.set_recipe=true`), a module's instance; `NAME.PART.out` its hands |
| `NAME.out`, `NAME.in` | the hands that take its product out (and down a net it drives), the hands that feed it |
| `... -> NAME` | narrowed to the hands whose sink is that instance; use it whenever a maker feeds more than one consumer |
| `NET` | the net: `read=hold-all` reads its whole belt (`hold` one tile, the default; `pulse`) |

Properties: `logistic=ITEM<N` (the logistic network's count, no wire), `if=ITEM<N` (a circuit
condition; name the chest with `-> CHEST` so it reads that chest), `filter=`, `read=`, `signal=`,
`signals=`, and any raw field `cb.FIELD=` or `bp.FIELD=`. Every `set` reports the hands it hit
(`on 2 hands (~out/i0, ~out/i1)`); one that matches nothing is `no-match`. A limit does not quiet
`CLOG`: `limited` does (chapter 9).

**A stock limit goes on the path into the stock chest**: `set MAKER.out -> CHEST: logistic=ITEM<N`
limits the hand that carries MAKER's product into CHEST and no other. A belt maker that stocks a
chest and feeds the underground and splitter makers keeps feeding them when the stock is full:

```
net belt: belt -> ug, spl, b_belt
set belt.out -> b_belt: logistic=transport-belt<200
```

It is the maker's own hand when that drops into the chest, and the hand that loads the chest
from the belt when the product gets there by a belt other consumers share. When no hand of its
own carries the product into the chest, nothing is limited and a `no-match` line says so
(`NOTHING IS LIMITED`). Without `-> CHEST` the limit is on every hand out of the maker, and when
those feed a chest and other machines a `LIMIT` line names each hand and what it feeds. `fk
rates` lists the limits on paper (`limit belt -> b_belt (stock): ...; none on belt -> ug, spl`),
and `report_checks` each limited hand as laid and what it feeds. There is no `keep=` parameter:
when a machine runs is the design's logic, written as `set` lines (a `keep=N` is refused with
the line to write).

A `logistic=` condition reads the logistic network its building stands in: outside every
roboport's logistic square (25 tiles each way from a roboport's centre) it reads none and the
building stays off (`disabled_by_control_behavior`). `cover_robots` covers such buildings like
logistic chests, and each one left outside is a `logistic-out-of-range` line, said loudly
(`!! LOGISTIC OUT OF RANGE` in the build's step line, at the top of `report_checks`, and in `fk
lab` / `fk alone`); on a free surface (the lab) `cover_robots` places nothing, so the `Roboport`
goes in the design.

### Any setting of any building: `cb.` and `bp.`

`cb.FIELD=VALUE` writes one field of the building's control behaviour (`cb.read_robot_stats=true`,
`cb.circuit_condition="iron-plate<50"`, `cb.mode=2`), `bp.FIELD=VALUE` any other blueprint field
(a speaker's `parameters`, a display's `text`, a train stop's `station`). In a `set` line or as a
parameter of an instance or a kind. A value is written like JSON: a number, `true`/`false`, a
quoted string or a bare word, `{key: value}`, `[value, ...]`, over several lines if needed. A
string in a field that holds a signal (`_signal`, `signal_id`, `signal`, `icon`) becomes the game's
signal (`icon: iron-plate`); one in a field that holds a condition (`..condition`) is `S<N` as `if=`
takes it. `$p` works in a raw value. Refused (`CIRCUIT`): `bp.` for a field the build writes itself
(`name`, `position`, `direction`, `recipe`, `tags`, `wires`, `type`, `control_behavior`), a field set
twice, a condition that isn't one. The rate model takes a raw condition as always open. Chapter 9's
`belt-switch.fk` sets a radar's channel this way.

### Wires, signals and conditions

```
signal temp = signal-T                            # a signal, pinned to a game signal
reactor = Reactor<read=temperature, signal=temp>  @(4, 7)
k       = Constant<signals="stop=1, iron-plate=50"> @(0, 0)
wire fuel_ctl red: reactor -> fuel                # drivers -> consumers; red or green
net fuel: cells -> reactor  when fuel_ctl.temp < 550       # a gated net
gears = Assembler<recipe=iron-gear-wheel> @(10, 1) when network.iron-gear-wheel < 400
```

| | |
|---|---|
| `wire NAME red\|green: drivers -> consumers` | one network of one colour. Drivers: a chest (its contents), `Reactor<read=temperature, signal=S>`, `Accumulator<read=S>` (its charge 0..100), `Constant`, a combinator's `out`, a net (one of its belts reads what is on it), any building whose `cb.` settings make it send (a radar on a channel). Any building with a circuit connector can be an end; one without is `no-wire` |
| `when A < N` | on a net: every inserter and pump of its route moves only while it holds (none: its trunk belt). On an instance: the machine itself. `A` is `WIRE.SIGNAL`, `network.ITEM` (the logistic network, no wire) or `INSTANCE.SIGNAL` (that chest or machine, on a red wire of its own); `<`, `>`, `<=`, `>=`, `=`, `!=`; against a whole number, another signal on the wire, `$p`, or `auto` on a sushi gate |
| signals | every signal the game has, by name (virtual, items, fluids, recipes, entities, qualities, ...), or the names you declare with `signal`. `signal-each`, `-anything`, `-everything` read in a condition but never go out on a wire (`no-signal` if sent) |
| reach | a wire reaches 9 tiles (a big pole 32, a power switch 10); a longer one is carried on the poles of the area, the build adding a pole on a free tile where there is a gap (`circuit-poles/p1`) and saying so (`wire stock red: 3 entities, 5 wires; on poles: ... over 3 poles (3 added)`); only when no chain joins two ends is it `wire-too-far` |
| checks | `no-signal`: a condition reads a signal nothing on its wire makes; `no-wire`: a wire nothing drives or reads; `wires-share`: two wires of one colour on one entity (their signals add); `gate-open`: a gated net the rate model takes as always open (chapter 9) |

The build matches the world's wires to these after the paste: it adds the missing ones and cuts
the ones between your entities that the source lacks (`out\apply.txt`: `wires: 3 added, 1 cut`).

### Deciders and arithmetic combinators

```
signal A = signal-A
signal S = signal-S
latch  = Decider<if="green.A < 20 or (red.S > 0 and green.A < 80)", out="S=1"> @(6, 3)
double = Arithmetic<calc="green.A * 2", out="S"> @(9, 3)
wire level green: acc -> latch.in
wire hold  red:   latch.out -> latch.in       # its own output back in: a latch
```

| | |
|---|---|
| `Decider<if="...", out="...">` | `if` as the game's decider takes it: `or` between groups of `and` (`and` binds first; a group may stand in parentheses after an `or`; `(A or B) and C` is refused: write `A and C or B and C`); each comparison `SIGNAL OP N` or `SIGNAL OP SIGNAL`; `red.S`/`green.S` read one colour, bare `S` both. `out`: `S=1` sends 1, `S` the input's count, several with commas |
| `Arithmetic<calc="A OP B", out="S">` | `A` a signal (or `each`), `B` a signal or a whole number, `OP` one of `+ - * / % ^ << >> AND OR XOR`, with spaces |
| `x.in`, `x.out` | a combinator's two sides: a wire's consumer end is `x.in`, its driver end `x.out`; a bare `x` takes the side its end needs; `out` back to `in` is a latch's memory |
| from outside | a wire inside an unsealed module is named by its path: `shed.hold.S` in a `when`, `shed.latch.in` as a wire's end; a sealed module keeps its inside to itself (the library's `Hysteresis`, chapter 10), and a wire reaches in only through a wire port: `wire W red: bus -> mod.ctl` |
| wire port | `port ctl : wire red @(7, 0, n)` in a sealed module (Modules, above). The parent's wire and the port's are one network, laid between the real ends: directly within a wire's reach, else through a medium pole on the port's tile and the area's poles. `no-wire` on `port mod.ctl`: used inside with no wire outside (what it gates never opens or always does), or wired outside and used by nothing inside |

### What a loop is meant to do: `behave`

```
behave fuel_saver on fuel_ctl {
    state coasting: T >= 550 and not reactor.burning
    require 550 > hx.min_temperature
    expect reactor.status = no_fuel in coasting
    cycle full_load: burning 200 s, coasting 450 s, cells 1 per 650 s
    fails dark: T < 500 and not reactor.burning
}
```

A control loop makes states a rate model can't show (a hot reactor with no fuel). `require` lines
with numbers the catalog knows are checked (`require-not-met`); a gated net whose wire has no
`cycle` is a `gate-open` line.

### What the language doesn't write: a Literal

Selector combinators, a recipe set by a signal and requests set by a signal are not in the
language. A `Literal` whose file is a blueprint string keeps every one of them, with its settings
and wires, as written (a blueprint Literal keeps `if=`, `read=` and its wires; a wire longer than
9 tiles is dropped by the game). Three things measured 2026-10-30: an assembler keeps no
`input_networks`/`output_networks`; a requester takes its requests from the circuit with
`"control_behavior": {"circuit_mode_of_operation": 1}`; a decider outputs `each` only when a
condition reads `each`.

## Literals

| | |
|---|---|
| entity lines | a text file of `NAME X Y [DIR] [key=value]` lines is a Literal file too (`positions centre`: centres and facings; the `.fkp`'s words `recipe=`, `filter=a|b`, `logistic=item<40`, `if=`, `ug=in`, `net=`): `as=NAME` names an entity and `port=NAME:SIDE` a belt or pipe on the frame's edge, both net ends (`shop.asm1`, `shop.out`), and `w red A B` wires two names. `fk hand check FILE` checks it, `fk hand dump` writes one from the world or from a built instance (TOOLKIT.md) |
| names | a JSON Literal may name its machines: `"names": {"asm10": 37}` (a name to an entity's index, from 0). `automall.asm10` is then a net end; `fk capture` writes them (`asm1`, `furnace1`, `drill1` ...). A named **belt** is a belt end: a net into it is routed into the belt from behind (name the first belt), a net out of it starts in front (name the last) and carries what the net declares (`net out items iron-plate: blk.last -> box`); a splitter or underground likewise (an entry takes a net in, an exit gives one out) (chapter 14). A **corner** belt is fed from its side, not from behind: write it as a port with the side it is fed from (`fast-transport-belt 0.5 6.5 E port=first:n`, a belt facing east that the belt north of it turns into), and `blk.first` is entered there. A standing belt can be one more consumer of a net whose route already stands (`net iron: up.last -> dn.first, tap.first`): the build cuts a splitter into the route for it and keeps the rest (`patched iron: ... a splitter in place of ~iron/b14, 0 belts`); where the tile behind the belt is the route itself, the splitter's other half feeds it from the side |
| wrapped machines | a Literal of one machine with its own inserters, named: a cell places it and names it in its nets (`net i: in_in -> w.a, in_out`), and the router lays the cell's belts past its hands or a drill's drop tile. A blueprint holds no ore: `Literal<file="drill.json", resource=$resource>` (`WrappedDrillCell`) |
| ports | `"ports": {"heavy": {"carrier": 12, "side": "e"}}`: a pipe or belt of the file and the frame edge it meets (`n`, `e`, `s`, `w`, turned with the Literal). `plant.heavy` is a net end on that edge; the carrier's whole group of touching pipes or belts carries the net. `fk capture` writes a port for each belt and pipe that crosses the edge, named by place (`n1` the westmost on the north edge). A port carries what the Literal's machines put on it or take off it; a net of another item there is `cannot-carry` |
| inserter vectors | (Bob's inserters, Sea Block) a listed entity writes its own pickup and drop as tiles from its tile: `"pick": "0,-1", "drop": "1,0"`; one the force can't set is `needs-research`. The router lays its own hands this way where it helps |
| snap | an entity whose centre doesn't fit its size is moved to the nearest centre that does (`literal-snap`) |
| anchored | `fk capture --from ID\|AREA` writes a file anchored where it stands (`"anchor": [10, 10]`, each entity's `wx`, `wy` relative to it), so `Literal<file="..."> @(10, 10)` puts every entity back exactly where it is and new source mates with it (chapter 14) |

## Power

The build's `cover_power` step lays the poles every factory needs and `floorplan(d,
bridge_power=True)` joins factories to the plant's grid: put no poles in the source (`Pole` pins
one where a cell needs it). `cover_power(d, pole=["a", "b"])` allows several kinds, mixed where
the first has no spot, and the surface file's `power grid X,Y` names the world's grid, whose
poles the cover wires to (TOOLKIT.md). A build script can lay them with its own calls instead (`power.poles`,
`robots.ports`: TOOLKIT.md, "Power and roboports as tools").

```
power main: cover all                 # everything no other domain names
power labs: cover field               # the lab field alone
acc  = Accumulator<read=A> @(31, 5)
shed = Hysteresis<in=A, out=S, lo=20, hi=80> @(32, 4)
wire level green: acc -> shed.latch.in
sw = PowerSwitch @(37, 5) when shed.hold.S = 0
copper feed: main -> sw.left
copper load: sw.right -> labs
```

| | |
|---|---|
| `power NAME: cover A, B` | a domain: those instances with their whole insides (a route's inserters go with the machine they serve); `cover all` everything no other domain names. One `power` line (or none) is one network |
| poles | each domain gets its own (`power-labs/p0`), never wired across domains and never where a pole's supply area reaches another domain's machines (`domain-overlap` when none is left) |
| `copper NAME: A -> B` | a copper wire between two domains, or a domain and a switch's side, from the nearest pole in reach or a bridge pole the build adds; two domains joined with no switch are one network. One that can't be laid is a `copper` line |
| `PowerSwitch` | sides `sw.left`, `sw.right`; closed while its `when` holds |
| `Accumulator<read=S>` | its charge, 0 to 100, as S; the game charges a network's accumulators together, so one reads them all |
| checks | `no-source` (no generator and no copper line to one), `power-short` (its machines want more than its generators make), `switch-never`, `domain-overlap`, `copper`; `NO_POWER` (the factory's poles reach no grid with generation) (chapter 10) |

Copper lines and domains are written at the top level, not inside a module. The run stats split
power by domain (`power by domain: labs made 0 W, used 1.8 MW; main made 3.1 MW, used 1.2 MW`).
