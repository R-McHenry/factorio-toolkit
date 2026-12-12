# Examples: the toolkit, one idea at a time

Sixteen chapters, each a file in `docs\examples\` that builds, the command, the lines it prints,
and the one new thing. The files are the truth; this page quotes them. `START.md` walks the first
one from copy to look. `LANGUAGE.md` and `TOOLKIT.md` are the reference: each row there names the
chapter that uses it.

Every example builds where it stands (`fk check docs\examples\gears.fk`) and copied into `game\`
(the ones that import cells take them from `cells.fk` beside them; `docs\examples\cells.fk` is the
library as the toolkit ships it, and in `game\` yours is used). The output quoted here is a paper
build: the template's build script (`nauvis.build.py`) through `checks`, no terrain, the plot size the chapter
names (chapter 3's ore examples build on their terrain fixture, `patch.terrain.json`, through
`place`). Two lines appear in almost every chapter and are explained once:

- `NO_POWER nauvis NAME: its grid reaches no generator (bridge it: floorplan(d, bridge_power=True))`: on
  paper the file has no generator. In your base the build script's `floorplan(d,
  bridge_power=True)` joins the factory's poles to the plant's grid, and the line goes away.
- `hand=any: fast-inserter (no stock read yet: ...)`: the route step lays the lowest hand the
  network can build, and on paper it has not read the network yet.

Game steps (`fk apply`, `fk look`, `fk lab`, `fk paste`) are shown by the shape of their lines,
with `N`, `X,Y` and `T` where the game fills in numbers.

## 1. gears.fk: one machine, one net

`docs\examples\gears.fk`, plot 16x16:

```
inbox = Chest<requester, item=iron-plate, rate=1.25/s> @(2, 2)
gears = AsmRow<n=2, recipe=iron-gear-wheel>           @(6, 2)
box   = Chest<provider, limit=4>                      @(2, 12)

net plates_in: inbox -> gears
net gear:      gears -> box
```

```
fk check gears.fk
fk rates gears.fk
fk build
```

```
check gears: 4 machines, 2 nets, 0 check lines
```

```
  instance           kind           n   util  makes /min                             binding
  inbox              Chest          1  1.000  iron-plate 75.00                       full speed
  gears              AsmRow         2  0.313  iron-gear-wheel 37.50                  iron-plate short on plates_in
  box                Chest          1  1.000                                         sink
```

```
gears: 2 nets: 2 connected, 0 open, 0 unrouted; 0 SPILL; 34 entities, 30 edges, 0 underground pairs
```

**The idea.** A factory file names machines and nets; the toolkit lays everything between them.
`rate=` on a requester is a promise about the robots, and the rate model holds the row to it:
37.5 gears/min from 1.25 plates/s. `limit=4` on the provider fills four slots and then stops its
inserter, so gears never pile up in the network.

**What goes wrong here.** `short-feed gears net plates_in: iron-plate: its drivers make 75.0/min
at most, its consumers would take 240.0/min, so they run at about 31% for it; `fk plan iron-plate
240/min` sizes the drivers`: the row could take more than the chest brings. Raise `rate=`, or
accept 31%. `advice row-cell gears: a new AsmRow could be Stack<cell=AsmCell1, n=2, ...>`: advice,
not a fault; chapter 3.

## 2. beltless.fk: robots and inserters, no belts

`docs\examples\beltless.fk`, plot 13x7:

```
fe   = Chest<requester, item=iron-plate, request=400>   @(0, 0)
gear = Assembler<recipe=iron-gear-wheel>                 @(3, 1)
red  = Assembler<recipe=automation-science-pack>         @(7, 1)
lab1 = Lab                                               @(11, 1)
cu   = Chest<requester, item=copper-plate, request=200>  @(6, 4)

net fe:    fe -> gear
net gears: gear -> red
net cu:    cu -> red
net packs: red -> lab1
```

```
fk check beltless.fk
fk build
```

```
check beltless: 5 machines, 4 nets, 2 check lines
  no-rate fe: iron-plate from the logistic network has no rate=: everything downstream of it is unbounded. The 1 machine on it takes 2/s: `fk stock` says what the network holds, so compare that with this need before you size it
  no-rate cu: copper-plate from the logistic network has no rate=: everything downstream of it is unbounded. The 1 machine on it takes 0.1/s: `fk stock` says what the network holds, so compare that with this need before you size it
```

`out\route.txt`:

```
beltless: 4 routed, 0 kept (0 pinned from the committed .fkp), 0 failed, 1 pass
  routed    cu: 1 -> 1, 1 inserter (direct insertion)
  routed    fe: 1 -> 1, 1 inserter (direct insertion)
  routed    gears: 1 -> 1, 1 inserter (direct insertion)
  routed    packs: 1 -> 1, 1 inserter (direct insertion)
```

```
beltless: 4 nets: 4 connected, 0 open, 0 unrouted; 0 SPILL; 11 entities, 8 edges, 0 underground pairs
```

**The idea.** A machine one to three tiles from the next gets one inserter and no belt: a fast
one across a one-tile gap, a long-handed one across two or three. This is the shape of a first
factory: chests in, machine to machine by hand, 6 packs/min on paper and measured 6.00/min in the
lab. `request=400` says how many the chest asks for; `rate=` says how fast they come.

**What goes wrong here.** `no-rate fe: ... has no rate=`: without a rate the model treats the
chest as endless, so nothing downstream is bounded; `fk stock` says what the network holds.
`no-robots beltless cu/c0: no free 4x4 spot inside the factory's frame reaches it` (the `cover
robots` step): a 13x7 plot has no room for a roboport, so the chests must be inside a roboport's
area already. In the base they are, in the hub.

**Aside: robot-feed.fk.** The kit's robots end up as items in a storage chest whenever a build
takes up the roboport that held them. `docs\examples\robot-feed.fk` puts them back:

```
port  = Roboport @(2, 2)
botin = Chest<requester, item="logistic-robot", request=50, rate=1/s> @(5, 1)
net load: botin -> port
```

`fk check robot-feed.fk`: `check robot-feed: 2 machines, 1 nets, 0 check lines`. The route is
`routed    load: 1 -> 1, 1 inserter (direct insertion)`: a roboport takes robots from an
inserter; `robot-feed: 1 nets: 1 connected, 0 open, 0 unrouted; 0 SPILL; 4 entities, 2 edges, 0 underground pairs`. A second chest with `item="construction-robot"` does the same for those.

## 3. smelting.fk: a row, and the cell that replaces it

`docs\examples\smelting.fk`, plot 26x26 on an iron patch:

```
ore   = MinerRow<n=4, resource=iron-ore>   @(15, 8, rot 2)
coal  = MinerRow<n=2, resource=coal>       @(20, 8, rot 2)
smelt = SmelterRow<n=8, recipe=iron-plate, fuel=coal> @(10, 12)
box   = Chest<provider, limit=4>           @(4, 22)

net ore_:   ore -> smelt
net fuel:   coal -> smelt
net plates: smelt -> box
```

```
fk check smelting.fk
fk rates smelting.fk
```

```
check smelting: 15 machines, 3 nets, 1 check lines
  could-pair net fuel and ore_: both feed smelt (8 machines) on belts of their own, a lane each: one belt carries both (`lanes fuel | ore_`), one lane each, and each machine takes from both. Two half-empty belts otherwise
  advice row-cell smelt: a new SmelterRow could be Stack<cell=StoneFurnaceCell, n=8, plate=iron-plate, ore=iron-ore>, a Stack of the library's StoneFurnaceCell (import it from the kickoff template's game\cells.fk). Rows still build, and new lines are Stacks of cells
```

```
  instance           kind           n   util  makes /min                             binding
  ore                MinerRow       4  1.000  iron-ore 120.00                        full speed
  coal               MinerRow       2  0.144  coal 8.64                              coal: fuel takes 0.14/s
  smelt              SmelterRow     8  0.800  iron-plate 120.00                      iron-ore short on ore_
  box                Chest          1  1.000                                         sink
```

```
smelting: 3 nets: 3 connected, 0 open, 0 unrouted; 0 SPILL; 135 entities, 140 edges, 0 underground pairs
```

**The idea.** A line of machines is a **Stack of cells**. `SmelterRow` is a row the toolkit lays
for you; the `row-cell` advice writes the Stack that replaces it, cell by cell:

```
import StoneFurnaceCell from "cells.fk"
smelt = Stack<cell=StoneFurnaceCell, n=8, plate=iron-plate, ore=iron-ore> @(10, 12)
net ore_: ore -> smelt.f_in
net fuel: coal -> smelt.f_in
lanes ore_ | fuel
net plates: smelt.pl_out -> box
```

A cell is a sealed module whose belts run straight across it, edge to edge, so `n` cells in a
line make one long line; its ports (`f_in`, `pl_out`) are where the belts cross. `game\cells.fk`
is yours to read and change, and chapter 7 lists every cell in it. `rot 2` turns the miner rows
180 degrees about their `@(x, y)`, so their ore leaves west, where the router has room. Drill
rows need ore under them: put the plot on the patch.

**What goes wrong here.** `could-pair net fuel and ore_: ... one belt carries both (`lanes fuel |
ore_`)`: two single-item nets into the same machines on two belts, a lane each; chapter 4 pairs
them. `short-feed smelting net ore_: iron-ore: its drivers make 120.0/min at most, its consumers
would take 150.0/min, so they run at about 80% for it`: four drills for eight furnaces.

**On the ore: ore-patch.fk and mixed-patch.fk.** `@patch(iron-ore)` pins a miner row to its ore
instead of a position, and the terrain file the surface names says where the ore is.
`docs\examples\patch.terrain.json` holds two 30x7 iron strips, a copper streak under the west end
of the first and copper under the whole south edge of the second; `ore-patch.fk` takes plot
60x40 at 0,0 and `mixed-patch.fk` plot 60x40 at 0,40. `docs\examples\patch.build.py` is the
build through `place` (`read_surface`, `read_terrain(d, "patch")`, `elaborate`, `size`,
`place`: the template's own steps, with the terrain named `patch`).

```
ore = MinerRow<n=auto 4..30, resource=iron-ore> @patch(iron-ore)
box = Chest<provider, limit=4>                  @(50, 30)

net ore_: ore -> box
```

```
terrain patch
place ore-patch   = ore-patch   origin 0,0 rot 0 box 0,0 59,39
place mixed-patch = mixed-patch origin 0,40 rot 0 box 0,0 59,39
```

```
fk build
```

`out\size.txt`:

```
sized: ore n=14 (auto 4..30)
  1 n=auto row, 14 machines; every target and assert holds, and every net of an n=auto row carries what its consumers ask; 2 model solves, 0 growth steps after the seed

  row                  kind           n seed   bounds  serves
  ore                  MinerRow      14   14    4..30  its patch: what the ore holds (below)
                       @patch(iron-ore): the iron-ore in the plot spans 30x7, long axis E-W; 14 drills stand on it with their mining areas off other resources, the row E-W origin 7,10 rot 0, 161 ore tiles in reach (80.5k)

  on their ore by place (@patch): ore n=14 (what the patch holds); place says when that many drills don't fit
```

`out\place.txt`:

```
  placed ore: @patch(iron-ore) origin 7,10 rot 0, the row runs E-W (the iron-ore in the plot spans 30x7, long axis E-W): 14/14 drills on iron-ore, 126 ore tiles under them (63.0k), 161 in their mining areas (80.5k)
```

`mixed-patch.fk` is the same row written `n=8`, on the strip with copper under its whole south
edge. `out\place.txt` and the check line:

```
  placed ore: @patch(iron-ore) origin 1,10 rot 0, the row runs E-W (the iron-ore in the plot spans 30x7, long axis E-W): 8/8 drills on iron-ore, 72 ore tiles under them (36.0k), 98 in their mining areas (49.0k); 4 left out (mixed-patch)
```

```
mixed-patch mixed-patch ore: 4 of 8 drills' mining areas reach copper-ore (m4, m5, m6, m7) origin 1,10 rot 0, the spot where the fewest do; electric-mining-drill has no resource filter slots in facts.json, so they are left out: 4 of 8 drills placed
```

**The idea.** A drill mines every resource under its 5x5 mining area, so a drill over iron and
copper puts both on the belt. The placer keeps every drill's body on the row's resource and
every mining area off any other, and `n=auto` takes from the patch the most drills that stand
that way, laid along its long axis: 14 here, the six the copper streak costs are the west end.
Where no spot is clean (`mixed-patch.fk`) the row goes where the fewest drills reach the other
ore, `n` stays as written, and those drills are left out, since no drill of the game has a
resource filter (measured on 2.1.24: `filter_count` 0 on every drill); the check line names
them. The terrain is one file the design names (`terrain patch`, read once with
`fk read-terrain`): `fk build` and `fk layout` read that file, and nothing reads the world on
the way.

**What goes wrong here.** Nothing stops: a drill left out at place is no end of its net (the
row stands, the drill does not), so `route` lays the four standing drills' belt (`routed ore_:
1 -> 1, 53 belts`) and `report_checks` reads `mixed-patch: 1 nets: 1 connected, 0 open, 0
unrouted` with `sinks 4 of 4 makers on a net reach a sink`. The row still makes half of what
`n=8` promised (`rates` counts the drills written, not the drills placed), so write the row for
what the patch holds: `n=auto 4..30` on that strip gives `sized: ore n=4 (auto 4..30)`, the row
turned N-S (`4/4 drills on iron-ore`), and nothing is left out.

**Aside: smelter-array.fk.** `SmelterArray<n=24, recipe=iron-plate, fuel=coal>` is a stack row,
furnaces on both sides of each plate belt; the library's `SmelterPair` replaces it. On paper
(`fk rates smelter-array.fk`) 24 furnaces make `iron-plate 450.00` a minute at full speed into
three chests, since one chest's inserter takes 2.5/s (`smelter-array: 3 nets: 3 connected, 0 open, 0 unrouted; 0 SPILL; 345 entities, 351 edges, 2 underground pairs`). At plot 33x50 the
power cover has no spot for five of the sixteen drills: `NO_POWER smelter-array ore/m10: all 81 spots a
medium-electric-pole could power it from are taken: 54 on entities (ore); 27 outside the 33x50
frame`. A wider plot, or fewer drills in the row, is the answer.

## 4. shared-belt.fk: two items on one belt

`docs\examples\shared-belt.fk`, plot 26x23: the same smelting, one line added:

```
net ore_:   ore -> smelt
net fuel:   coal -> smelt
net plates: smelt -> box
lanes ore_ | fuel
```

```
fk check shared-belt.fk
fk build
```

```
check shared-belt: 15 machines, 3 nets, 0 check lines
```

`out\route.txt`:

```
shared-belt: 2 routed, 0 kept (0 pinned from the committed .fkp), 0 failed, 1 pass
  routed    ore_|fuel: 2 -> 1, trunk 12 belts, 2 underground ends, 0 splitters (ore_ on the left lane, fuel on the right), ore_ first, meeting at 8,8 E; ore_: 4 belts, 0 underground ends, 0 splitters; fuel: 5 belts, 0 underground ends, 0 splitters; 7 belt tiles shared
  routed    plates: 1 -> 1, 9 belts, 0 underground ends, 0 splitters, 1 inserters
