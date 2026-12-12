# Start here: the first hour

One file, from a copy to a look at it in the game. Every line the toolkit prints is explained once
here; after that, `EXAMPLES.md` adds one idea per chapter, each with a file that builds, the
command, and the lines it prints. The reference (`LANGUAGE.md`, `TOOLKIT.md`) hangs off those
chapters: read it when a chapter points at it, not before.

Your folder: `bin\` is on your PATH, so `fk` is the one command. `game\` holds your factories
(`.fk`), your base's plot (`world.fk`), the world design (`nauvis.fk`), the surface file and the
build script (`nauvis.build.py`, Python). `docs\examples\` holds the files this guide quotes.

> **WARNING: every router issue is a hierarchy issue, and the hierarchy is yours.** The router is
> handed one sealed module at a time, and then the trunks between modules. It is never handed a
> base. So a net that fails, a route step that runs for minutes, or a module that reroutes when you
> changed something else is a design fault, not a router fault: the hierarchy is missing or wrong
> where it happened. The fix is always the same and always the designer's: seal the sub-unit
> (`module NAME box (x0,y0) (x1,y1) { port ... }`), build it alone on the lab, then compose, so that a change
> inside one module can never touch another. Router options and effort levels do not fix a design.
> Each level routes a handful of nets: `fk check` says `flat` for a level past 60, and the build's
> `level` lines give every level's nets, seconds and frame (a minute at one level is too long).
> The checks name the module and the cause; `BUILDING.md` "Hierarchy" says how to build it right.

## 1. Copy the file

```
copy docs\examples\gears.fk game\gears.fk
```

`game\gears.fk` (the header comment left out):

```
inbox = Chest<requester, item=iron-plate, rate=1.25/s> @(2, 2)
gears = AsmRow<n=2, recipe=iron-gear-wheel>           @(6, 2)
box   = Chest<provider, limit=4>                      @(2, 12)

net plates_in: inbox -> gears
net gear:      gears -> box
```

Three instances and two nets. An instance is `name = Kind<parameters> @(x, y)`: a requester chest
the robots fill with plates, a row of two gear assemblers, a provider chest the robots empty. A net
is `net NAME: drivers -> consumers`: what puts items on a belt, and what takes them off. Where the
belts, inserters and poles go is the toolkit's job.

## 2. Check it on paper

```
fk check gears.fk
```

```
check gears: 4 machines, 2 nets, 0 check lines
  advice row-cell gears: a new AsmRow could be Stack<cell=AsmCell1, n=2, recipe=iron-gear-wheel, ins=iron-plate, out=iron-gear-wheel>, a Stack of the library's AsmCell1 (import it from the kickoff template's game\cells.fk). Rows still build, and new lines are Stacks of cells
```

- `4 machines`: the two chests and the two assemblers. `2 nets`. `0 check lines`: nothing is
  unfed, nothing goes nowhere.
- `advice row-cell`: advice, not a fault. `AsmRow` is a row the toolkit lays for you; the
  current way to write a line is a Stack of cells from your `game\cells.fk` (EXAMPLES.md, chapter
  3). The row still builds.

## 3. The rates

```
fk rates gears.fk
```

```
rates gears (nominal: recipes and rate= only; belt and inserter limits are in the routed section)
  solved in 40 passes, last change 6.3e-13

  instance           kind           n   util  makes /min                             binding
  inbox              Chest          1  1.000  iron-plate 75.00                       full speed
  gears              AsmRow         2  0.313  iron-gear-wheel 37.50                  iron-plate short on plates_in
  box                Chest          1  1.000                                         sink

  net              item                        supply/s would take  taken/s  sinks/s surplus/s
  plates_in        iron-plate                     1.250      4.000    4.000    0.000     0.000
  gear             iron-gear-wheel                0.625      0.000    0.000    0.625     0.000

  no routed rates: gears.fkp has no routes yet (fk build lays them; then this shows the lanes and inserters as laid)