```

```
shared-belt: 3 nets: 3 connected, 0 open, 0 unrouted; 0 SPILL; 109 entities, 109 edges, 1 underground pairs
```

After the build, `fk rates shared-belt.fk` adds the routed section, the belts and inserters as
laid, served in belt order:

```
routed shared-belt (the lanes and inserters as laid): 177 connectors and machines; the machines settled in 3 rounds; on shared-belt.fkp as last laid out
  instance           nominal  routed  lowest  limited by
  ore                  1.000   1.000   1.000  as nominal
  coal                 0.144   0.144   0.000  2 of 2 blocked (output backs up)
  smelt                0.800   0.800   0.000  2 of 8 starved of iron-ore
```

**The idea.** A belt has two lanes and a net is one lane. `lanes A | B` puts two nets on one belt,
A on the left lane and B on the right (looking downstream): the router brings them together once,
side-loading each onto its lane, and every furnace's one inserter takes both. They stay two nets:
a lane that backs up holds only its own item, so a shared belt never gets `CLOG`. The `could-pair`
line of chapter 3 is gone.

**What goes wrong here.** A lane carrying items the player did not put together is a leak:
judge.txt reads the net `leaking` and names the end and the foreign item. The routed rates' notes
name the lane too (`WRONG-LANE`: items on a lane the layout gives another net, two nets on one
lane going to different sinks, or items on the closed side of a side-loaded underground). The
layout moved an inserter or a side-load onto the wrong lane, so give the join room or move the
driver. On a
short line the far machines starve first: `2 of 8 starved of iron-ore` is the belt order, and
more drills is the answer.

## 5. red.fk and sized.fk: science into labs, counted by the build

`docs\examples\red.fk`, plot 30x30:

```
iron   = Chest<requester, item=iron-plate, rate=1/s>   @(2, 2)
copper = Chest<requester, item=copper-plate, rate=1/s> @(2, 12)
gears  = AsmRow<n=1, recipe=iron-gear-wheel>          @(8, 2)
red    = AsmRow<n=3, recipe=automation-science-pack>  @(8, 12)
labs   = LabRow<n=3>                                  @(8, 23)

net plates: iron -> gears
net copp:   copper -> red
net gear:   gears -> red
net packs:  red -> labs

assert red.rate >= 9/min
```

```
fk rates red.fk
```

```
  instance           kind           n   util  makes /min                             binding
  iron               Chest          1  0.600  iron-plate 36.00                       iron-plate: plates takes 0.60/s
  copper             Chest          1  0.300  copper-plate 18.00                     copper-plate: copp takes 0.30/s
  gears              AsmRow         1  0.300  iron-gear-wheel 18.00                  iron-gear-wheel: gear takes 0.30/s
  red                AsmRow         3  1.000  automation-science-pack 18.00          full speed
  labs               LabRow         3  1.000                                         sink

  asserts
  PASS red.rate >= 9/min: 18.000/min
```

```
red: 4 nets: 4 connected, 0 open, 0 unrouted; 0 SPILL; 88 entities, 84 edges, 0 underground pairs
```

`docs\examples\sized.fk`, plot 42x32, is the same file with `n=auto` on every row,
`LabRow<n=auto, rate=6/min>` and `assert red.rate >= 60/min`. `fk build` writes
`out\size.txt`:

```
sized: gears n=1 (auto), red n=10 (auto), labs n=10 (auto)
  3 n=auto rows, 21 machines; every target and assert holds, and every net of an n=auto row carries what its consumers ask; 4 model solves, 0 growth steps after the seed

  row                  kind           n seed   bounds  serves
  gears                AsmRow         1    1   1..100  its low bound, all of it used: net gear: iron-gear-wheel for red
  red                  AsmRow        10   10   1..100  assert red.rate >= 60/min
  labs                 LabRow        10   10   1..100  labs takes the automation-science-pack of net packs (for assert red.rate >= 60/min)
```

```
sized: 4 nets: 4 connected, 0 open, 0 unrouted; 0 SPILL; 226 entities, 226 edges, 0 underground pairs
```

**The idea.** `assert INST.rate >= R` is a check on paper: `fk rates` prints `PASS` or a
`rate-not-met` line. `n=auto` hands the count to the build's `size` step: the fewest machines
that meet the asserts, the surface's `target` lines and what the line's consumers take. Ten red
assemblers make the asserted 1 pack/s, one gear assembler the gear/s they take, ten labs at 6
packs a minute each take what the rows make. Before you write a factory, `fk plan` says what a
rate takes down to the ore:

```
fk plan automation-science-pack 1/s
```

```
  item                            /s       /min  recipe                        machine               machines build
  automation-science-pack      1.000      60.00  automation-science-pack       assembling-machine-2      6.67     7
  copper-plate                 1.000      60.00  copper-plate                  stone-furnace             3.20     4
  iron-gear-wheel              1.000      60.00  iron-gear-wheel               assembling-machine-2      0.67     1
  iron-plate                   2.000     120.00  iron-plate                    stone-furnace             6.40     7

  raw                             /s       /min  source                        machine               machines build
  iron-ore                     2.000     120.00  mined                         electric-mining-drill     4.00     4
  copper-ore                   1.000      60.00  mined                         electric-mining-drill     2.00     2
  coal                         0.216      12.96  mined                         electric-mining-drill     0.43     1
```

**What goes wrong here.** `could-pair net copp and gear: both feed red (3 machines) on belts of
their own, a lane each: one belt carries both (`lanes copp | gear`)`: the pairing of chapter 4,
left as it is here so the two rows keep their own belts. `size` is the line a sized row prints
when it cannot meet what is asked (a requester at its `rate=`, a row at the top of its bounds),
and `does-not-fit` when a sized row runs past its plot: the rows grow east from their head, so
give them room. `advice row-cell red: a new AsmRow could be Stack<cell=AsmCell, n=3,
recipe=automation-science-pack, ins=copper-plate|iron-gear-wheel, out=automation-science-pack>`:
the cell takes two ingredients on one belt, a lane each, which also answers `could-pair`.

## 6. plastic-cell.fk: a cell of your own, and the lab

`docs\examples\plastic-cell.fk`, plot 200x200:

```
kind Plastics = Machine<entity=chemical-plant, recipe=plastic-bar>

module PlasticCell<fuel=coal> box (0,0) (11,4) {
  port c_in    : in  $fuel         @(0, 4, s)
  port c_out   : out $fuel         @(0, 0, n)
  port gas_in  : in  petroleum-gas @(5, 4, s)
  port gas_out : out petroleum-gas @(5, 0, n)
  port p_in    : in  plastic-bar   @(11, 0, n)
  port p_out   : out plastic-bar   @(11, 4, s)
  stack c_in -> c_out, gas_in -> gas_out, p_out -> p_in
  plant = Plastics @(6, 2)
  net c: c_in -> plant, c_out
  net g: gas_in -> plant, gas_out
  net p: p_in, plant -> p_out
}

gas   = InfinityPipe<fluid=petroleum-gas, rate=80/s> @(7, 26)
coal  = Chest<requester, item=coal, rate=4/s> @(2, 26)
line  = Stack<cell=PlasticCell, n=4> @(2, 4)
box   = Chest<provider, limit=8> @(18, 26)
net fuel:    coal -> line.c_in
net gas_:    gas -> line.gas_in
net plastic: line.p_out -> box
```

```
fk check plastic-cell.fk
fk rates plastic-cell.fk
fk build
```

```
check plastic-cell: 31 machines, 24 nets, 0 check lines
```

```
  instance           kind           n   util  makes /min                             binding
  gas                InfinityPipe   1  1.000  petroleum-gas 4800.00                  full speed
  coal               Chest          1  1.000  coal 240.00                            full speed
  line/0/plant       Plastics       1  1.000  plastic-bar 120.00                     full speed
  line/1/plant       Plastics       1  1.000  plastic-bar 120.00                     full speed
  line/2/plant       Plastics       1  1.000  plastic-bar 120.00                     full speed
  line/3/plant       Plastics       1  1.000  plastic-bar 120.00                     full speed
  box                Chest          1  1.000                                         sink
```

`out\route.txt` begins:

```
plastic-cell: compiled  stored line/0, line/1, line/2, line/3 (out/compiled): laid from there wherever each stands next
plastic-cell: 15 routed, 0 kept, 9 pass-through (0 pinned from the committed .fkp), 0 failed, 1 pass
  routed    fuel: 1 -> 1, 5 belts, 0 underground ends, 0 splitters, 2 inserters, lane search (1 drivers on one tree: 1 side-loads)
  routed    gas_: 1 -> 1, 2 pipes, 0 pipe-to-ground pairs
```

```
plastic-cell: 24 nets: 24 connected, 0 open, 0 unrouted; 0 SPILL; 176 entities, 122 edges, 0 underground pairs; 65 fluid boxes, 58 fluid joins, 2 pipe-to-ground pairs
```

**The idea.** When the library has no cell for a machine, write one. `Machine<entity, recipe>` is
any crafting building of the game, and `kind` gives it a name. A module with `size` and `port`
lines is sealed: its nets stay inside its frame and meet the outside only at ports. `port NAME :
in|out ITEM @(5, 9, s)` is a place on the frame's south edge, the south side of its cell (5, 9); `stack NEAR -> FAR` pairs
the two ends of one belt, so the next cell's `c_in` meets this one's `c_out` and the net between
them lays nothing. A port of a fluid is one pipe across the edge: the gas runs up through all four
cells on one pipe. `$fuel` is a module parameter, set per instance or by the Stack. The reports
name each cell's machine `line/0/plant`, `line/1/plant`.

**On the lab.** `InfinityPipe` is a stand-in: free gas where things are free. The lab is such a
surface, and every example builds alone there:

```
fk lab plastic-cell
```

In the game the lines have this shape: `alone plastic-cell on lab (free): slot X,Y (WxH tiles
for 19x27), workspace lab\plastic-cell (from game)`, then `emptied first: N entities; C chunks
generated under the slot`, the route and report_checks lines of the build, `placement
plastic-cell: recorded in out/placements/lab.json (fk look plastic-cell, fk diff plastic-cell)`,
`stand-in supply: power ...; requesters stocked: 1 coal; burners given a first load: 0`,
`stand-in feed: N open ports (...)` and `next: let it run a minute or two, then `fk lab
plastic-cell --measure 60`; in the game: /lab, at X,Y`. Chapter 13 has the rest of the lab.

**What goes wrong here.** A machine standing on the tile just inside or outside a port leaves
its route nowhere to meet it: a `port` line from `fk check` names it. A net that names a port
from outside the module that declares it is refused with the `port` line to add. `no-fluidbox`
refuses a fluid recipe on a building with no box for it (an assembling-machine-1 never runs
lubricant).

**Aside: furnace-column.fk.** `docs\examples\furnace-column.fk` is the same shape for electric
furnaces: a 7x3 `FurnaceCell` with `modules=productivity-module`, `Stack<cell=FurnaceCell, n=8>`,
six drills. `fk rates furnace-column.fk`: the first five furnaces full (`iron-plate 36.45`), the
sixth at a third, the last two `iron-ore short on col/0/o`: 3 ore/s is ore for 5.3 furnaces, and
the belt serves them in order; `furnace-column: 32 nets: 32 connected, 0 open, 0 unrouted; 0 SPILL; 194 entities, 184 edges, 0 underground pairs`. `no-limit furnace-column box: no limit=:
what reaches it goes into the logistic network without end`: the provider has no `limit=`.

**Aside: beacon-cells.fk.** `docs\examples\beacon-cells.fk` (plot 44x40) is the lab's beaconed
line, from the processing-unit bay: `kind Beacon = Entity<name=beacon, modules=speed-module-2>`,
`kind EFurn = Machine<entity=electric-furnace, modules=productivity-module-2>`, and a `FurnB`
cell 10x3 with one beacon two tiles west of its furnace. `fk check beacon-cells.fk`: `check
beacon-cells: 61 machines, 39 nets, 0 check lines`. `fk rates beacon-cells.fk` counts the modules
and the beacons: a beacon reaches every machine whose box comes within 3 tiles of its own, so the
middle furnace of three has two and the end ones one:

```
  fe/0/f             EFurn          1  1.000  iron-plate 87.06                       full speed
  fe/1/f             EFurn          1  1.000  iron-plate 99.08                       full speed
  fe/2/f             EFurn          1  1.000  iron-plate 87.06                       full speed
```

A plain electric furnace makes 37.5 plates/min. Summary: `beacon-cells: 39 nets: 39 connected, 0 open, 0 unrouted; 0 SPILL; 291 entities, 288 edges, 2 underground pairs`. Where the layout can't
place the beacons (a row), `beacons=8` on the instance counts them anyway (LANGUAGE.md, "Instance
parameters").

**The achieved hull: shape.fk.** `docs\examples\shape.fk`, plot 36x30. Where `box` stands a
module may say `shape (x,y) (x,y) ...`: a closed polygon whose corners are cells about its
origin. The file, without its step-2 lines:

```
module Mod shape (0,0) (23,0) (23,11) (15,19) (8,19) (0,11) {
  port fe_in : in  iron-plate      @(0, 4, w)
  port g_out : out iron-gear-wheel @(23, 4, e)
  a = Assembler<recipe=iron-gear-wheel>
  b = Assembler<recipe=iron-gear-wheel>
  net fe: fe_in -> a, b
  net g:  a, b -> g_out
}
m   = Mod @(2, 2)
src = Chest<requester, item=iron-plate, rate=4/s> @(0, 6)
net feed: src -> m.fe_in
```

The machines have no `@(x, y)`: `fk layout shape.fk Mod --write` places them inside the polygon
(the box's two cut corners are blocked for it) and writes the hints into the module:

```
layout shape Mod: 2 instances, 2 placed now, 0 kept, 0 fixed; 2 nets; frame 24x20 (the shape of Mod (408 tiles in its box (0,0) (23,19)))
  a = Assembler<recipe=iron-gear-wheel> @(3, 3)
  b = Assembler<recipe=iron-gear-wheel> @(6, 5)
  estimated belts 21 -> 18 over 2 nets; every net reaches its consumers; 1 hot tiles: 0,4 x2; 3 sweeps
```

`fk build` routes the module alone in its frame as always (chapter 11), and
then records what it actually covers, its **hull**: its machines and belts, one tile around them,
clipped to the frame. `out\route.txt`'s compile lines end with:

```
  hull      m: 103 of the 408 tiles of its declared frame (25 %), 305 left free
  hull      1 sealed module in out/frames.json: 1 new or changed
```

```
shape: 3 nets: 3 connected, 0 open, 0 unrouted; 0 SPILL; 44 entities, 41 edges, 0 underground pairs
```

`fk explain shape.fk m` prints the polygon as rows of `#` (the frame) and `.` (the box outside
it), 408 of them `#`, and under it the hull over the same box:

```
  hull      103 tiles of the 408 (built alone, out/frames.json; 305 left free):
            ........................
            .#####..................
            .############...........
            ########################
            ########################
            ########################
            #########...............
            ....#####...............
            ........................
            ........................
            ........................
            ........................
            ........................
            ........................
            ........................
            ........................
            ........................
            ........................
            ........................
            ........................
```

Step 2: the parent uses what `m` left free. Add to the file

```
module Side box (0,0) (5,5) {
  port i : in iron-gear-wheel @(2, 0, n)
  box = Chest<provider, limit=100> @(2, 2)
  net x: i -> box
}
s = Side @(10, 16)
net gears: m.g_out -> s.i
```

and `overlap=[("m", "s")]` to the build script's `place` call (`d = place(d, overlap=[("m",
"s")])`), and `fk build` again.
`s` stands inside `m`'s polygon, and `gears` runs from `m`'s east port down and across the
polygon's free rows to `s`'s north port; there is no `crosses-frame`, because the frame the build
reads for `m` is now its hull. Two declared frames that share tiles are an `overlap` warning
even when the hulls don't meet (a module placed by mistake on another's ground warns too);
`place(d, overlap=[("m", "s")])` says this one is meant, and place reports it as a line, with an
`overlap-clash` for any tile both modules lay an entity on:

```
  routed    gears: 1 -> 1, 24 belts, 0 underground ends, 0 splitters
  hull      s: 12 of the 36 tiles of its declared frame (33 %), 24 left free
  hull      2 sealed modules in out/frames.json: 1 new or changed
```

```
shape: 5 nets: 5 connected, 0 open, 0 unrouted; 0 SPILL; 73 entities, 69 edges, 0 underground pairs
```

**The idea.** A sealed module's frame has three sources, and each refines the last. The
**declaration** (`size` or `shape`) is the module's claim before anything is built; it guides
`fk layout` inside it and is the router's keep-out around it. The **territory** is the cell
`fk layout` assigns an instance placed without `@` (`out\territories.json`, territory.fk in
chapter 9); the build reads it as the instance's frame. The **hull** is what the module actually
covers once built alone (`out\frames.json`, one entry per instance, in the module's own frame);
the parent's next `fk layout` and `fk build` read it instead of the declaration, so the ground a
module leaves free is its parent's: a neighbour's corner may stand there and a trunk may run
through. The hull only refines: it never holds a tile outside the frame the module was built in,
and a rebuild that changes nothing records the same hull and routes nothing. It is stamped with
the module's inside (its machines, nets and hints as written): change the module and the next
build reads the declaration again, then records a new hull. `fk layout FILE MODULE` lays a
module's inside out in its declared or assigned frame, never in the hull it had, so a module can
grow back to its claim. Built in one go, with step 2 in the file from the start, the first build
has no hull to read: `s` shares its tiles with `m`'s polygon (`overlap shape s: port i opens at
12,15, inside m's frame: a net from outside both can't reach it`) and `gears` is unrouted; the
build after it, reading the hull, is the one above.

## 7. library-lines.fk: the library's cells

`docs\examples\library-lines.fk`, plot 200x200:

```
import SmelterPair, AsmCell1 from "cells.fk"

kind CableCell = AsmCell1<recipe=copper-cable, ins=copper-plate, out=copper-cable>

ore   = Chest<requester, item=copper-ore, rate=3/s> @(4, 2)
coal  = Chest<requester, item=coal, rate=0.3/s>     @(14, 2)
smelt = Stack<cell=SmelterPair, n=5, plate=copper-plate, ore=copper-ore> @(10, 8)
cable = Stack<cell=CableCell, n=3>                  @(30, 8)
box   = Chest<provider, limit=8>                    @(36, 22)

net ore_:  ore -> smelt.f_in
net fuel:  coal -> smelt.f_in
lanes ore_ | fuel
net plates: smelt.pw_out, smelt.pe_out -> cable.in_in
net wire:   cable.out_out -> box
```

```
fk check library-lines.fk
fk rates library-lines.fk
```

```
check library-lines: 58 machines, 46 nets, 0 check lines
  stack cable: 3 x AsmCell1 at rot 0, box 30,8..37,17 (7x9), origin 30,14 (on its edge); grows north; head cable.0 at 30,14..37,17
  stack smelt: 5 x SmelterPair at rot 0, box 10,8..21,18 (11x10), origin 10,16 (on its edge); grows north; head smelt.0 at 10,16..21,18
```

Each `stack` line says where a Stack lies as the layout lays it: its box, its origin (the point
`@(x, y, rot r)` turns it about), the way its cells grow and its head, the first cell. A turned
Stack turns about its origin, so its box can lie west or north of the `@(x, y)`: `fk explain
library-lines.fk smelt` lists the box, the growth and the head each `rot` would give, and its
cells' boxes.

```
  smelt/3/w          Furnace        1  0.977  copper-plate 18.33                     copper-plate: cable/0/i takes 3.00/s
  smelt/3/e          Furnace        1  0.977  copper-plate 18.33                     copper-plate: cable/0/i takes 3.00/s
  smelt/4/w          Furnace        1  0.890  copper-plate 16.69                     copper-ore short on ore_
  smelt/4/e          Furnace        1  0.890  copper-plate 16.69                     copper-ore short on ore_
  cable/0/a          Assembler      1  1.000  copper-cable 120.00                    full speed
```

```
library-lines: 46 nets: 46 connected, 0 open, 0 unrouted; 0 SPILL; 217 entities, 217 edges, 2 underground pairs
```

**The idea.** The library's cells make iron unless you say. A Stack passes every parameter but
its own (`cell`, `n`, `head`, `built`, `duty`, `dnp`) to each cell, so `plate=copper-plate,
ore=copper-ore` turns five SmelterPairs to copper; `kind CableCell = AsmCell1<...>` names a cell
with its three parameters set, and `Stack<cell=CableCell>` takes the kind. The two plate belts of
the pairs (`pw_out`, `pe_out`) join into the cable line's one feed. 3 ore/s is a little short of
ten furnaces, and the rates show it where the belt does: the first four pairs at 98%, the last
at 89%.

The cells of `game\cells.fk` (this table is checked against the file by a test):

| cell | what | ports |
|---|---|---|
| `FurnaceCell<plate, ore>` | an electric furnace, ore up one belt, plates down the other: one lane of plates, about 12 to a yellow lane | `ore_in`/`ore_out`, `pl_in`/`pl_out` |
| `FurnacePair<plate, ore>` | two electric furnaces facing each other across the plate belt: both lanes, 24 furnaces to a yellow belt | `oa_*`, `ob_*`, `pl_*` |
| `StoneFurnaceCell<plate, ore, fuel=coal>` | a stone furnace, ore and fuel on the two lanes of one belt | `f_in`/`f_out`, `pl_in`/`pl_out` |
| `SmelterPair<plate, ore, fuel=coal>` | two stone furnaces back to back on one ore and fuel belt, plates out both sides: 24 furnaces to a yellow lane of ore | `f_*`, `pw_*`, `pe_*` |
| `SmeltColumn<plate, ore>` | three FurnaceCells in a column, the ore along its foot; stacked east, a bus of plate belts (chapter 8) | `ore_in`/`ore_out`, `pl` |
| `AsmCell<recipe, ins, out>` | an assembler, two ingredients on the two lanes of one belt (`ins=A\|B`), its product down the other | `in_*`, `out_*` |
| `AsmCell1<recipe, ins, out>`, `GearCell` | the same with one ingredient; `GearCell` is a kind of it with gears set | `in_*`, `out_*` |
| `CircuitCell` | green circuits: three cable assemblers to two circuit assemblers, handing straight across. Two cells: 480 circuits/min | `wi_*`, `wo_*`, `cu_*`, `eo_*`, `ei_*` |
| `LabCell<packs>` | a lab, two packs on the two lanes of one belt (red and green unless you say) | `p_in`/`p_out` |
| `LabColumn<packs>` | six LabCells and a header of one belt a pack; stacked east, a lab field | `r_*`, `g_*` |
| `DrillCell<resource>` | an electric drill dropping its ore onto the belt through the cell: one lane, 15 drills to a yellow lane | `ore_in`/`ore_out` |
| `DrillPair<resource>` | two drills facing each other across the ore belt: both lanes | `ore_in`/`ore_out` |
| `WrappedDrillCell<resource>` | a DrillCell built from a wrapped machine (`drill.json`, one drill named `d`): the way to build cells of any machine you captured | `ore_in`/`ore_out` |
| `AcidDrillCell` | an electric drill on uranium, its acid through the cell on a pipe | `acid_*`, `ore_*` |
| `GateCell<item, items, amount=auto>`, `GateCellR<item, items, amount=auto>` | a sushi loop's source: loads its item while the loop holds less than `amount` (`GateCellR` on the right lane) | `s_in`/`s_out` |
| `MallCell<recipe, items>` | a maker on a sushi loop, and its provider chest | `s_in`/`s_out` |
| `BeltEndBuffer<items>`, `ChestEndBuffer<items>` | a sushi loop's end buffer: a belt through, or a chest | `i`, `o` |
| `Hysteresis<in, out, lo, hi>` | a latch: `out` turns on below `lo` and off again above `hi` | none: name its parts (chapter 10) |

`fk explain FILE INST` shows any instance as its exact entities, with its size and where its
belts attach:

```
fk explain gears.fk gears
```

```
gears = AsmRow<n=2, recipe=iron-gear-wheel> origin 6,2 rot 0 sig 9bdeea0726
  machines  gears/m0..m1  (2 x assembling-machine-1, recipe iron-gear-wheel)
  in   in1  net plates_in      items iron-plate                     attach 6.5,2.5 E   carriers gears/f0..f1, gears/in1b0..in1b5
  out  out  net gear           items iron-gear-wheel                attach 6.5,8.5 W   carriers gears/o0..o1, gears/outb0..outb5
  box      (0,0) (5,6) (its own frame)
```

**What goes wrong here.** A parameter a module declares without a default and an instance leaves
out is refused, naming it; a parameter a module does not declare is refused too. `unknown
template` is the refusal for a kind no file defines: import it (`import SmelterPair from
"cells.fk"`), or check the name against the table.

## 8. ribbon-bus.fk and bus4.fk: belts side by side, and a bus

`docs\examples\ribbon-bus.fk`, plot 200x200:

```
import SmeltColumn from "cells.fk"

ore  = Chest<requester, item=iron-ore, rate=7.5/s> @(0, 4)
cols = Stack<cell=SmeltColumn, n=4, plate=iron-plate, ore=iron-ore> @(4, 0)
box  = Boxes @(60, 30)