```

- The first table is one line per instance: `util` is how much of full speed it runs at, `makes`
  what it makes, `binding` what holds it there. The two assemblers run at 31%: the chest brings
  1.25 plates/s (`rate=`), and two assemblers could eat 4/s.
- The second table is one line per net: what its drivers supply, what its consumers would take at
  full speed, what they get. `sinks/s` is what ends in a chest.
- `no routed rates`: nothing is laid out yet. After a build the same command adds a second
  section, the rates as the belts and inserters as laid let through.

Want more gears? Raise `rate=` on the chest (the robots bring what you ask), or `fk plan
iron-gear-wheel 1/s` says what a rate takes down to the ore (EXAMPLES.md, chapter 5).

## 4. Give it ground

A factory is placed by the world design. Your base is one plot, `world.fk`, and the simplest way
to add a factory is to import it there:

```
# in game\world.fk
import Gears from "gears.fk"
gears = Gears @(6, 6) box (0,0) (15,15)
```

`@(6, 6)` is where its (0, 0) goes inside your plot, `box (0,0) (15,15)` the ground it may use. Every
`@(x, y)` in `gears.fk` is inside that frame.

## 5. Build it on paper

```
fk build
```

The build runs the build script, `game\nauvis.build.py`, in the background and writes one line
per step to `game\out\build.log`; it reads no game and pastes nothing (`fk apply` pastes). The
script is plain Python: each line calls a step on what the step before returned (`d =
place(d)`), with its options as keywords (`hands(d, "minimize", allow=["inserter", ...])`).
The log, as the steps land (each line is the call, then the head of its report, cut to the
width here):

```
[ 1] read_surface('nauvis', fresh=False, unread={'hand': 'fast-inserter', 'pole': 'medium-electric-pol... surface nauvis: force player, terrain none, catalog base, notify nearb
[ 4] elaborate()                                  gears: 3 instances, 4 machines, 2 nets (0 sushi), 0 check lines
[ 5] size()                                       no n=auto rows: every count is as written
[ 6] report_rates()                               rates gears (nominal: recipes and rate= only; belt and inserter limits  (1 check lines)
[ 7] asks()                                       gears: 6 connections on 2 nets; 0 owed connection only
[ 8] place()                                      gears: 3 instances placed by their hints, 20 entities, 12x13; 3 new
[10] route(only='stale', retry_failed='changed', failed='keep', effort='normal', hand='any', ug='yellow') gears: 2 routed, 0 kept (0 pinned from the committed .fkp), 0 failed,
[11] hands('minimize', allow=['inserter', 'fast-inserter', 'bulk-inserter']) gears: hand minimize (allowed: inserter, fast-inserter, bulk-inserter)
[12] tier('minimize', allow=['yellow'])           gears: tier minimize (allowed: yellow): 20 belts, undergrounds and spl
[13] judge()                                      gears: verdict: complete (2 nets: every net connected, nothing leaking
[14] cover_robots('logistic')                     gears: cover robots logistic: 1 roboports laid, 0 of the design's stan
[15] cover_power(pole='any')                      gears: cover power power pole=medium-electric-pole: 3 poles (0 bridgin
[17] floorplan()                                  surface nauvis: 1 plots, 0 claims, 0 marks, 34 entities composed, 65 t  (1 check lines)
[18] report_checks()                              gears: 2 nets: 2 connected, 0 open, 0 unrouted; 0 SPILL; 34 entities,
[19] write_layout()                               own: 0 entities of the last written .fkp files are the toolkit's own (
verdict: complete (2 nets: every net connected, nothing leaking, every ask met)
```

The last line is the build's verdict (the judge's, below).

Each step writes `game\out\<step>.txt` with its whole report. The ones to read:

`out\route.txt`, how each net was laid:

```
gears: 2 routed, 0 kept (0 pinned from the committed .fkp), 0 failed, 1 pass
  level     the top level: 2 nets searched, 0 failed, 0.0 s, frame 12x13
  routed    gear: 1 -> 1, 6 belts, 0 underground ends, 0 splitters, 1 inserters
  routed    plates_in: 1 -> 1, 2 belts, 0 underground ends, 0 merges, 1 inserters
```

`1 -> 1` is one driver to one consumer. A net that found no way says `not routed` with the
reason, and the summary counts it under `failed`. `level` is one line per level that searched this
build (the top of the file, or one sealed module, chapter 11): its nets, how many failed, the
seconds and the frame. A level past 60 nets or 60 s is the check `flat`: the hierarchy is missing
there.

`out\judge.txt`, every route graded against the ask table (`out\asks.txt`: what each end is owed,
here 1.25 iron plates a second into the row and 2 gears a second out of it):

```
gears: verdict: complete (2 nets: every net connected, nothing leaking, every ask met)
verdict: complete (2 nets: every net connected, nothing leaking, every ask met)
```

A short net gets a line with its reason, and the verdict counts it as `design-bound` (the design
itself caps it: a supply too small for what is asked), `limited by setting` (a setting of the
build script capped it) or `unresolved` (anything else: a hand, a belt or a route to raise).
The belts are the build script's `tier` call: `tier(d, "minimize", allow=["yellow"])` in the
template, `allow=["yellow", "red"]` once you make red belts. The hands are its `hands` call:
`hands(d, "minimize", allow=["inserter", "fast-inserter", "bulk-inserter"])` in the template.
Neither list has a default; a call without one stops the build and names the options. So does
`route(d, ug="any")` with no `tier` step before it to follow (the template says
`ug="yellow"`), a burner with no `fuel=` where several fuels fit (`SmelterRow<n=8,
recipe=iron-plate, fuel=coal>`), and `any` (a hand, a pole) with no stock read: the run reads it
before its first build, and the template's first call, `read_surface(game, "nauvis", ...,
unread={"hand": "fast-inserter", "pole": "medium-electric-pole"})`, says what `any` takes
without one.

`out\report_checks.txt`, the connections and the checks:

```
gears: 2 nets: 2 connected, 0 open, 0 unrouted; 0 SPILL; 34 entities, 30 edges, 0 underground pairs
  sinks     2 of 2 makers on a net reach a sink with what they make
check lines this run: NO_POWER 1, short-feed 1
  report_rates  short-feed gears net plates_in: iron-plate: its drivers make 75.0/min at most, its consumers would take 240.0/min, so they run at about 31% for it; `fk plan iron-plate 240/min` sizes the drivers
  floorplan     NO_POWER nauvis gears: its grid reaches no generator (bridge it: floorplan(d, bridge_power=True))
```

- `2 connected, 0 open, 0 unrouted`: every net reaches every machine it names. `0 SPILL`: no
  net's items can end on another net's belt. `34 entities`: the four machines, the row's own 16
  inserters and belts, the two routes' 8 belts and 2 inserters, 3 poles and a roboport.
- `short-feed` is the rates table again as a check: the row is plate-short, and the line names
  the `fk plan` call that sizes a supply for it.
- `NO_POWER` is loud because nothing in the factory runs without it. On paper the file has no
  generator; in your base the build script's `floorplan(d, bridge_power=True)` joins the
  factory's poles to the plant's grid, and the line goes away. A check line never stops the build
  unless the build script names its code in a `stop_on(d, ...)` call.

## 6. Build it in the game

```
fk apply
```

The paste of the layout the last build wrote, in three parts on one read of the game: the diff
(what stands against the design), the live stock (what the network has in stock for it) and the
paste of what is stale. A hand edit the diff lists holds the paste (`by-hand`); `fk apply --yes`
pastes over it. It waits for a running build, so it never pastes a layout half written (`fk
wait build` waits for the build alone). In the game the apply line has this shape:

```
apply nauvis area X0,Y0,X1,Y1 (robots, force player): 34 entities designed, N ghosts placed, K where designed
  bill[transport-belt=NEED/HAVE inserter=NEED/HAVE(-S) ...] G ghosts in K kinds against the network now (tick T); short[inserter=S] S stay ghosts until made or brought
  material: what robots build here is P iron plates: X% in belts, Y% in inserters, ...
  robots: 0 unowned entities ordered for deconstruction; robots build the ghosts
```

Ghosts are what the robots build from the network's stock: the `bill` line says, item by item,
what the paste needs and what the network holds, and `short` what stays a ghost until it is
made. The build said the same before it routed, from the last stock read (TOOLKIT.md, "Stock
and material"). `out\report_bom.txt` says what the network lacks for it (`short-stock` per
item): a ghost that stays is a blocked build, not a slow one.

## 7. Look at it

```
fk look 6,6,21,21
```

The area in map coordinates (your plot's corner plus the factory's `@(6, 6)` and its `size`).
In the game the head line has this shape, then one verdict per designed entity:

```
look nauvis --source world, area 6,6,21,21, tick T: ok N/34 designed entities (notify nearby; watch plots keep, sanctioned mark 2h)
  ok       assembling-machine-1 8.5,3.5 nauvis:gears/gears/m0
  ghost    transport-belt 10.5,2.5 nauvis:gears/~plates_in/b0
```

`ok` is there as designed; `ghost` is on its way; `ghost SHORT` means the network holds none of
the item; `not-placed` means nothing is there yet. `fk look --design 0,0,15,15` draws the design
alone, no game needed:

```
look nauvis --source design: 1 plots, 34 entities, 0 invariant problems (. plot, : claim, ! mark, blank sanctioned)
................
......+.........
..Ci>>>>>>>v....
......i..i......
RRRR..AAAAAA....
RRRR..AAAAAA....
RRRR..AAAAAA....
RRRR...i+.i.....
+.v<<<<<<<<<....
..v.............
..v.............
..i.............
..C.............
```

`C` a chest, `i` an inserter, `A` the assemblers, `R` the roboport, `+` a pole, `>` `v` `<` belts
by direction. The plates run east along the top into the row's head, the gears come back west
along its foot and down to the chest.

## 8. Change it

Edit `game\gears.fk` (raise `rate=`, add an assembler, move the chest) and `fk build` again. A
build changes only what changed: unchanged rows and routes stay, and the diff names anything a
rebuild would take up.

## The path from here

`EXAMPLES.md`, in order, one idea each. Each chapter is a file in `docs\examples\`, the command,
the lines it prints, and the check lines you meet at that stage:

1. `gears.fk`: this file, the short form.
2. `beltless.fk`: robots and inserters, no belts at all.
3. `smelting.fk`: a row becomes a Stack of library cells.
4. `shared-belt.fk`: two items on one belt, `lanes A | B`.
5. `red.fk`, `sized.fk`: science into labs; `n=auto`; `fk plan`.
6. `plastic-cell.fk`: a cell of your own; a fluid port; `fk lab` to try it alone.
7. `library-lines.fk`: the library's cells, every one with its ports.
8. `ribbon-bus.fk`, `bus4.fk`: belts side by side, a bus, taps.
9. `mall-loop.fk`, `mall.fk`, `belt-switch.fk`: malls; circuits; a switch on a belt.
10. `power-shed.fk`, `steam.fk`: power, a switch, `cover_power`.
11. `red-chain.fk`: a sealed module with ports; compiled once; `fk status`, `fk route NET`.
12. `busbase.fk`: a world design of plots.
13. The lab surface: `fk lab`, `fk standin`, `fk measure`, `fk capture slot`.
14. `mate.fk`: placements, `fk paste`, `fk capture --from`, foreign things and the two ways out (`fk adopt`, `fk own`).

`FAIR-PLAY.md` is the game's rules, one page. `BUILDING.md` is how a base here is laid out, and
`STRATEGY.md` how fast to grow and why.