net feed: ore -> cols.ore_in
net each plates: cols[*].pl -> box
```

(`Boxes` is a sealed module of four provider chests with an `in` port each; the file has it.)

```
fk build
fk look --design --zoom 4
```

`out\route.txt` ends with the ribbon:

```
  ribbon    plates: 4 belts side by side (plates_0, plates_1, plates_2, plates_3), belts 3 2 1 0 from left to right looking along it; head 13,15 S, tail 60,29 S; 2 bus turns, 0 crossings, 179 belts, 0 underground ends; 1 belt starts where its driver's belt does, 3 from a belt laid to it; 4 belts end where its consumer's belt starts, 0 on in a belt of its own
```

```
ribbon-bus: 60 nets: 60 connected, 0 open, 0 unrouted; 0 SPILL; 495 entities, 477 edges, 4 underground pairs
```

```
look nauvis --source design: 1 plots, 435 entities, 0 invariant problems; zoom 4
render: design, zoom 4 (a cell is 4x4 tiles), x -2..65, y -2..36
   -2 ..FF.FF^Fv^Fv....
    2 C+FF+FF^Fv^Fv....
    6 v.FF+FF^Fv^Fv....
   10 >>>>>>>>>>>>v....
   14 ...v.+v..>>>>>>>v
   18 ...>>>>>>>>>>>>vv
   22 ......+....+...vv
   26 ......RR....RR+vv
   30 ...............vv
   34 ...............+.
cells: F furnace, R roboport, C chest, ^ belt north, > belt east, v belt south, + pole, . free
```

**The idea.** Cells within cells: a `SmeltColumn` is a Stack of three FurnaceCells with the ore
along its foot, and four columns stand side by side sharing the ore. `cols[*].pl` is every
column's plate port, and `net each` makes one net per cell, `plates_0` to `plates_3`, column k to
the box's port k. The router lays them as one **ribbon**: side by side, in order, turning
together. On paper the 12 furnaces make 450 plates/min, 112.5 to each belt.

**A bus.** `docs\examples\bus4.fk` (plot 54x25) is a river of iron: you keep adding
more iron inputs to it, and pull iron out when you need it:

```
bus   = Bus<belts=4, length=54, item=iron-plate, load=s11, tap=n26|s33> @(0, 10)
net iron1: smelt -> bus.load1             # the smelters' plates onto the bus
net fe:    bus.tap1 -> gears              # the gears take what they need first
net spare: bus.tap2 -> box                # the rest into the logistic network
```

Four belts run east; a load from the south at tile 11 merges into all four by a staircase of
splitters, two taps pull out by staircases of their own. `fk rates bus4.fk` treats it as a pool:

```
  bus                Bus            3      -  iron-plate 150.00                      pool: loads bring 2.500/s, taps would take 2.000/s
```

```
bus4: 7 nets: 7 connected, 0 open, 0 unrouted; 0 SPILL; 368 entities, 377 edges, 2 underground pairs
```

In the game the first tap along the bus takes its fill first. `bus4.json` beside it is the
hand-laid demo exactly as it was placed (`Literal<file="bus4.json">` pastes it as it is).

**What goes wrong here.** A ribbon with no path fails every net of it and lays none: `no-route`
on each, and the `ribbon` line says where it stopped. `tap-too-early`: a tap written before any
load, so nothing feeds the bus there. `partly-connected` on the bus's own net: a load after a tap
never reaches it.

**Aside: bus4ribs.fk.** A bus may bind its ports with a list instead of pins, each entry a named
net in port order, and a sealed module hangs on it as a rib (plot 100x40):

```
bus  = Bus<belts=4, item=iron-plate>(in1: feed, r0: rib0.iron, r1: rib1.iron,
                                     r2: rib2.iron, r3: rib3.iron) @(10, 20)
```

`fk contract bus4ribs.fk` is every sealed module's contract from the rate model, what each port
needs and what it gets:

```
contract bus4ribs: 4 sealed instances
  rib0: out iron-gear-wheel 1.0/s via box0/c0 (got 1.0) | in iron-plate 2.0/s via bus tap n7 (got 2.0)
  rib1: out iron-gear-wheel 1.0/s via box1/c0 (got 1.0) | in iron-plate 2.0/s via bus tap n13 (got 2.0)
  rib2: out iron-gear-wheel 1.0/s via box2/c0 (got 1.0) | in iron-plate 2.0/s via bus tap n32 (got 2.0)
  rib3: out iron-gear-wheel 1.0/s via box3/c0 (got 1.0) | in iron-plate 2.0/s via bus tap n52 (got 2.0)
```

`bus4ribs: 18 nets: 18 connected, 0 open, 0 unrouted; 0 SPILL; 446 entities, 439 edges, 4 underground pairs`.

## 9. mall-loop.fk, mall.fk, belt-switch.fk: malls and circuits

`docs\examples\mall-loop.fk`, plot 200x200: one belt of iron, copper and gears runs in a loop past
four makers:

```
import GateCell, GateCellR, MallCell, BeltEndBuffer from "cells.fk"

g1 = GateCellR<item=iron-plate,     items=iron-plate|copper-plate|iron-gear-wheel> @(4, 23)
g2 = GateCell<item=copper-plate,    items=iron-plate|copper-plate|iron-gear-wheel> @(6, 20)
g3 = GateCell<item=iron-gear-wheel, items=iron-plate|copper-plate|iron-gear-wheel> @(6, 17)
m1 = MallCell<recipe=iron-gear-wheel, items=iron-plate|copper-plate|iron-gear-wheel> @(6, 14)
m2 = MallCell<recipe=copper-cable,    items=iron-plate|copper-plate|iron-gear-wheel> @(6, 11)
m3 = MallCell<recipe=transport-belt,  items=iron-plate|copper-plate|iron-gear-wheel> @(6, 8)
m4 = MallCell<recipe=pipe,            items=iron-plate|copper-plate|iron-gear-wheel> @(6, 5)
e  = BeltEndBuffer<items=iron-plate|copper-plate|iron-gear-wheel> @(6, 2)

net l1 limited "the gates hold the loop": g1.s_out -> g2.s_in
...                                                  # l2 to l7, cell to cell
net back limited "the end buffer feeds the head": e.o -> g1.s_in
```

```
fk check mall-loop.fk
fk rates mall-loop.fk
```

`fk check` ends with the advice that says what each gate's `amount=auto` became:

```
  advice gate-auto net g1/s: auto holds iron-plate below 160: 40 s of the 4/s its loop's machines take (m1/a, m3/a, m4/a), and at least 2 crafts each
  advice gate-auto net g2/s: auto holds copper-plate below 40: 40 s of the 1/s its loop's machines take (m2/a), and at least 2 crafts each
  advice gate-auto net g3/s: auto holds iron-gear-wheel below 40: 40 s of the 1/s its loop's machines take (m3/a), and at least 2 crafts each
```

`fk rates` has a `BUFFER` line per item of the end buffer:

```
  BUFFER e: +0.0/min copper-plate (steady, its gated sources top up what goes out: in 30.0, out 30.0)
  BUFFER e: +0.0/min iron-gear-wheel (steady, its gated sources top up what goes out: in 30.0, out 30.0)
  BUFFER e: +0.0/min iron-plate (steady, its gated sources top up what goes out: in 120.0, out 120.0)
```

```
mall-loop: 20 nets: 20 connected, 0 open, 0 unrouted; 0 SPILL; 96 entities, 88 edges, 1 underground pairs
```

**The idea.** A mixed belt (a **sushi** net) runs while no item piles up. Each `GateCell` loads
its item only while the whole loop, read on a wire (`wire lw red: s` and `set s: read=hold-all`
inside the cell), holds less than its amount, and `net ... when lw.$item < $amount` is the gate:
every inserter of the net moves items only while the condition holds. The `BeltEndBuffer` feeds
what passed every maker back onto the head, so nothing has nowhere to go. `limited "why"` on a net
says your design limits what goes on it, and quiets `CLOG` for that net. In the lab this file ran
30 game minutes with the belt never stopped.

**mall.fk** (plot 34x44) is a mall of single assemblers with no loop: `Assembler<recipe>` stands
anywhere, rows and single machines mix, and the router lays the belts between them. `fk check
mall.fk`: `check mall: 12 machines, 8 nets, 0 check lines`; `mall: 8 nets: 8 connected, 0 open, 0 unrouted; 0 SPILL; 140 entities, 131 edges, 3 underground pairs`. A chest one tile from its
machine (`bbox`, `ibox`) gets a single inserter and no belt. The limit on a maker is a `set` line
on the hand that has the job (`set ins.out -> ibox: logistic=inserter<50`: wait while the network
holds 50), LANGUAGE.md "Properties on objects".

**belt-switch.fk** (plot 64x70) is a production switch on a belt, the lab's steel bay: a sealed
`SteelMod` of beaconed furnaces (chapter 6's `FurnB`), and around it a bay whose radar reads the
hub's flags on a universe channel, green for what the hub holds and red for what it wants:

```
  sd     = Entity<name=radar, cb.mode=2, cb.universe_channel={type: virtual, name: signal-1}> @(15, 62)
  want_p = Decider<if="green.steel-plate < red.steel-plate", out="steel-plate=1"> @(17, 62)
  want_t = Decider<if="green.iron-plate < red.iron-plate", out="iron-plate=1">    @(18, 62)
  wire sdr red:   sd -> want_p.in, want_t.in
  wire sdg green: sd -> want_p.in, want_t.in
  wire sw red:    want_p.out, want_t.out
  net out_ items steel-plate: c1.st_out -> out when sw.steel-plate > 0
  net tap_ items iron-plate:  c1.fe_tap -> out when sw.iron-plate > 0
  lanes out_ | tap_
```

```
fk check belt-switch.fk
fk build
```

```
check belt-switch: 178 machines, 116 nets, 3 check lines
  limited net take: the bay's switch stops each lane while the hub has enough
  gate-open net bay/out_: gated (sw.steel-plate > 0): the rate model takes it as always open; a behave block on bay/sw with a cycle says how often it runs
  gate-open net bay/tap_: gated (sw.iron-plate > 0): the rate model takes it as always open; a behave block on bay/sw with a cycle says how often it runs
```

`out\floorplan.txt`, where the build lays the circuits:

```
circuits belt-switch: gated net bay/out_: 1 carrier if=steel-plate>0 on bay/sw
circuits belt-switch: gated net bay/tap_: 1 carrier if=iron-plate>0 on bay/sw
```

```
belt-switch: 116 nets: 116 connected, 0 open, 0 unrouted; 0 SPILL; 690 entities, 638 edges, 0 underground pairs
```

A gated net whose route has no inserter or pump is switched at its trunk belt, the first belt
every driver's items pass (`1 carrier`): a wire to a belt, enable or disable. The two output nets
stop in the bay when the hub has enough: a bay's output stops in the bay, not at the hub's
filters. `cb.FIELD=` writes any setting of any building as the game's blueprint
names it (the radar's channel here); `Decider<if, out>` is a decider combinator, `x.in` and
`x.out` its two sides.

**A wire into a sealed module: a wire port.** A sealed module keeps its machines to itself, so a
wire from the parent to `fe_start.g1` is refused. The module declares a circuit connection point
on its edge instead, and gates its machines on it; the parent wires to the port as to any end:

```
module IronStart box (0,0) (17,32) {
  port gear_ctl : wire red @(7, 0, n)                     # a circuit point on the north edge, column 7
  g1 = Assembler<recipe=iron-gear-wheel> @(8, 19) when gear_ctl.iron-gear-wheel < 100
  ...
}
fe_start = IronStart @(26, 84)
set bus_ge: read=hold-all                          # the bus belt's gears, read whole
wire gear_ctl red: bus_ge -> fe_start.gear_ctl
```

The outer wire and the port's wire are one network (named by the outer one), laid between the
real ends: the bus belt's reader and g1 directly when they are within a wire's reach, else through
a medium pole on the port's tile (`wire gear_ctl: through port fe_start.gear_ctl on a
medium-electric-pole at 33.5,93.5`) and the poles the area has. A port used inside that no
wire outside reaches, or one wired outside that nothing inside uses, is a `no-wire` line on
`port fe_start.gear_ctl`.

**What goes wrong here.** `CLOG net NAME: a, b share one belt: one that comes faster than it is
used can fill it and stop the others ...` is the loud line of any sushi net; `limited "why"`
quiets it once your design has a limit, `net NAME split:` gives each item a lane of its own.
`no-limit m1/box, m2/box, m3/box, m4/box: no limit=: what reaches them goes into the logistic
network without end`: the MallCell's chests have no limit, by design in a loop (the gates limit
the loop). `gate-open`: the rate model takes a gated net as always open, so the numbers are the
machines' full speed. `feed-rides-on belt-switch net take: iron-plate rides the belt into box/c0
with steel-plate: ...`: here one chest takes both lanes; in the base the hub takes each lane with
a filtered inserter of its own. `bootstrap net mall/fe: its route needs 68 transport-belt and 5
inserter: transport-belt: the only maker (mall/belt) takes iron-plate from this same net; ...`: the
mall's own route needs items only the mall makes; stock them first, or build those makers first.

**Aside: early-mall.fk and compact-mall.fk.** Two malls laid for few belts. `early-mall.fk`
(plot 49x24): every machine within 3 tiles of what it feeds, so 24 of its 30 nets are inserters
only (`early-mall: 30 nets: 30 connected, 0 open, 0 unrouted; 0 SPILL; 217 entities, 217 edges, 5 underground pairs`). `compact-mall.fk` (plot 50x16): rows with no gap between
chains and a 1-tile gap inside a chain, two rows facing one corridor, one products net into one
unlimited chest with the limit at each maker (`set yu.out: logistic=underground-belt<50`);
`compact-mall: 20 nets: 20 connected, 0 open, 0 unrouted; 0 SPILL; 299 entities, 305 edges, 6 underground pairs`. Its `fk check` asks `advice limited-why net products: limited says something
limits what goes on it: say what, so a reader sees it where CLOG would be`.

**layout.fk** (plot 34x44) is mall.fk with every `@(x, y)` taken off. An instance without a hint
is unplaced: nothing lays it, and its nets stay unrouted. `fk layout` places them by routability,
the instances moving under a potential that keeps the belts between them short and uncrowded:

```
fk layout layout.fk --plot 0,0,33,43
```

```
layout layout: 11 instances, 11 placed now, 0 kept, 0 fixed; 8 nets; frame 34x44 (--plot)
  fein  = Chest<requester, item=iron-plate, rate=2/s> @(11, 12)
  cuin  = Chest<requester, item=copper-plate, rate=1/s> @(17, 21)
  gear  = Assembler<recipe=iron-gear-wheel> @(13, 14)
  belt  = Assembler<recipe=transport-belt> @(9, 10)
  ins   = Assembler<recipe=inserter> @(12, 8)
  cable = Assembler<recipe=copper-cable> @(18, 16)
  circ  = Assembler<recipe=electronic-circuit> @(16, 12)
  pipe  = AsmRow<n=2, recipe=pipe> @(9, 7, rot 2)
  bbox  = Chest<provider, limit=4, rate=0.1/s> @(10, 5)
  ibox  = Chest<provider, limit=4, rate=0.1/s> @(13, 3)
  pbox  = Chest<provider, limit=4, rate=0.1/s> @(8, 0)
  estimated belts 62 -> 4 over 8 nets; every net reaches its consumers; 0 hot tiles; 13 sweeps
  took 1.0 s (fkroute)
```

One source line per instance it placed, in the file's own syntax, ready to paste; `--write` puts
them into the file by each instance's line (an existing hint is replaced, a trailing comment kept),
and prints `wrote 11 hints into layout.fk`. Then the file builds like any other: `fk build` gives `layout: 8 nets: 8 connected, 0 open, 0 unrouted; 0 SPILL; 65 entities, 62 edges, 1 underground pairs`, 52 belt pieces where the hand layout of mall.fk takes 132. The
`--plot` is the frame the instances stay inside (the surface file's plot when one is beside the
file); `--all` moves the placed instances too; `--sweeps N` caps the search (default 150; this
file stops on its own after 13).

**The idea.** The router's own cost model, relaxed to a field: for every net, the belt distance
from its drivers' belt tiles to its consumers' (two tiles out from a machine, the inserter's tile
between free; a row's belt end) over the ground the instances leave free (tunnels count as the
router counts them), weighted by the net's belts from the rate model; a price on every tile that
more than one of those relaxed routes crosses. A sweep offers each instance its neighbours'
positions (one and two tiles along each axis, the four rotations; overlaps and the frame's edge
are hard) and takes the move that lowers the total most; after a sweep the price rises where
routes crowd (`hot tiles`) and decays elsewhere, so crowded corridors become dear and what sits on
them moves apart. `estimated belts 62 -> 4` is that relaxed distance before and after, in tiles:
a number to compare layouts by, not the route (the router lays it; a chest beside its machine is
an inserter and no belt). It is a check, never a gate: an instance that fits nowhere is a
`no-fit` line, a consumer no driver can reach is named, and nothing is written without `--write`.
The kernel runs it in a second (`took 1.0 s (fkroute)`); without the native kernel the same loop
runs in Python, about a minute for this file. A sealed module is laid out inside its own frame
with its ports fixed: `fk layout grove.fk Grove`; a Stack inside it moves as one body.

**Two rounds.** The estimate is a relaxation; the router's count is the truth, and the second
round starts from it. `fk layout layout.fk --from out --write` reads the last build's output
(the net files the route step wrote, `out\design\layout\nets`): every routed net's real carrier
count stands for the relaxed `before`, and the build leaves the tiles its
nets fought over in `out\design\layout\pressure.json`, which seeds the price field. The loop is by
hand, each tool consuming the one before: round 1 is `fk layout layout.fk --write` (`estimated
belts 62 -> 4 over 8 nets`) and `fk build` (15 belt pieces of the nets' own;
the AsmRow lays its own belt besides); round 2:

```
fk layout layout.fk --from out --write
```

```
layout layout: 11 instances, 0 placed now, 11 kept, 0 fixed; 8 nets; frame 34x44 (--plot)
  from out/design/layout/nets: 8 of 8 nets routed by the last build; no negotiation record (the route step writes design/layout/pressure.json for the units it negotiates): the price field starts at zero
  per net, real -> estimated: belts 4 -> 0, cab 0 -> 0, circs 1 -> 0, cu 0 -> 0, fe 7 -> 3, gears 1 -> 0, inss 0 -> 0, pipes 2 -> 1
  real belts 15 -> estimated 4 over 8 nets; every net reaches its consumers; 0 hot tiles; 4 sweeps
  took 0.2 s (fkroute)
  nothing to write
```

`0 placed now, 11 kept`: the real costs rank the layout as the estimate did, nothing moves, and
the second build keeps every route (`layout: 0 routed, 8 kept (8 pinned from the committed
.fkp), 0 failed, 1 pass`): `layout: 8 nets: 8 connected, 0 open, 0 unrouted; 0 SPILL; 65 entities, 62 edges, 1 underground pairs`. A round pays where the real router disagrees with the
relaxation: on grove.fk the pairs cost 10 real belts against 12 to 14 estimated, and the `--from
out` round reads `real 68 -> estimated 71` for Grove's 8 nets and nudges its four Stacks by a
tile. A net the build did not route keeps its estimate and is named (`fe (unrouted) keeps its
estimate`); with no build of the file in `out`, the line says `no net of layout was built there`.

**territory.fk** (plot 40x40) is two sealed modules with no positions. Sealed modules without an
`@` are placed as **territories**: each is a seed with an area need (its declared frame with 50 %
room round it, so neighbouring cells meet; a module without a `size` needs three times its
instances' footprints), its territory is its cell in a weighted Voronoi diagram over the plot (the
weights adapted until every cell holds its need; a tile nearer the plot's edge or a blocked region
than any seed belongs to no one), and the same sweep moves the seeds until the belts between the
modules' ports are short. A net weighs what the modules declare behind their ports (the makers'
full-speed output on one side, the consumers' appetite on the other, the smaller of the two in
belts): here the gear belt is one belt, in a base a furnace column's ore pulls three or four times
as hard as a circuit trickle.

```
fk layout territory.fk --plot 0,0,39,39
```

```
layout territory: 2 modules, 2 placed now, 0 kept, 0 fixed; 1 nets; plot 40x40 (--plot); territories (fkroute)
  a = Maker @(28, 0)
  b = Taker @(32, 15, rot 3)
  cell a: 95 tiles of 96 needed (98 %)
  cell b: 126 tiles of 96 needed (131 %)  (over its need)
  estimated belts 32 -> 4 over 1 nets; every net reaches its consumers; 0 hot tiles; 9 sweeps
  shared boundary: 1 of 1 nets between modules have their cells touching
  territories: out\territories.json
  took 0.0 s (fkroute)
```

One `cell` line per module gives its territory's area against its need (`under its need` or
`over its need` when it misses by more than 5 %: a check, not a gate; a small frame's ring of
tiles comes whole, so `b` is left over its need rather than under it); `shared boundary` says
which nets between modules have their cells touching, so their ports stand on a common boundary;
`out\territories.json` holds every cell as row runs with the module's position, need, area and
port tiles. A port stands where its belt leaves the frame: the tile outside a pinned `@(2, 9, s)`, or,
unpinned, outside the frame's side at the tile nearest the partner; the walk between ports keeps
out of every placed frame, as the router does, crosses the two modules' own cells for free and
pays a tile per tile inside a third's. A declared frame is the module's claim inside its cell;
the cell is the frame with room round it, so two neighbours' cells meet. The sweep refines its
step (32 down to 1 tile) when nothing moves or the estimate has not fallen for five sweeps, and
stops at the finest. `--write` puts the hints in, and `fk build` gives
`territory: 4 nets: 4 connected, 0 open, 0 unrouted; 0 SPILL; 22 entities, 17 edges, 0 underground pairs` (30 entities and 25 edges in wave 1, when the two frames stood apart).

**On a surface.** The same command on the top level of a surface's design, `fk layout
nauvis.fk`, takes the surface file's plot as the box and its terrain (`terrain map`:
`map.terrain.json` beside the design, what `read_terrain` reads) as the ground: water is an
obstacle no cell crosses, and **ore is ground no module takes but one pinned on it**. A cliff
is not an obstacle here: Nauvis cliff lines cross everything, so a frame may stand over one
(the module's line says `(37 cliff tiles in its frame)`), and `fk layout nauvis.fk MODULE
--all` then lays the module's inside round the cliffs under it. A module instance with
`@patch(iron-ore)` is pinned: its seed is the centroid of the nearest iron patch
(`@patch("iron-ore#2")` names the second largest), its cell the patch's tiles grown to its need, and it does not move; the other modules' cells and frames stay off
every patch. Two mines and a smelter on a 120x120 plot with two iron patches, a copper patch
and a lake across the middle (`tests/test_territory.py`, `PINS`):

```
layout world: 3 modules, 3 placed now, 0 kept, 0 fixed; 2 nets; plot 120x120 (--plot); territories (fkroute)
  mine = Mine @(68, 19) @patch(iron-ore)
  mine2 = Mine @(2, 96) @patch("iron-ore#2")
  smelt = Smelt @(71, 38, rot 1)
  ground t: 600 blocked tiles (water, cliffs), 464 ore tiles in 3 patches; ore is blocked ground for every module but a pinned one
  cell mine: 576 tiles of 576 needed (100 %)  pinned on iron-ore#1
  cell mine2: 576 tiles of 576 needed (100 %)  pinned on iron-ore#2
  cell smelt: 600 tiles of 600 needed (100 %)
```

`--write` puts `@(x, y)` beside the `@patch` (the build places the module there; the pin stays
the design's word), and `out\territories.json` marks the cell `"pinned": "iron-ore#1"`. Without
a terrain file the pin is a note (`no-terrain`) and the module is placed as a movable one.

**compact.fk** is a sealed module laid out loose: a box (0,0) (39,29) round two assemblers and a
beacon. `fk compact` squeezes a sealed module round what it holds:

```
fk compact compact.fk Spread
```

```
compact Spread: 2 bodies from 3 instances, 3 ports, 3 nets; frame (0,0) (39,29); pull 200, gap 1, margin 2
  squeeze 1: frame (0,0) (39,29) -> (13,6) (24,21) (84.0% less), estimated belts 97, 10 sweeps
  squeeze 2: frame (13,6) (24,21) -> (13,6) (24,19) (12.5% less), estimated belts 25, 6 sweeps
  squeeze 3: frame (13,6) (24,19) -> (13,6) (24,18) (7.2% less), estimated belts 19, 6 sweeps
  squeeze 4: frame (13,6) (24,18) -> (13,6) (24,18) (0.0% less), estimated belts 17, 4 sweeps
  squeeze 5: frame (13,6) (24,18) -> (15,8) (22,16) (53.9% less, forced), estimated belts 9, 4 sweeps
  squeeze 6: frame (15,8) (22,16) -> (15,8) (22,16) (0.0% less), estimated belts 9, 4 sweeps
    no frame a twenty-fifth smaller holds the bodies pushed in: stop
```

(each `squeeze` line ends with its seconds). The module's origin never moves: the frame is a box
about it that shrinks round the bodies where they stand. With `--write` it prints `wrote 7 lines
into compact.fk: box (15,8) (22,16)` and the file holds `module Spread box (15,8) (22,16)`, its
origin now well outside its area, the ports at `@(15, 8, n)`, `@(17, 16, s)` and `@(22, 16, e)`,
`g` at `@(16, 11)`, `b` at `@(19, 11)` and `h` at `@(19, 15)`; `s = Spread @(0, 0)` still puts
every machine where it stood. Built on a 60x60 plot the loose file gives `compact: 3 nets: 3
connected, 0 open, 0 unrouted; 0 SPILL; 112 entities, 104 edges, 0 underground pairs` (93 belt
pieces); the squeezed one `compact: 3 nets: 3 connected, 0 open, 0 unrouted; 0 SPILL; 32
entities, 28 edges, 0 underground pairs` (18).

**The idea.** The layout Lagrangian above, with one more term: a **pull** on every body toward the
frame's centre, its footprint times its distance (`--pull`, milli-tiles per tile per 100 tiles of
footprint), so a body moves inward while its belts grow by less than the pull it gains. What
touches moves as one rigid **body**: the beacon stands against `g`, so the two move together and
`g` keeps its beacon (a column with its loose beacons, two stacks built against each other); a
body never turns, and keeps `--gap` free tiles (default 1) from every other one, the channel a
pole or a belt needs. After the sweeps, the box round the bodies (footprints and belt ends) grown
by `--margin` (default 2) becomes the new frame, and each port slides along its own side to face
its partner's belt end inside (`gears` from `@(30, 29, s)` to `@(17, 16, s)`). It squeezes again in the smaller
frame; when a squeeze takes less than 1 % (a body held at the edge by its port's belt, squeeze 4)
the next one is **forced**: the frame loses a twenty-fifth of each side (two tiles at least) at
each end, on both axes, else the height alone, else the width alone, and the bodies past the
margin are pushed in, each pushing what it meets with the gap kept; when no push holds, the bodies
the smaller frame no longer holds are placed again where they fit nearest their partners (here
squeeze 5). The ports slide in with the edge. A squeeze where a body fits nowhere or a net cannot
reach its consumers goes back to the frame before and stops; here the next frame, 4 by 5, would
leave no room for the margin. Without a module it squeezes every sealed module of the top level that holds placed
modules (a river's columns, the core's stacks; not a mine on ore or an oil field on its wells).
`--world` then takes the squeezed modules' `@(x, y)` off the top level and lets the territory
placer (`fk layout FILE --write`) place them again round what is pinned. `--build FKB --loop N`
is the whole loop on paper: squeeze, build each squeezed module alone (its own plot, `fk build`
in `compact\alone-rN\<module>`), place, `fk build FKB`, read
`report_checks` and the layout, round after round, loose to tight (the first round a tile looser
in gap and margin, then the margin a tile tighter each round, the pull doubling). A module that
leaves a net unrouted alone, or on its own level in the world (the route's `level` lines), goes
back to the best round's file and is squeezed again with gap and margin a tile looser (two at
most, then it is frozen there); the others go on tightening. A net unrouted
only on the top level puts the best round's sources back and stops. Every round's sources,
`.fkp` and numbers stand in `compact\rN` beside the file and `compact\state.json`, the best round
that routed every net in `compact\best`.

## 10. power-shed.fk and steam.fk: power

`docs\examples\power-shed.fk`, plot 200x200:

```
import LabColumn, Hysteresis from "cells.fk"

power main: cover all                 # everything the labs domain doesn't name
power labs: cover field               # the lab field, its own network

s1 = Entity<name=solar-panel> @(1, 1)          # and s2, s3, s4
acc  = Accumulator<read=A> @(1, 6)
acc2 = Accumulator         @(4, 6)

signal A = signal-A
signal S = signal-S
shed = Hysteresis<in=A, out=S, lo=20, hi=80> @(8, 6)
wire level green: acc -> shed.latch.in
sw = PowerSwitch @(13, 6) when shed.hold.S = 0

copper feed: main -> sw.left
copper load: sw.right -> labs

red   = Chest<requester, item=automation-science-pack, rate=1/s> @(18, 26)
green = Chest<requester, item=logistic-science-pack, rate=1/s>   @(18, 28)
field = Stack<cell=LabColumn, n=2> @(24, 6)
net r: red -> field.r_in
net g: green -> field.g_in
```

```
fk check power-shed.fk
fk build
```

```
check power-shed: 54 machines, 42 nets, 0 check lines
```

`out\cover_power.txt`:

```
power-shed: domain main (cover all): cover power power pole=medium-electric-pole: 6 poles (2 bridging, 0 existing); 10/10 electric entities covered; 1 wire component
power-shed: domain labs: cover power-labs power pole=medium-electric-pole: 4 poles (0 bridging, 0 existing); 24/24 electric entities covered; 1 wire component
power-shed: copper feed: power/p3 to sw/m0.left
power-shed: copper load: power-labs/p4 to sw/m0.right, 1 bridge pole added (power-labs/p4)
```

```
power-shed: 42 nets: 42 connected, 0 open, 0 unrouted; 0 SPILL; 170 entities, 150 edges, 2 underground pairs
```

**The idea.** Power is its own step: `cover_power` lays the poles, so put none in the source. A
design with more than one `power` line has one electric network per line, a **domain**; `copper
NAME: A -> B` joins two domains, or a domain and a switch's side. The library's `Hysteresis` is a
decider whose output feeds back to its input: `S` turns on when the charge `A` falls below 20 and
stays on until it is back above 80, so the switch does not flicker round one threshold; `when
shed.hold.S = 0` closes the switch while nothing is shed. In the lab the switch opened at 19.2%
charge and closed at 79.6%, once each way.

**steam.fk** (plot 16x26) is the power plant: `OffshorePump`, two `Boiler<fuel=coal>`, four
`SteamEngine`, coal from a requester; `net water: pump -> b1, b2` and `net steam: b1, b2 -> e1,
e2, e3, e4` are pipes. `fk check steam.fk`: `check steam: 8 machines, 3 nets, 0 check lines`;
the boilers run `steam 3600.00` a minute each at full speed and the pump at 10%. `out\route.txt`:

```
  routed    steam: 2 -> 4, 6 pipes, 1 pipe-to-ground pair, 2 direct joins
  routed    water: 1 -> 2, 6 pipes, 1 pipe-to-ground pair
```

`steam: 3 nets: 3 connected, 0 open, 0 unrouted; 0 SPILL; 42 entities, 15 edges, 0 underground pairs; 26 fluid boxes, 24 fluid joins, 1 pipe-to-ground pairs`, and it is the one example with no
check line at all: its engines are a generator, so `out\floorplan.txt` says `steam: 3 poles, on a
grid with generation`. Place the plot so the pump stands on the shore with water west of it (`rot
3` faces west).

**What goes wrong here.** `power-short power-shed power main: its machines want 220 kW at full
load and its 4 generators make 168 kW, with its power switches open (solar panels at their day's
average, 42 kW)`: the template's `cover_robots` step gave the plot a roboport, and four panels
do not carry it with the rest of `main`. More panels, or fewer things in the domain; on the lab
(a free surface) the cover lays no roboport and the line does not appear. `no-source`: a domain
with no generator and no copper line to one. `switch-never`: a switch whose `when` can never
change. `domain-overlap`: a machine no pole of its domain can power without reaching another
domain's. `NO_POWER` (every chapter): the factory's poles reach no grid with generation.

## 11. red-chain.fk: a sealed module, compiled once

> **WARNING: every router issue is a hierarchy issue, and the hierarchy is yours.** The router is
> handed one sealed module at a time, and then the trunks between modules. It is never handed a
> base. So a net that fails, a route step that runs for minutes, or a module that reroutes when you
> changed something else is a design fault, not a router fault: the hierarchy is missing or wrong
> where it happened. The fix is always the same and always the designer's: seal the sub-unit
> (`module NAME box (x0,y0) (x1,y1) { port ... }`), build it alone on the lab, then compose, so that a change
> inside one module can never touch another. Each level routes a handful of nets: `fk check` says
> `flat` for a level past 60, and the build's `level` lines give every level's nets, seconds and
> frame (a minute at one level is too long). This chapter is that fix, shown once.

`docs\examples\red-chain.fk`, plot 92x76, is the lab's red-circuit chain: copper and iron smelted
on beaconed furnaces, green circuits, plastic from gas and coal, red circuits, all inside one
sealed module with its ports on the edges. The head of the file:

```
import FurnB, GreenB from "beacon-cells.fk"

kind Asm3   = Machine<entity=assembling-machine-3, modules=productivity-module-2>
kind Chem   = Machine<entity=chemical-plant, modules=productivity-module-2>
kind Beacon = Entity<name=beacon, modules=speed-module-2>
```

Then four more sealed modules (`Plas2`, `RedB`, `PlasPair`, `RedPair`) and the chain itself:

```
module RedMod box (0,0) (73,55) {
  port cu_in   : in  copper-ore | copper-ore @(3, 55, s)
  port fe_in   : in  iron-ore | iron-ore     @(13, 55, s)
  port gas_in  : in  petroleum-gas           @(29, 55, s)
  port coal_in : in  coal                    @(35, 55, s)
  port r_a     : out advanced-circuit        @(73, 40, e)
  port r_b     : out advanced-circuit        @(73, 36, e)

  cua = Stack<cell=FurnB, n=5, plate=copper-plate, ore=copper-ore> @(0, 19)
  fea = Stack<cell=FurnB, n=4, plate=iron-plate, ore=iron-ore>     @(10, 22)
  ga  = Stack<cell=GreenB, n=2>                                    @(20, 20)
  cur = Stack<cell=FurnB, n=3, plate=copper-plate, ore=copper-ore> @(40, 25)
  cu2 = Stack<cell=FurnB, n=3, plate=copper-plate, ore=copper-ore> @(30, 25)
  rp  = RedPair                                                    @(50, 1)
  pl  = PlasPair                                                   @(26, 42)

  net cu:      cu_in -> cua.ore_in, cur.ore_in, cu2.ore_in
  net fe:      fe_in -> fea.ore_in
  net cu1:     cua.pl_out -> ga.in_in
  net fe1:     fea.pl_out -> ga.in_in
  net gas:     gas_in -> pl.gas_in
  net coal_:   coal_in -> pl.coal_in
  net green1:  ga.g_out -> rp.gp_in
  net plastic: pl.plastic_a, pl.plastic_b -> rp.gp_in
  net cu5:     cur.pl_out, cu2.pl_out -> rp.cu_in
  net ra:      rp.r_a -> r_a
  net rb:      rp.r_b -> r_b
}

chain  = RedMod @(2, 4)
```

and stand-ins for the trunks that feed it in a base (two ore requesters, an `InfinityPipe`, a
coal requester, a provider chest on each output).

```
fk check red-chain.fk
fk build
fk status
```

```
check red-chain: 200 machines, 127 nets, 1 check lines
```

`out\route.txt` begins with the store and ends every inner net of a repeated cell with the first
one's layout:

```
red-chain: compiled  stored chain, chain/cu2/0, chain/fea/0, chain/ga/0, chain/pl, chain/pl/p1, chain/rp, chain/rp/red/0 (out/compiled): laid from there wherever each stands next
red-chain: 85 routed, 0 kept, 33 pass-through (0 pinned from the committed .fkp), 0 failed, 1 pass
  level     chain (RedMod): 9 nets searched, 0 failed, 2.7 s, frame 74x56
  level     the top level: 5 nets searched, 0 failed, 0.0 s, frame 87x71
  level     chain/pl/p1 (Plas2): 3 nets searched, 0 failed, 0.0 s, frame 11x8
  routed    chain/cu2/1/o: 1 -> 2, laid as chain/cu2/0 laid it (compiled once)
```

(nine `level` lines in all, one per level that searched: `RedMod` its own nine nets in 2.7 s, the
top level its five trunks, and each sub-module a handful in no time; the 26 other nets inside
`RedMod` are its sub-modules' or pass-throughs, two ports meeting on one edge.)

The 33 `pass-through` nets are counted apart from the routed ones: a Stack's cells meet port to
port on one edge, a drill drops straight onto a belt, two fluid boxes join as they stand; such a
net is connected and lays nothing, and a build that says `0 routed, 85 kept, 33 pass-through`
searched nothing.

```
red-chain: 127 nets: 127 connected, 0 open, 0 unrouted; 0 SPILL; 1071 entities, 1009 edges, 11 underground pairs; 42 fluid boxes, 37 fluid joins, 2 pipe-to-ground pairs
```

`fk rates red-chain.fk`: the two output nets carry `red_a ... 2.832` and `red_b ... 1.844` red
circuits/s to their chests on paper, the red assemblers at 89% (`electronic-circuit short on
chain/ga/0/o`). Measured in the lab (11-07): about 6.9 red circuits/s from the two belts together,
with the lab's own trunks feeding it.

**The idea.** Each sealed module is routed alone in its frame, the innermost first, and every
module routed whole is stored in `game\out\compiled\<module>\<key>.json`. A second copy of the
same cell (`chain/cu2/1`) is laid as the first was; a build that places the module again, moves
it or rebuilds the world lays the stored inside and routes only the nets that cross frames. The
key is a hash of everything the inside is laid to, so a change inside routes it again by itself,
and `fk status` lists the store:

```
compiled: 5 modules, 5 entries (router 5.0.2) in .\out\compiled
  Circuits: 1 entry, current 35bf8f24dccd1b422051
```

(from `busbase.fk`, chapter 12; the first line of `fk status` is the nets: `busbase: 34 nets: 34
routed`). The route step writes one file per net, `out\design\<factory>\nets\<net>.net`, and the
next build starts from them. `fk route NET` lays one net again now and keeps every other route;
`fk hold NET` keeps a route as it stands in every build (`fk unhold` lets it go); `fk seed NET
'splitter 8,30 S'` pins a piece of a net for the router to lay the rest through; `d =
route_compile(d, "MODULE")` in the build script routes a module's inside now and stores it, which a build does anyway for every sealed
inside that routed whole.

**Two rounds: a change inside reroutes only itself.** Move the plastic pair's left cell down a
tile, `p1 = Plas2 @(0, 1)` in `PlasPair`, and build again:

```
red-chain: compiled  chain/pl: not in the store; PlasPair's last entry (15930757) differs in instances, net coal_/goals, net gas/reserved, net plastic_a_/starts, standing
red-chain: compiled  chain/pl/p1: 3 nets laid from the store (Plas2 0ea4f7612fee821f8f78)
red-chain: compiled  stored chain, chain/pl (out/compiled): laid from there wherever each stands next
red-chain: 6 routed, 79 kept, 33 pass-through (83 pinned from the committed .fkp, 3 laid from the compiled store), 0 failed, 1 pass
```

`PlasPair` misses the store and the line says why: its `instances` changed, and the ends of
three of its nets with them. It routes those three (`gas`, `coal_`, `plastic_a_`) in its own
frame; `p1` did not change inside, so its three nets are laid from the store where it stands now;
`PlasPair`'s fourth net and every other route stand (`79 kept`). `RedMod` and `PlasPair` get new
store entries (a key holds its children's keys), and none of `RedMod`'s own eleven nets is
touched. The build ends `red-chain: 127 nets: 127 connected, 0 open, 0 unrouted; 0 SPILL; 1071 entities, 1010 edges, 11 underground pairs; 42 fluid boxes, 37 fluid joins, 2 pipe-to-ground pairs`.
That is the warning's claim, measured: the change reached exactly the module it was made in. Had
the cell moved to where its plastic belt has no column left (`p2 = Plas2 @(13, 0)` does it), the
failure would have been `PlasPair`'s too, a `no-route` line naming its net, and the fix inside
`PlasPair`. Move the whole module instead, `chain = RedMod @(3, 4)`, and the build reads `80
routed, 0 kept, 5 patched, 33 pass-through (80 pinned from the committed .fkp, 79 laid from the
compiled store)`: the 79 inner nets laid from the store where the module stands now, and only the
six trunks outside it patched or routed.

**What goes wrong here.** `CLOG net chain/rp/gp: electronic-circuit, plastic-bar share one belt:
...`: the one check line this file has. `RedPair` carries green circuits and plastic on one net
into its two stacks; the cell inside (`RedB`) writes them as two nets with `lanes g | p`, and
writing `RedPair`'s net the same way would quiet it. `short-feed red-chain net chain/cu:
copper-ore: its drivers make 720.0/min at most, its consumers would take 842.6/min, so they run
at about 85% for it`: eleven beaconed copper furnaces eat more than 12 ore/s. `no-route NAME net
X: ...` with the reason follows a net that found no way; a net inside a sealed module is tried
again with that module's nets, never the whole design's. `crosses-frame`: a net crosses a sealed
frame outside a port. `overlap`: two sealed frames share tiles. A stored entry holding an entity
the force can't build yet is not taken (`not researched here: routed again`). Two lines from the
lab's rules for sealed cells: `no-pole-spot NAME` (cover_power) names an entity inside a sealed
module that no free tile inside the module's frame can hold a pole for, with the frame; a sealed
module powers its own frame, so move the entity into the parent or leave a tile free beside it.
`port-not-in-line port NAME` names a pair port (`a | b`) whose straight run inside the frame (the
stem the side-load needs, three tiles) something of the module stands in, with the tiles: put the
port in line with the column it feeds (blue6.fk below prints four).

**`flat`: the hierarchy measured.** `fk check` says `flat module NAME: N nets route at one level
(the limit is 60)` for a level that routes more than 60 nets at once, and the route step says the
same of a level that searched more than 60 nets or took more than 60 s (`level ...; flat: over 60
nets or 60 s`, and the check `flat` in the report, which `stop_on(d, "flat")` stops the build
on). The
megabelt's flower (11-09) had ten levels of 62 to 118 nets and took 35 minutes a build while
every report read "all connected"; this chapter's `RedMod` routes 35 nets of its own, 9 of them
searched, in under 3 s. `ports-touch port X: @(3, 9, s) (water) and Y @(4, 9, s) (petroleum-gas) stand on
adjacent tiles ...`: two fluid ports of different fluids side by side on one edge; their pipes
join, so leave a tile between them (two ports of one fluid may touch).

**Aside: blue6.fk.** `docs\examples\blue6.fk` (plot 60x40) is a sealed cell with no
parameters: `BlueCell6`, 18x6, two units of an engine assembler and an advanced circuit
assembler handing into a blue science assembler, with a pinned `Pole` where no other tile reaches
the inserters, and `Stack<cell=BlueCell6, n=2>`. It still builds (`blue6: 33 nets: 33 connected, 0 open, 0 unrouted; 0 SPILL; 228 entities, 226 edges, 3 underground pairs`; the route lays
`blue/1` as `blue/0` laid it), and its `fk check` prints 30 lines, which is why new cells are
written as the library's are: `port-not-in-line` on each cell's `t_in` and `t_out` (the pinned
pole at 11,2 stands in the line of the paired belt), `two-nets blue6 blue/0/t_in: sulfur (out) is on 2 nets: blue/0/ts,
blue/0/tp. Name each net's items (`net blue/0/ts items sulfur: ...`) so one carries it`,
`SUSHI_SINK net blue/0/ts: blue/0/blue0 does not take chemical-science-pack`, `CLOG` on each
paired port's nets, and `could-pair net blue/0/ad0 and blue/0/en0`. `set packs.in:
filter=chemical-science-pack` at the end filters the packs chest's hands, so the sulfur beside
them never fills it.

## 12. busbase.fk: a world of plots

`docs\examples\busbase.fk`, plot 172x82: five sealed modules (two smelters, circuits, a mall,
science) north of three buses that run east along the bottom, each spine perpendicular to the
bus. The world lines at its end:

```
fe   = IronSmelt   @(0, 0)
cu   = CopperSmelt @(36, 0)
circ = Circuits    @(74, 30)
mall = Mall<duty=0.1> @(104, 18)
sci  = Science     @(128, 12)

cbus  = Bus<belts=1, item=electronic-circuit>(cl: circ.circ, mc: mall.circ, sc: sci.circ) @(70, 66)
febus = Bus<belts=2, item=iron-plate>(fl: fe.plate, ci: circ.iron, mi: mall.iron, si: sci.iron) @(0, 72)
cubus = Bus<belts=1, item=copper-plate>(kl: cu.plate, cc: circ.copper, sc2: sci.copper) @(0, 79)
```

```
fk check busbase.fk
fk build
fk contract busbase.fk
```

```
check busbase: 116 machines, 38 nets, 0 check lines
```

`out\route.txt`:

```
busbase: compiled  stored circ, cu, fe, mall, sci (out/compiled): laid from there wherever each stands next
busbase: 34 routed, 0 kept (0 pinned from the committed .fkp), 0 failed, 1 pass
```

```
busbase: 38 nets: 38 connected, 0 open, 0 unrouted; 0 SPILL; 1676 entities, 1677 edges, 15 underground pairs
```

```
contract busbase: 5 sealed instances
  circ: out electronic-circuit 4.0/s via cbus load n11 (got 0.6) | in copper-plate 0.8/s via cubus tap n89 (got 0.8) | in iron-plate 0.6/s via febus tap n78 (got 0.6)
  cu: out copper-plate 3.8/s via cubus load n52 (got 1.3)
  fe: out iron-plate 7.5/s via febus load n16 (got 4.3)
  mall: in electronic-circuit 0.1/s via cbus tap n46 (got 0.1) | in iron-plate 0.5/s via febus tap n110 (got 0.5)
  sci: in electronic-circuit 0.5/s via cbus tap n74 (got 0.5) | in copper-plate 0.5/s via cubus tap n138 (got 0.5) | in iron-plate 3.3/s via febus tap n132 (got 3.3)
```

**The idea.** Composition. A base is sealed modules and the trunks between their ports, and the
world design (`game\nauvis.fk`) places them: every top-level sealed instance there is a **plot**,
`@(x, y)` its corner in map coordinates (its origin, which a turned instance turns about), `size
WxH` its ground. A plot owns every tile inside it and plots never overlap. Your run starts with
one plot, `world.fk`, 2000x2000, and this file is what goes inside it, or a plot of its own:
`import BusBase from "busbase.fk"` and `base = BusBase @(70, -40) box (0,0) (171,81)` in `nauvis.fk`. The
route step took 1.4 s for the 38 nets (`out\timings.txt`). In the lab it stood whole, and by game
minute 30 science ran at the model's rates.

**What goes wrong here.** `short-feed busbase net mall/gr: iron-gear-wheel: its drivers make
6.0/min at most, its consumers would take 49.5/min, so they run at about 12% for it`: the mall is
`duty=0.1`, a maker that runs a tenth of the time, so its one gear assembler is held with it.
`malformed`: a tile owned twice, or a plot outside its ground; it is the one check every build
stops on by itself. `does-not-fit`: a sized line runs into another frame, and the
build stops at `place` when their entities would overlap.

## 13. The lab surface

The lab is a game surface like any other, with a surface file that says `free` (things are free:
a paste is revived at once, nothing is built by robots) and `force lab`. None of the fair-play
rules apply there (`FAIR-PLAY.md`, "The lab"), and Rory watches it with `/lab`.

```
fk lab plastic-cell
fk lab plastic-cell --measure 60
fk capture slot plastic-cell
```

`fk lab NAME` is `fk alone NAME --surface lab` and then the two stand-ins. `fk alone` gives
`NAME.fk` (or a factory the world design places) a workspace `lab\NAME` in your run folder with a
surface file that places it on a slot of its own, runs the build script there, and the apply
pastes it and revives it. In the game the lines have this shape:

```
alone plastic-cell on lab (free): slot X,Y (WxH tiles for 19x27), workspace lab\plastic-cell (from game)
  emptied first: N entities; C chunks generated under the slot
  route ... 15 routed, 0 kept, 9 pass-through ...
  report_checks ... 24 nets: 24 connected, 0 open, 0 unrouted ...
  apply lab area X0,Y0,X1,Y1 (free, force lab): N entities designed, N ghosts placed, 0 where designed
  placement plastic-cell: recorded in out/placements/lab.json (fk look plastic-cell, fk diff plastic-cell)
  stand-in supply: power ...; requesters stocked: 1 coal; burners given a first load: 0
  stand-in feed: N open ports (...):
  next: let it run a minute or two, then `fk lab plastic-cell --measure 60`; in the game: /lab, at X,Y
```

- `fk standin NAME supply`: power (an energy interface), the requesters' items, burners' coal,
  module requests; run again, it tops them up. `fk standin NAME feed`: an infinity chest and
  loader outside each open belt port, an infinity pipe outside each fluid port; out ports empty
  into a sink. `fk standin NAME ore --copy-ore 272,-72,311,-41 --to 4,2` copies a real patch's
  shape under a drill row. Stand-ins work only where things are free.
- A sealed module needs no lab file of its own: when `NAME.fk` only defines it, it is built alone
  with 4 tiles round it, and `feed` gives every port a source or a sink. So `red-chain.fk`'s
  chain goes on the lab without its requesters: a file with the `RedMod` line alone.
- The lab has no edge. Each factory gets a slot sized to it in 200-tile cells and keeps it while
  it fits; building it again empties the slot first. `--keep` lays over what stands and routes
  only the stale nets; `--box (0,0) (59,39)` sets the plot when no world design places it.

`fk lab NAME --measure 60` (or `fk measure X0,Y0,X1,Y1 --seconds 60` on any area) reads what the
machines really make against the rate model. The shape:

```
measure area X0,Y0,X1,Y1: 3600 ticks (60.0 s), N machines matched to the design, K not
  instance                   item                          measured/min  model/min  ratio
  line/0/plant               plastic-bar                          M          120.00   R
```

Let it run a minute or two first: a backlog that piled up while it started reads as speed. A
module that builds clean alone goes into the world with only its trunks new there, and its stored
inside goes with it (chapter 11): `route(d, ..., reuse_lab=True)` in the build script reads the
lab builds' stores too.

**A blueprint on the lab.** A blueprint you hold (a capture, a blueprint string) goes on the lab
the same way, as a `Literal` in a file of its own:

```
# game\try.fk
x = Literal<file="captured/x.json"> @(0, 0)
```

Then `fk lab try`: the apply pastes it on the slot and revives it. `fk capture slot try` writes
what stands on the slot back as a Literal file (`captured/try.json` by default), inserters,
settings and wires included, and `fk capture world X0,Y0,X1,Y1` does the same for any area of the
base. Chapter 14 captures with an anchor.

**What goes wrong here.** `NAME: not built in the lab yet (fk lab NAME)` from `--measure`: build
it first. `--keep keeps a slot that stands; it has none yet on lab`. A stand-in on a surface that
is not free is refused: `... is not free; a stand-in is a god-mode convenience ...`. `fk lab
--list` shows the slots in use, `fk lab NAME --clear` empties and frees one. Two `fk lab` runs at
once share the link's paste buffer and both die at apply: queue them.

## 14. mate.fk: placements, and new source over what stands

`docs\examples\mate.fk`, plot 40x40, with `docs\examples\captured\mate-block.json`:

```
std = Literal<file="captured/mate-block.json"> @(10, 10)
fe  = Chest<requester, item=iron-plate, rate=1/s> @(10, 16)
box = Chest<provider, limit=4>                    @(22, 11)
net fe:  fe -> std.asm1
net out: std.asm1 -> box
```

The JSON is what `fk capture --from 10,10,15,13 --into captured/mate-block.json` writes for a
gear assembler and an iron chest standing in the world (the shape of its lines in the game):

```
capture: 2 entities into captured/mate-block.json, anchored at 10,10 on nauvis: 1 assembling-machine-1, 1 iron-chest
  in a module whose frame is the world's (the world design, or a plot at 0,0):
    mate_block = Literal<file="captured/mate-block.json"> @(10, 10)
    net out: mate_block.asm1 -> <your new instance>
  on a plot at X,Y: @(10 - X, 10 - Y). Placed there, its entities land on the standing ones (ok, mated) and your new ones are ghosts
```

The file holds the blueprint, each entity's position relative to the anchor (`wx`, `wy`) and
the machine names (`"names": {"asm1": 0}`): `std.asm1` is a net end like any machine's.

```
fk check mate.fk
fk build
```

```
check mate: 3 machines, 2 nets, 0 check lines
```

```
mate: 2 routed, 0 kept (0 pinned from the committed .fkp), 0 failed, 1 pass
  routed    fe: 1 -> 1, 1 inserter (direct insertion)
  routed    out: 1 -> 1, 3 belts, 0 underground ends, 0 splitters, 2 inserters, lane search (1 drivers on one tree)
```

```
mate: 2 nets: 2 connected, 0 open, 0 unrouted; 0 SPILL; 13 entities, 8 edges, 0 underground pairs
```

**The idea.** A **placement** is one paste: which module (or file) stands where. The registry is
`out\placements\<surface>.json`, one record per paste (id, module, artifact, origin, rotation,
area, tick, source), written by every `fk apply`, every build alone and every `fk paste`; a
rebuild of the same id replaces its record. `fk placements` lists it (`placement ID: MODULE at
X,Y, area X0,Y0,X1,Y1, N entities, store:KEY (build, tick T)`). A paste goes only onto tiles
it can explain. A world entity on a design entity's tiles that the toolkit did not paste there is
**foreign**: named with its owner, it holds that row, and the apply pastes the rest. Mating is not
foreign: an entity standing with the same name, position and direction as the design's is `ok`.
So new source over standing objects is this workflow:

1. Something stands in the world: a hand build, a `fk paste FILE --at X,Y`, a block registered
   with `fk register X0,Y0,X1,Y1 --as NAME`.
2. `fk capture --from NAME --into captured/std.json` (or `--from X0,Y0,X1,Y1`): the file anchored
   where it stands, and the two lines to paste.
3. Write the module: the Literal at its anchor, then what is new (`box`, `net out`), as `mate.fk`.
4. Place it where its frame is the world's: in the world design, or a plot at 0,0; on a plot at
   X,Y write `@(10 - X, 10 - Y)`.
5. `fk build`. In the game the diff says `ok` for every standing entity of the block and `ghost`
   for the new chest and its carriers, and no `foreign` line; the build's placement covers the
   block. `fk diff mate` afterwards is headed `placement mate: mate at 0,0, area ..., N entities
   (build, tick T)`.

**Foreign things: adopt or own.** Say the design has `gears = Assembler<recipe=iron-gear-wheel,
machine=assembling-machine-2> @(1, 1)` and an assembling-machine-1 stands there, built by hand.
The build holds that row and says, in its diff and its apply:

```
  paste: 39 same, 1 held (foreign)
  foreign: 1 design rows have something standing on them the toolkit did not paste; held (not pasted), the rest went. All at once: fk adopt 1,1,3,3 | fk own 1,1,3,3, or fk build --over-foreign
    foreign g/gears/m0 (assembling-machine-2 at 2.5,2.5): assembling-machine-1 stands there, hand edit by Rory_618; held, not pasted. fk adopt 1,1,3,3 --write writes it into the source as it stands; fk own 1,1,3,3 makes it the toolkit's, so the next build pastes over it (upgrade, replace or take up)
```

Two ways out, each for the whole area at once:

- `fk adopt 1,1,3,3 --write`: what stands becomes source. The instance's line gets the building
  that stands (`wrote g.fk: gears = Assembler<recipe=iron-gear-wheel, machine=assembling-machine-1>
  @(1, 1) (was: ...); the next build mates what stands`), the next build mates it (`paste: 40 same`) and lays nothing there. Without `--write`
  it prints the change as a diff. An instance with more than one machine is not rewritten (the
  change would reach copies that don't stand there): its line says to use `fk own`.
- `fk own 1,1,3,3`: what stands becomes the toolkit's (`own 1,1,3,3 on nauvis: 1 standing entities
  are the toolkit's now (1 assembling-machine-1)`), nothing is written into the source, and the
  next build decides it as it does its own: here an upgrade order (`paste: 39 same, 1 upgrade`),
  robots swap it with its contents and recipe kept. Something the design doesn't have at all is
  taken up.

`fk apply --over-foreign` does the `fk own` for that paste alone (`mismatch` is the same word
as `foreign`). The same holds for `fk paste FILE --at X,Y`: it runs on the build's engine, its
rows are the toolkit's under `paste/<id>`, and pasting again at the same origin places nothing
and writes nothing when nothing changed.

Three more reads: `fk adopt ID|AREA` proposes `set` lines for settings changed in the world (a
limit, a request, a filter, a circuit condition) as a diff of the module source, and `--write`
appends them; `fk robots [AREA]` reads the standing roboports against the design's logistic
chests (how many stand, how many have power, which chests are covered, which roboports are
redundant, how few would do); `fk read-terrain --surface nauvis --area X0,Y0,X1,Y1 --entities`
puts every built entity there that the design does not own into the terrain file as blocked
tiles, so the next build routes round them. A value that starts with a minus sign goes with `=`:
`--from=-300,-300,-101,-101`.

**What goes wrong here.** `foreign mate/box/c0 (logistic-chest-passive-provider at 22.5,11.5):
wooden-chest stands there, hand edit by rory_618; held, not pasted. fk adopt 22,11,22,11 --write
writes it into the source as it stands; fk own 22,11,22,11 makes it the toolkit's, so the next
build pastes over it (upgrade, replace or take up)` is the shape of a foreign line in
`out\diff.txt` and `fk diff`. The owner is `placement ID`, `hand edit by PLAYER` or `unknown`.
A wooden chest under a provider chest is another group, so `fk adopt` has no building to write:
`fk own` and the next build orders the wooden chest out under the new ghost. `short-feed mate net fe: iron-plate:
its drivers make 60.0/min at most, its consumers would take 120.0/min`: the requester brings half
of what the gear assembler eats. `no placement 'nope' (placements: std)`: the id is not in the
registry; `fk placements` lists them.

## 15. red.fk again: footprints, seen and kept to

`docs\examples\red.fk` (chapter 5), plot 30x30, after its first build. A **footprint** is a set
of map tiles (TOOLKIT.md, Footprints). `fk fp` names one with an expression and draws it:

```
fk fp net:gear
```

```
fp net:gear: 20 tiles, box 7,7,15,14 (9x8), 4 piece(s)
zoom 1: # full cell, + part, . none
   5         15
 7 ....#........
 8 ..####.......
 9 ..#..........
10 ..#..........
11 ..#..........
12 ..#########..
14 ....#..#..#..
```

The gear belt runs down x 7 from the gear row to the red row (the empty rows are left out
here). Say that strip is wanted for something else. One line at the top of
`red.fk` keeps the build off it:

```
keep-out "box:5,8,9,11"
```

```
fk build
```

```
red: keep-out box:5,8,9,11 (red.fk:20): 20 tiles, 20 in red's frame
red: keep-out: instances you placed stand on it (gears); they stay (fk layout --avoid moves them), the routes, poles and roboports keep off
red: 1 routed, 3 kept (3 pinned from the committed .fkp), 0 failed, 1 pass
  stale     gear: routed again: its route stands on 3 kept-out tiles (keep-out, claim)
  routed    gear: 1 -> 1, 7 belts, 4 underground ends, 0 splitters
```

```
red: 4 nets: 4 connected, 0 open, 0 unrouted; 0 SPILL; 88 entities, 84 edges, 0 underground pairs
```

`fk look --fp` shows it over the design (`~` the footprint on free ground, `@` over something):

```
fk look 0,0,18,16 --design --fp box:5,8,9,11
```

```
fp box:5,8,9,11: design, x 0..17, y 0..15
    7 RRRR.....i........
    8 v<U..~~@@@<.......
    9 v....~~~~~........
   10 v....~~~~~........
   11 v....~~~~~........
   12 >uCiv.U>>>>>>>>>..
```

The gear belt now leaves the row's end at 7,8 by an underground, goes round by x 0 and back in
at 6,12. The `@` tiles are the gear row's own output belt (the row is yours, so it stays) and
the net's first tile (a net's own ends are never kept off). The next build keeps the new route:
`0 routed, 4 kept`.

**The idea.** A footprint written in the source is part of the plan, so every build keeps to it.
A route already laid across one is routed again; it is never patched by hand on the map. The
same expression works everywhere a footprint is taken:

- `net gear: gears -> red within "lane"` (or `avoid "box:5,8,9,11"`): that net only;
- `keep-out "FP"` at a factory file's top: nothing the build lays stands there in that factory;
- `keep-out FP` in the surface file: every factory, and a surface `claim` box is kept clear too;
- `route(d, ..., avoid="FP")` / `within="FP"` in the build script's route call (with
  `for_nets=["gear"]` for one net): belts, pipes and the nets inside sealed modules;
- `fk layout red.fk --avoid FP` / `--within FP`: where instances and frames may go.

`fk fp box:5,8,9,11 --save lane` writes `footprints\lane.fp.json` (its `runs`, `art` and the
expression it was `made` from); from then on `lane` names it. `fk look AREA --layers terrain` and
`--layers frames` draw water, cliffs, ore and every module's frame and hull the same way.

**What goes wrong here.** `keep-out live: a keep-out reads no live atom (the build reads no
world); fk fp ... --save NAME, then keep-out NAME`: a design never reads the game; save what
stands as a file on the host first. `keep-out in module Cell: a footprint is in surface tiles`:
a module is placed in many places, so its inside keeps to its `shape` instead. `FAILED cable:
UNREACHED consumer0`: the footprint leaves the net no way round; its old route stands 
(`route(d, failed="keep")`) and the line names it until the footprint or the machines move. `--within at the
top level needs the plot`: `fk layout` without the surface file's plot line takes `--plot X0,Y0,X1,Y1`.

## 16. gleba-flux.fk and gleba-iron.fk: Gleba, sushi loops and spoilage

Two loops of biochambers, each built on a Space Age lab and run there for ten minutes and more.
Run `fk catalog learn biochamber heating-tower` in a Space Age game first: it gives the biochamber
its nutrients burner and its built-in +50%.

**gleba-flux.fk** (plot any) makes bioflux on one belt that goes round past every cell. Every cell
reads the whole loop on a wire of its own and acts on the count of one item:

```
module GateR<item, items, amount=auto> box (0,0) (8,2) {
  ...
  wire lw red: s
  set s: read=hold-all
  net s items $items limited "...": s_in, src -> s_out when lw.$item < $amount
  set src.out: filter=$item
  net sp items spoilage limited "...": sp_in -> sp_out
}
module BioLoop<recipe, items, out, amount> box (0,0) (6,2) {
  ...
  a = Machine<entity=biochamber, recipe=$recipe> @(3, 1) when lw.$out < $amount
  net s items $items limited "...": s_in, a -> a, s_out
  net sp items spoilage limited "...": sp_in, a -> sp_out
}
```

```
fk check gleba-flux.fk
fk build
```

```
check gleba-flux: 55 machines, 43 nets, 50 check lines
```

`out\floorplan.txt`:

```
circuits gleba-flux: gated net gy/s: 1 carrier if=yumako<80 on gy/lw
circuits gleba-flux: py/a: if=yumako-mash<80 on py/lw
circuits gleba-flux: set src.out: filter=yumako on 1 hand (~gy/s/li0)
circuits gleba-flux: wire gy/lw: net gy/s's belt ~gy/s/b1 reads hold-all
circuits gleba-flux: wire py/lw: net py/s's belt ~py/s/b1 reads hold-all
```

```
gleba-flux: 43 nets: 43 connected, 0 open, 0 unrouted; 0 SPILL; 227 entities, 240 edges, 0 underground pairs
```

A second belt, the spoilage belt, runs up beside the loop. It starts at the sink at the loop's
head, which pulls spoilage off the loop into a chest that feeds it. Every chamber drives it
(`net sp: sp_in, a -> sp_out`), so each chamber gets a hand of its own onto it filtered to
spoilage, and its hand back onto the loop is filtered to its products. The belt ends in a
nutrients-from-spoilage chamber that feeds the loop, then a chest and a heating tower
(`Reactor<machine=heating-tower, fuel=spoilage>`), so it never backs up. Each gate's hand is
filtered to its own item: a chest of nutrients becomes a chest of spoilage in five minutes.

On the lab, with express belts and bulk hands, it made 93 bioflux a minute (560 in six minutes),
made its own nutrients once the starter chest had spoiled, and carried no spoilage on the loop.
What set the rate:

- An item passes a hand on the loop at (its count on the loop / the loop's length) x belt speed.
  25 mash on a 62-tile yellow loop passed the bioflux chamber at 0.75 a second, and it needs 5:
  the amounts are sized for that, and a faster belt carries three times as much for the same stock.
- One maker filling a lane at 6 a second on yellow (7.5 a lane) leaves the hands after it no gap.
- A nutrient maker that stands idle for minutes loses its own fuel to spoilage and cannot start
  again. Its amount is set so that it crafts every few minutes.

**gleba-iron.fk** (plot any) makes iron plates from iron bacteria, which spoil into iron ore in a
minute. Cultivators, a jelly starter, nutrients from bioflux and six furnaces share one loop, and
each furnace takes the ore as the bacteria on the belt turn into it:

```
check gleba-iron: 52 machines, 39 nets, 33 check lines
```

```
circuits gleba-iron: c1/a: if=iron-bacteria<150 on c1/lw
circuits gleba-iron: nb/a: if=nutrients<50 on nb/lw
circuits gleba-iron: st/a: if=iron-bacteria<5 on st/lw
```

```
gleba-iron: 39 nets: 39 connected, 0 open, 0 unrouted; 0 SPILL; 183 entities, 172 edges, 1 underground pairs
```

On the lab (at Gleba's pressure: bacteria cultivation needs it, and elsewhere the game sets no
recipe) it made 147 plates a minute for ten minutes from two cultivators, 2.45 ore a second from
150 bacteria on the loop: ore comes at about bacteria in flight / 60 s. The loop is what keeps the
seed. On a one-way line ending at furnaces, each cultivator's hand in stood before its hand out,
so no cultivator saw the bacteria it made, and the line ran down in two minutes.

**The idea.** A Gleba loop is held by its counts, not its belts: every maker and gate reads the
whole loop and runs only while the loop is short of its item, so nothing waits long enough to
spoil. What does spoil goes out by a hand of its own onto a belt that ends where it is burnt.
`duty=` on the makers tells the router what share of the time each runs, so their hands fit. The
rate model has no spoil times: it treats every buffer and loop as holding enough.
