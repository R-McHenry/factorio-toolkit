# The toolkit (5.0): reference

`bin\` is on your PATH: `fk` is the one command, and it reaches the game for you. Your world is
`game\`: the factories (`.fk`, your base's plot `world.fk` among them), the world design
`nauvis.fk` that places the plots, the surface file `nauvis.surface`, the build script
`nauvis.build.py` (Python). Edit those with normal file tools. The `.fkp` files beside them are the layouts
the toolkit writes: read them, never edit them. Every command takes `--help`. `START.md` walks the
first hour; each command below names the chapter of `EXAMPLES.md` that shows it.

## The commands

Positions are cells: whole numbers, x east and y south, cell (x, y) the game's tile (x, y). An
area is `X0,Y0,X1,Y1`, its first and last cells, both in it: `0,0,9,9` is ten cells each way and
`5,5,5,5` is one cell.

Design, on paper (no game):

| command | example | chapter |
|---|---|---|
| `fk check FILE.fk [--module NAME]` | `fk check gears.fk`: the netlist checks (`no-feed`, `no-taker`, `cannot-carry`, ...) and the advice lines (`row-cell`, `gate-auto`, `limited-why`); a file that only defines a sealed module is checked as that module alone | 1 |
| `fk rates FILE.fk [--hand N] [--module NAME]` | `fk rates gears.fk`: every machine's utilization, every net's supply and demand, `BUFFER` lines; after a build the routed rates as laid. A file that places nothing and defines a sealed module (`mall.fk`: `module Mall1 box (0,0) (45,29) { port fe : in iron-plate ... }`) is modelled as that module alone, the one `fk alone` builds from it: each open in-port an unlimited supply, each open out-port a sink, and the first line says so and names the ports. Of several sealed modules it takes the one named like the file, else `--module NAME` says which. `fk lab NAME --measure S` shows the same model beside the measured numbers | 1, 4 |
| `fk plan ITEM RATE \| --machines N` | `fk plan automation-science-pack 1/s`: the machines, furnaces and drills a rate takes, down to the ore; `--asm`, `--furnace`, `--mining-productivity N`, `--recipe ITEM=RECIPE`, `--raw ITEM,...`, `--modules productivity-module-3` (every crafter with slots, as the game takes them: no productivity on a recipe that refuses it), `--beacons 8 --beacon speed-module-3` | 5 |
| `fk quality ITEM RATE` | `fk quality electronic-circuit 1/min --to legendary`: crafters with quality modules, recyclers on what comes out below `--to`, per quality, and the normal input the rate takes. `--machine electromagnetic-plant@rare`, `--modules quality-module-3@legendary`, `--final-modules` (at the target: productivity by default), `--recycler-modules`, `--from rare`, `--top epic` (the highest quality researched), `--once` (one pass, no recycling) | 5 |
| `fk explain FILE.fk INST \| NET` | `fk explain gears.fk gears`: one instance as its entities and where its belts attach; one net: its items, its ends, its buffers and the `limited "..."` reason its line gives (it does not grade the route: `out\judge.txt` does) | 7 |
| `fk contract FILE.fk` | `fk contract busbase.fk`: every sealed module's ports with the rates they need and get | 8, 12 |
| `fk unfold FILE.fk INST` | `fk unfold mall.fk pipe`: an instance as a Literal, its entities pinned as they are | 13 |
| `fk layout FILE.fk [MODULE] [--all] [--write] [--sweeps N] [--plot X0,Y0,X1,Y1] [--avoid FP] [--within FP]` | `fk layout layout.fk --plot 0,0,33,43`: the instances without an `@(x, y)` placed by routability (short, uncrowded belts), printed as source lines with the estimated belts before and after and the hot tiles; `--write` puts the hints into the file; `MODULE` lays out a sealed module inside its frame, its ports fixed; in a design on a surface with a terrain it keeps off the ground under the module's placed instances (cliffs, water: the union over every instance), a child whose hint stands on it is placed afresh with `--all`, and a port or a fixed child on it is a line (`port-on-ground`, `on-ground`); a module whose children are sealed modules is tessellated, and those children's frames keep off that ground, cliffs included (a Stack's cells can't go round a cliff). A scope whose sealed modules have no `@` is tessellated instead: each module gets a territory (its cell in a weighted Voronoi diagram, sized to its need: its declared frame with 50 % room round it, so neighbouring cells meet and the ports between two modules stand on a shared boundary), the nets weigh what the modules declare behind their ports (a furnace column's ore appetite pulls harder than a circuit trickle), the sweep refines its step when the estimate stops falling, and `out/territories.json` holds the cells. On the top level of a surface's design (`fk layout nauvis.fk`) the surface file's plot is the box and its terrain the ground: water is an obstacle, a cliff is not (a frame may stand over a cliff line, and the module's line says how many cliff tiles its frame took), ore is ground no module takes but one pinned on it (`mine = Mine @patch(iron-ore)`, or `@patch("iron-ore#2")`: its seed the patch's centroid, its cell the patch grown to its need), and `--write` puts `@(x, y)` beside the `@patch` | 9 |
| `fk compact FILE.fk [MODULE ...] [--pull N] [--gap G] [--margin M] [--write] [--world] [--build SCRIPT.py --loop N]` | `fk compact compact.fk Spread`: a sealed module squeezed round what it holds: what touches is one rigid body (a column with its beacons), the layout Lagrangian runs with a pull toward the frame's centre and a gap between bodies, the box round the bodies plus the margin becomes the frame, the ports slide along their sides to their partners, again while the frame shrinks; `--write` writes the size, the ports and the hints; `--world` re-places the squeezed modules round what is pinned (the territory placer); `--build SCRIPT.py --loop N` builds on paper after every round, loose to tight, and keeps the best round that routes every net in `compact\best` | 9 |
| `fk dnp FILE.fk NAME[,NAME] [--off]` | `fk dnp world.fk sci3`: do not populate, laid out and routed, not built | 12 |
| `fk cut LAYOUT KEY[,KEY] --to FILE` | `fk cut world.fkp bootB --to plan/st/lab.fkp`: the rows under those instances (and the wires between them) at their places and keys, as a settings-only paste's switch file | |
| `fk migrate-surface [--mode-only]` | a surface file written before 3.1 as properties | |

The build and its steps:

| command | example | chapter |
|---|---|---|
| `fk build [--fresh] [--wait] [--stop]` | `fk build`: the build script `game\nauvis.build.py` in the background (`game\out\build.log`); it writes the layout and pastes nothing; `fk build --stop` asks the running build to stop | 1 |
| `fk apply [--area X0,Y0,X1,Y1] [--plot NAME] [--yes] [--hold] [--over-foreign]` | `fk build`, look at the layout, then `fk apply`: the paste of the layout the last build wrote: the diff, the live stock, then the paste of what is stale. A hand edit the diff lists holds the paste (`by-hand`, each one in `out\diff.txt`); `--yes` pastes over them. It waits for a running build | 1 |
| `fk status [NET]` | `fk status`: the nets as the router left them, the unrouted with reasons, the compiled store, the log's last lines | 11 |
| `fk route NET[,NET]` | `fk route coal`: each net's route dropped (`fk unroute`), then a build: those nets laid again, every other route kept. How a belt would go from tile A to B is a call in the build script, `route_try(d, (x, y), (x, y))` | 11 |
| `fk hold NET`, `fk unhold NET`, `fk unroute NET` | `fk hold fe3p`: keep a net's route as it stands in every build; let it go; drop it | 11 |
| `fk seed NET ['splitter X,Y S' ...]` | `fk seed iron1 'splitter 8,30 S'`: pin a piece of a net; the router lays the rest through it | 11 |
| `route_compile(d, "MODULE")` (a call in the build script) | `d = route_compile(d, "RedMod")` after `place`: route a sealed module's inside once and store it | 11 |
| `fk wait 90s \| built AREA \| build \| 2m -- CMD` | `fk wait build`: the one way to wait, from a fixed budget (below) | 1 |

Looking at the world:

| command | example | chapter |
|---|---|---|
| `fk look X0,Y0,X1,Y1 [--design] [--zoom N] [--layers all] [--fp FP] [--image]`, `fk look ID` | `fk look 6,6,21,21`: that area against the design, one verdict per designed entity; `--design` the design alone, no game; `--fp FP` a footprint over it (Footprints) | 1, 8 |
| `fk fp EXPR [--and EXPR] [--area A] [--zoom N] [--image] [--save NAME]` | `fk fp "net:coal + entity:beacon" --image`: a footprint (the tiles something stands on, or may stand on) drawn, and saved for the route call's `avoid=` / `within=` ("Footprints", below) | |
| `fk inspect [AREA \| X,Y] [--name A,B] [--type T] [--count] [--ghosts]` | `fk inspect 120,145,139,159`: every entity there with its recipe, state, contents, fuel, lanes, hands, requests; a ghost with what it asks for ("Reading the base") | |
| `fk walk X,Y [--up 3] [--down 2]`, `fk walk X,Y --frame AREA` | `fk walk 112,40`: what the machine there waits on, up and down its belts; `--frame` a module frame drawn on the base, ready `port` lines | |
| `fk measure X0,Y0,X1,Y1 [--seconds 30]` | what the machines there really make, against the model | 13 |
| `fk robots [X0,Y0,X1,Y1] [--surface S]` | the roboports that stand against the design's chests: covered, redundant, how few would do | 14 |
| `fk placements` | the registry of what was pasted where | 14 |
| `fk paste FILE --at X,Y [--rot R] [--as NAME] [--surface S] [--over-foreign]` | `fk paste captured/std.json --at 2500,-300 --surface lab`: a captured file or blueprint string pasted as a build pastes, recorded; twice at one origin places nothing | 14 |
| `fk own X0,Y0,X1,Y1 [--surface S]` | what stands there becomes the toolkit's: the next build mates, upgrades, replaces or takes it up | 14 |
| `fk register X0,Y0,X1,Y1 MODULE[/INSTANCE] \| --as NAME` | what stands there is that artifact | 14 |
| `fk hand check FILE.txt [--at X,Y] [--all]`, `fk hand dump --area X0,Y0,X1,Y1 [--to FILE.txt]`, `fk hand dump --design INST --to FILE.txt`, `fk look --area A --hand` | entity lines, one a line: `NAME X Y [DIR] [key=value]` (`positions centre`: centres and facings, the `.fkp`'s words `recipe= filter=a|b logistic=item<40 if= ug= net=`, `as=NAME`, `port=NAME:SIDE`, `w red A B`; `at X,Y` says where the file stands). `fk hand check hand/yard1.txt` checks a file against what stands around it: unknown names, overlapping footprints, what already stands on its tiles, electric entities in no pole's reach, inserters picking from or dropping onto nothing, inserters dropping onto lava or off a platform's edge (`VOID`: every item they drop is destroyed, 2.4/s for a burner inserter up to 40/s for a stack inserter; a `void X Y` line says the drop is meant, the language's `Void`, and `VOID-GROUND` says when that tile keeps items), a named net in pieces, two undergrounds of one tier whose tunnels face each other within reach (`UG-FACING`, `UG-ORDER`: the game links them and turns one round). `fk hand dump --area 430,95,454,109 --to yard.txt` writes what stands as such a file, `--design INST` a built instance (to own it by hand). `fk paste yard.txt` pastes it, and `Literal<file="yard.txt">` puts it in a design | 14 |
| `fk capture --from ID\|AREA --into FILE [--names]` | `fk capture --from 10,10,15,13 --into captured/std.json`: what stands, as a Literal file anchored where it stands | 14 |
| `fk diff ID\|X0,Y0,X1,Y1` | the diff of a placement or an area | 14 |
| `fk adopt ID\|AREA [--write]`, `fk adopt X,Y --into FACTORY/NET` | `set` lines proposed for settings changed in the world, and a foreign machine under a design row written in as the instance's building; a belt placed by hand into a net's route | 14 |
| `fk read-terrain --surface S --area A [--entities] [--replace]` | `fk read-terrain --surface nauvis --area 0,0,199,199 --entities`: bare ground, and what stands, as constraints | 14 |
| `fk stats [--items A,B] [--pollution\|--kills\|--built\|--power] [--surface S] [--history] [--page]`, `fk stock`, `fk capital`, `fk chart`, `fk alerts` | production, the game's other graphs and the run's history (free reads); what the base holds; working capital; the map explored; the alert panel | |
| `fk material [FILE.fkp ...] [--against OLD.fkp] [--bill ITEM=N,...] [--stock [--live]] [--made]` | `fk material s2.fkp --against s1.fkp`: a layout, a stage's difference, a bill or the network's stock in plates and where they go, beside the stock; `--made`: where the plates made went ("Stock and material") | |
| `fk research [TECH...] [--first]`, `fk tech NAME`, `fk recipes [--enabled]` | what can be researched and what runs; a technology, or what opens an item | |
| `fk chat`, `fk say "text"`, `fk ack` | the game chat; ack dismisses what you have read | |
| `fk lua "CODE" \| --file F` | a Lua chunk in the game; its `rcon.print` comes back | |

Changing the world besides the build:

| command | example | chapter |
|---|---|---|
| `fk alone NAME [--surface S] [--size WxH] [--keep] \| --measure S \| --clear \| --list` | `fk alone plastic-cell --surface lab`: a module built alone on a slot of a surface (default lab) | 13 |
| `fk standin NAME supply \| feed \| ore` | `fk standin plastic-cell feed`: god-mode stand-ins on it, where things are free | 13 |
| `fk lab NAME [--from DIR] [--size WxH] [--keep] [--measure S] [--clear] [--list]` | `fk lab plastic-cell`: alone on the lab, then supply and feed | 6, 13 |
| `fk capture slot\|lab NAME \| world AREA \| design [FACTORY/]INST [--to FILE]` | `fk capture slot try`: something built, as a file a Literal reads | 13 |
| `fk fresh X0,Y0,X1,Y1` | belts, inserters and crafters holding stale items taken up | |
| `fk decon X0,Y0,X1,Y1 [--name E] [--cancel]` | the deconstruction planner, as you'd drag it | 14 |
| `fk request X,Y\|KEY ITEM N` | an item request on a standing entity: robots bring N | |
| `fk spider list\|state\|go\|stop\|request\|trash\|clear\|empty\|equip\|board\|launch\|drop\|deploy\|pods\|grant\|research ...` | `fk spider game request kit-spider roboport=1`: the robots' body, a vanilla spidertron with personal roboports and no hands; its robots move everything (no mod; `SPIDER.md`). `research` keeps the research queue topped up each game minute of a play | |
| `fk merge . A,B --into C`, `fk chests-to-net . C PROV REQ`, `fk net-to-chests . C NET --provider P --requester R`, `fk split-to-chest . FACTORY NET NAME --at X,Y` | two factories become one where they stand; chests and nets swapped | |
| `fk catalog learn NAME... \| --mod M \| --all-mods \| show [NAME] \| forget NAME` | a building the catalog lacks, read from the game (BUILDING.md, "Adding a machine") | |
| `fk stage list\|insert\|edit\|check\|next\|done\|rebase\|drop\|reorder` | the staged plan (below) | |
| `fk map save\|saves\|load\|restart\|pause\|resume` | the live map (below) | |
| `fk sim ...` | the speedrun planner, your own copy of the map (below) | |

Every command ends with the game's new alerts (grouped per kind), Rory's new chat lines and the
research line (`research military-3 34%, 41 packs/min, ~22 min left`; loud when nothing researches,
`RESEARCH: NONE`, or the labs stall, `RESEARCH STALLED`). A chat message comes back at the end of
every command until you `fk ack`: answer first (`fk say`), do the work, then ack.

### Packs

The game's pack is a run-level setting: `FK_PACK` in the environment, or the `pack` file in the
game folder, as the Sea Block template writes it. Two packs exist: the base game with Space Age
(the default), and Sea Block (`SEABLOCK.md` in that pack: Bob's inserters pick up and drop on any
side and reach further after research, and the router lays only what the force has researched as
the last stock read saw it, `out\avail.json`). The pack is not per surface and not swapped in a
run; the catalog, recipes and the plan all come from it.

### Waiting

Only `fk wait` waits, from a fixed budget. `fk wait 90s` waits that long, `fk wait built
X0,Y0,X1,Y1` until the robots have built the area, `fk wait build` until the background build is
done (its exit code), and `fk wait 2m -- COMMAND` runs a command and stops it at the cap. It asks
first: run it again, or add `--sure`. The run has 30 minutes of waiting in all
(`wait-budget.json`). Anything long goes in the background while you keep working.

## The build

`fk build` runs the build script, `game\nauvis.build.py`, in the background: it returns at
once and writes one line per step to `game\out\build.log` (its last line `fk build: done, exit
N`), and one line per step and per net the router reaches to `game\out\build.progress`. `fk
status` says where the build is, and `fk build --stop` asks it to stop: it does before its next
step, or its next net in the route step (exit 3), and the nets routed until then are kept for the
next build. The build reads no game and pastes nothing: it writes the layout, and `fk apply`
pastes it (`fk diff` compares it with what stands first). A step whose inputs are as they were
is taken from the saved ones (`game\out\steps`) instead of run. One build
at a time in a run: a second waits for the first. Each step writes `game\out\<step>.txt`; the
ones to read are `report_checks.txt`, `route.txt`, `size.txt` and `cover_power.txt`, and after
`fk apply` `diff.txt`, `report_bom.txt` and `apply.txt`. START.md walks a build.
`out\timings.txt` gives each step's time.

**A build changes only what changed in the source.** Unchanged rows and routes stay, a net is
patched when a machine or port is added to it, taken off it or moved (`out\route.txt` says
`patched` with how many carriers it kept), and the poles and roboports a build laid stay wherever
the new design leaves their spot free. When no branch fits, a net with belts is never laid anew by
itself: its belts stand, the new end alone fails (`no-route`), and `fk route NET` lays
the net anew when you want that (`route(d, ..., again=["mall1"])` in the script: every net
inside mall1). A renamed instance is
the same instance (same spot, kind and insides: `place.txt` says `renamed  a -> b`), and keeps its
routes and port tiles. A sealed module swapped for one whose ports stand on the same tiles keeps
the nets outside it; only its insides are laid again. A port that moved is a moved end: its
outside net is patched (a belt) or laid again (a pipe). The route depends on what stood before it,
so a module that routes over its own last routes can fail built anew: the route step's `reused`
line says what this build took from earlier ones (routes as they stood, patches, the compiled
store, failures not searched again), and `fk build --fresh` designs from a clean slate (no
committed .fkp, last routes, failure memo or compiled modules read), the way to test a module
before you trust it. A step's options are the keywords of its call in the script: change the
call (`cover_power(d, pole="any", robust=1)`, `route(d, ..., effort="high")`) and build again;
the steps before it are taken from the saved ones.

**A paste never quietly undoes what was changed in the game.** `fk diff` lists every hand edit
the paste would replace, remove or set back, and `fk apply` holds its paste on them
(`by-hand`): put the ones to keep into the design (`fk adopt`, a Literal, a `set` line)
and build again, or `fk apply --yes` pastes over them once. A world entity on a design tile that the toolkit
did not paste is `foreign`: it holds its tiles, and one line names the two ways out, `fk adopt
AREA` and `fk own AREA` (chapter 14).

**What a paste does to what stands** (`fk apply`, `fk paste`, and the lab alike): each
design row gets one verdict against what stands, and the paste line counts them (`paste: 40 same,
2 settings, 1 rotate, 1 upgrade`). `same` places nothing. `settings` is written where the entity
stands: a recipe, a filter, a limit, a circuit condition, on a drill, a pumpjack and an offshore
pump too. `rotate` turns it with a direction write. `upgrade` (the same group and size: an
assembling-machine-1 under a -2, a belt tier) is an upgrade order robots carry out, contents and
settings kept; on the lab it is swapped at once, contents kept. `replace` (the same group, another
size: a splitter over belts) and `clear` (another group in the way) order what stands out under
the new ghost. Nothing the toolkit owns is laid again for a change it can make where it stands.
`fk apply --hold` keeps the old carriers no new row needs up until the new rows stand, so a
rerouted line never drops to 0/s while robots work; `fk wait built` takes them up.

**Room for routes.** A belt fed into a machine by an inserter takes 2 tiles beside it; two machines
sharing a belt between them need 3 tiles apart; a 1-tile gap holds a direct inserter only. Keep a
module's ports and new machines off the path of a main belt that stands. A patch that won't fit
fails alone and leaves the rest standing: move the new machine a few tiles, or lay the net it
joins again (`fk route NET`). A net that finds no way through another's belts may cross by promotion (a straight
run of the other route becomes an underground pair; `promoted` in `out\route.txt`).

### How route works, and what you set

> **WARNING: every router issue is a hierarchy issue, and the hierarchy is yours.** The router is
> handed one sealed module at a time, and then the trunks between modules. It is never handed a
> base. So a net that fails, a route step that runs for minutes, or a module that reroutes when you
> changed something else is a design fault, not a router fault: the hierarchy is missing or wrong
> where it happened. The fix is always the same and always the designer's: seal the sub-unit
> (`module NAME box (x0,y0) (x1,y1) { port ... }`), build it alone on the lab, then compose, so that a change
> inside one module can never touch another. Each level routes a handful of nets: `fk check` says
> `flat` for a level past 60, and the `level` lines below give every level's nets, seconds and
> frame (a minute at one level is too long). The options below tune a search inside one module;
> none of them fixes a design. The checks name the module and the cause.

The nets of a module negotiate for the ground (hands and splitter halves too: two nets on one
machine settle by price), then each is laid **once** and keeps what it laid. A net that fails gets
one last search of its own; no net laid before it is moved. These are keywords of the build
script's `route(d, ...)` call:

- `first=["coal", "fe3p", "mall/*"]`: those nets first, in that order.
- `skip=["st3o", "oil/*"]`: left to you (`manual` in route.txt): a Literal, `fk adopt`. Carriers you write
  into its net file (`status: manual`) are laid as they are and judged like any route.
- `retry_failed="changed"` (the template's): a failed net is not searched again while its ends
  and the ground around it stand as they did (`"always"`, `"never"`; `again=["NET"]` or `fk
  route NET`).
- `failed="keep"` (the template's): a net that fails keeps the route that stood where its tiles
  are still free, so the paste goes on (`"drop"` loses it).
- `area=(x0, y0, x1, y1)`: only nets with a belt or an end in that rectangle are routed again.
- `avoid="FP"`, `within="FP"`, `for_nets=["NET", ...]`: the nets laid keep off a footprint, or
  stand only on it ("Footprints", below); `for_nets` names which nets (patterns too), else every
  net laid: `within="corridor", for_nets=["coal"]` for one route.
- `keep="standing"`: no net with a standing route is laid anew, base-wide, as `fk hold` holds
  one net: a moved or new end is patched in, and when the patch can't, the route stands as it is
  and the net fails (`held (route(keep="standing"))` in route.txt). `again=["NET"]` (or `fk route
  NET`) lays that one anew; nets inside a module that changed are laid with it:
  `route(d, only="stale", ..., again=["cu_burn/2/c"])` (net names, an instance for every net
  inside it, or `"all"`; a lane pair is laid as one, so `"fe_c2|fe_o2"` or either half names
  the pair). Every build lays it anew while the keyword stands, so take it out once the net is
  laid (`out\route.txt`: `routed again: asked`).
- `cost={"belt": 2, "ug": 8, "split": 5}` (keys `belt`, `turn`, `ug`, `split`): the prices the router weighs
  a route by. The defaults are belt 1 a tile, turn 0.6, underground pair 6 and splitter 3. A
  dearer belt makes tunnels pay. Once a pair costs less than five belt tiles (`belt` above
  1.2 at `ug=6`), the router also tunnels over open ground: a yellow pair is two placements
  over up to six tiles. A net that open-ground tunnels can't finish (a straight trunk of tunnels has no
  belt to split from) is laid again with tunnels only under what stands, and its route.txt
  line says so. On games\redgreen (12 nets): defaults 410 belts, 28 undergrounds, 7 splitters
  (445 placements); `belt=1.5` 156/82/7 (245); `belt=2,ug=8` 161/80/7 (248), every net
  connected. Other prices change the order nets claim ground: at `split=6` one of the 12
  (`ins_`) is walled off. Only the nets a build lays anew get the prices; `again=["all"]` lays
  them all.
  Inserters are priced too: `tap` an inserter between a belt and a machine (2),
  `long_tap` a long-handed one (2.5), and `carry` an inserter that carries the net on from one
  tile to the next: a branch off a belt in a splitter's place, or a hop from belt to belt.
  `carry` has no default price: the router lays none until `cost=` names one (`"carry": 2`).
  A carry is laid as wide as its flow: a branch that takes 4/s leaves by two fast inserters
  side by side (2.5/s each at hand size 1), six at most, and nothing more hangs off a branch
  whose inserters are full. `chest` (3) is a tile between two carry inserters laid as a wooden
  chest where that is cheaper than a belt. An item's name works as a key (`"splitter": 40`,
  `"transport-belt": 9`, `"inserter": 3`, `"wooden-chest": 1`), and `"belts": N` prices every
  belt item at N times its default. So `cost={"splitter": 40, "carry": 2}` branches by
  inserters, and `cost={"belts": 30, "carry": 2, "chest": 1}` routes a net of one inserter's flow as a bucket brigade of chests
  and inserters (a larger flow keeps its belts). An inserter branch takes its fill before the
  belt runs on, where a splitter halves; `fk rates` shows both as laid. Nets searched with a
  `carry` price run in Python, not the kernel: slower on a large level.
- `ug="yellow"` (`"red"`, `"blue"`, `"turbo"`): the fastest tier a ribbon's tunnels may take.
  `ug="any"` (the default) takes the fastest tier of the `allow` list of the last `tier` step
  before the route that the network can build, else the slowest the list allows; with no tier
  step before the route (the template's `tier` comes after it) it stops with `route(ug='any'):
  ribbon tunnels follow the build's tier allow list, and none is known at route time`, listing
  the tiers: name one (`ug="yellow"`), or a list (`ug=["yellow", "red"]`), chosen as `any`
  chooses from the tier list. `pipe="copper"`; `hand="any"` (the lowest hand the network can
  build; `hands(d, "minimize", ...)` raises only the connectors whose flow needs more).
- `store=False` (no store), `store="DIR"`, `reuse_lab=True`: the compile store (chapter 11).

The route step writes one file per net, `out\design\<factory>\nets\<net>.net` (its status, seed and
carriers), and the next build starts from these, even when the last one stopped mid-route. `fk
status`, `fk hold`, `fk seed` and `fk route NET` work on them (chapter 11). Whatever its status
(routed, held, seeded, manual), a route is judged the same way, and one that does not join its
net's ends, or leaks into another net, is `FAILED` and counted (a leak between a held or manual
route and a route the build kept is the held or manual one's fault). A held or manual file is
never deleted by a build, and its status, carriers, seed and pin stay exactly as they are; each
route step writes the file again with them (its `# sum:` and `# why:` lines are the build's, and
a comment line of your own is not kept). A file that says `status: manual` leaves its net to
you with no `skip=`, whether it has carriers yet or not. A file whose carriers you edit by hand is read on the next build (each file records a hash
of its carriers, `# sum:`), and `hold` on a net's line in the source pins it from there
(LANGUAGE.md). A net the router can't
find a way for can be sent through a piece from `game\routing.fk` (LANGUAGE.md). `out\route.txt`
has a `group` line for each net that got a group try, a `ribbon` line per ribbon (chapter 8),
`compiled` lines for the store, and a `level` line per level that searched this build (the top
level, or one sealed module; a twin or a stored unit searched nothing): its nets, how many failed,
the seconds and the frame, the one with the most nets first, twelve shown. A level past 60 nets or 60 s
is the check `flat` (chapter 11). Its summary counts what was searched: `5 routed, 737 kept, 584
pass-through` means five nets were laid, 737 stand as they were, and 584 lay nothing (two ports
that meet on one edge, a drill dropping straight in); a rebuild with no change searches nothing.
A level's nets negotiate for ground before they are laid: each is searched as if alone, the
ones that end up on one tile are searched again at a rising price (each takes the cheapest of
the routes its searches have found: over the others' tiles at the price, or round them), and
what still overlaps after eight rounds is taken up and laid again on what the others left.

### Sealed modules compile once

> **The same warning, from the store's side.** A module that routes again when you changed
> something else was not sealed well: its key took in what you changed (a port that moved, a
> parent's frame, a net that crosses it). The route step names what changed in a rerouted unit's
> key; the answer is to seal, frame and port the unit so that nothing outside it is in its key.

Each sealed module is routed alone in its frame, the innermost first, then the nets outside them;
its pipes are laid with it, on its belts. Every module whose routes
all stand is stored in `game\out\compiled\<module>\<key>.json` (`current` beside it points at
the last key laid), belts and pipes together; a build that places the module lays the stored
inside wherever it stands now and routes only the nets that cross frames. A twin's pipes are
taken only where they join nothing of another net: a cell whose pipe runs along its edge is
routed on its own each time (stacked, the pipes above and below would touch), so run a cell's
pipes straight through it, as the megabelt's cells do. The key hashes everything the inside is
laid to (the frame, what stands in it, each net's ends, items, lanes and taps, the children's keys,
the catalog and terrain facts, the router's settings, seeds and held routes, the router version),
so a change inside routes it again by itself; nothing to clear. When a module misses the store,
the route step says which part of its key changed since the module's last entry (`compiled  a:
not in the store; Gears's last entry (3f3459bd) differs in instances, net g/sources`), and
`out\design\<factory>\units.json` records every sealed unit's key and its parts, build after
build. A renamed instance keeps its routes ("The build" above); a
renamed and moved one is a new unit, routed again (its sealed insides come from the store). A
module built alone on the lab from your game folder
writes the same store. Entries written by an older router are not read, and
the route step and `fk status` say so once. Chapter 11 shows the lines.

### After the route: circuits, the paste, robots

A step called with `later=True` (the template's last call, `report_rates(d, later=True)`) is a
report only: its failure is a line and its findings stop nothing. Circuits come from the source and are laid just before the floorplan
(`out\floorplan.txt`, the `circuits` lines, chapter 9); a changed limit is written onto the
inserters that stand. A build changes what stands in one of three ways, and `out\apply.txt` names
each: **written in place** (settings), **upgraded** (another entity of the same fast-replace group
on the spot: inserter tiers, assembler 1 to 3, belt tiers, chests, furnaces, poles) or **laid
fresh**. A recipe written in place leaves the crafter's inserters as they stand, and the paste
says which crafters it swapped. An input hand can still hold the old recipe's item, so keeping it
right is the game's job: change the requests first, and the recipe once the old ingredients are
used. (`apply --relay-hands` makes the paste re-lay a swapped crafter's input hands; it is off by
default and not the way to plan.) Wires follow the design: after the paste, and again when `fk wait built` finds the robots
done, the build adds the missing red, green and copper wires and cuts the ones between your
entities the design lacks (`wires: 3 added, 1 cut`). Ghosts take their wires: the paste's blueprint
carries the wires between the entities it pastes, the build lays the rest on the ghosts, and robots
build them wired. A paste's report always has the line when the design has wires there (`wires: 5
in the design here, 4 in the game after the paste; 1 added (1 on ghosts: robots build them wired),
0 cut`), and one whose end is not in the game yet says so (`1 wait for an end that is not in the
game yet`). `fk sim paste` of a .fkp takes its `w` lines too. A copper wire the design lacks stays while
it is the only thing joining its two poles: when the design joins them through a pole that is
still a ghost, the old wire carries the power until that pole is built, and the line says `2 copper
kept until the design's poles between their ends are built`. The next pass (`fk wait built`, or
the next build) cuts it. A copper wire between two networks the design keeps apart is cut at
once. A build also takes back what it built before
and the design no longer has (`out\own\nauvis.json` remembers what it pasted). After the paste the
robots build the ghosts from stock: the paste says its bill against the network's stock ("Stock
and material" below), `out\report_bom.txt` says what the network can't cover (`short-stock`,
`needs-research`), and a ghost that stays is a blocked build (`fk look`: `ghost SHORT`, `ghost
needs-research`).

### Stock and material

Every build and every paste says what it costs and what the network holds, without being asked.
These are report lines, never checks: nothing stops on them.

**Before the route** (routing can take minutes), `fk build` prints what `place` laid, new against
the committed `.fkp` (the same entity at the same spot counts as kept; do-not-populate apart),
each item beside the stock. Belts, undergrounds, splitters, inserters, poles and what sealed
modules hold inside are not known yet, so it gives an estimate from the netlist, and what the
committed layout carries. From a rebuild of a 4,404-entity world:

```
stock before routing (world): place laid 421 entities, 0 of them new against the committed layout (421 stand as committed)
  not known before routing: belts, undergrounds, splitters, inserters and poles, and what 92 sealed modules hold inside. Estimate from the netlist: 614 nets whose ends lie about 5,042 belt tiles and 321 pipe tiles apart (a spanning tree of the tile distances between ends: a rough size), about 739 inserters (one per machine end)
  the committed layout carries 3,096 belts (2,863 transport-belt, 192 underground-belt, 41 splitter), 516 inserters (452 inserter, 64 long-handed-inserter), 312 poles (257 small-electric-pole, 55 medium-electric-pole), 186 pipes (128 pipe, 56 pipe-to-ground, 2 offshore-pump); routes that still fit are kept, so a build adds less than the estimate when few nets change
  material (estimate): what place laid new and every net routed anew would be about 10,840 iron plates: 70% in belts, 27% in inserters, 3% in pipes; 1,108 copper plates: 100% in inserters
```

The estimate joins each net's ends by a spanning tree of tile distances (a detour lengthens a
belt; a shared trunk, an underground's skipped tiles and a sealed module's own insides shorten
what the router lays) and gives one inserter a machine end. On that world it said 5,042 belt
tiles and 739 inserters; the router laid 3,096 belts and 516 inserters, so read it as the right
size, not the count. **After the last layout step** (route, hands, tier, cover) the build prints
the exact lines: the new entities by item against the stock, what was routed and covered beside the
estimate, and the material of what the build adds and of the whole layout:

```
stock after routing and covering (world): 4,404 entities, 0 new against the committed layout (4,404 stand as committed)
  routed and covered: 3,096 belts (2,863 transport-belt, 192 underground-belt, 41 splitter), 516 inserters (452 inserter, 64 long-handed-inserter), 312 poles (257 small-electric-pole, 55 medium-electric-pole), 186 pipes (128 pipe, 56 pipe-to-ground, 2 offshore-pump) (the estimate before routing: about 5,042 belt tiles, 739 inserters)
  material: the whole layout is 17,268 iron plates: 38% in belts, 18% in assemblers, 13% in inserters, 8% in roboports, 23% the rest; 7,835 copper plates: 43% in power, 23% in roboports, 10% in inserters, 9% in assemblers, 15% the rest; and 1,756 plastic bars, 1,313 steel plates, 910 stone, 128 wood, 50 iron-ore
```

The same world built with no committed layout, against a stock read 4 minutes old, names each
item's need and the network's count, and what is short:

```
stock after routing and covering (world): 4,370 entities, 4,370 new against the committed layout (0 stand as committed)
  new[transport-belt=2852/144(-2708) inserter=452/26(-426) small-electric-pole=260/0(-260) underground-belt=194/20(-174) stone-furnace=74/0(-74) ... +12 kinds] against the last read, 4 min old (out/stock.json, tick 17100); short[transport-belt=2708 inserter=426 small-electric-pole=260 underground-belt=174 ... +11 kinds (37)] 3,965 stay ghosts until made or brought
  material: what this build adds is 17,166 iron plates: 39% in belts, 18% in assemblers, 13% in inserters, 8% in roboports, 22% the rest; 7,844 copper plates: 43% in power, 23% in roboports, 10% in inserters, 9% in assemblers, 15% the rest; and 1,756 plastic bars, 1,313 steel plates, 910 stone, 130 wood, 50 iron-ore
```

The lines also go to `out\stock.txt`. **The stock** is the logistic networks' contents, what
robots build from. With the game link the build reads it live and keeps it as `out\stock.json`;
a build without one (the design half of `fk build`, on this machine) reads that file and says how
old it is, or `out\avail.json`'s counts for the items a build read (`?` for the rest), or says
`stock unread`. Every paste and `fk material --stock --live` keep the file fresh.

**A paste** (`fk paste`, `fk apply`, a sim play's `paste` line) says, as it pastes, what
robots must now bring to its area (its ghosts and upgrades, by item, those of an earlier paste
there included) against the network's stock, what is short and stays a ghost, and the material.
Two lines, so a play's log reads as a stock history. From a sim play of the p1 plan:

```
[  6]     0h04m tick    14400  sim: paste base: 135 rows, 60 new ghosts, 4 settings written (tick 14400)
  bill[inserter=22/48 medium-electric-pole=12/74 passive-provider-chest=10/10 stone-furnace=10/0(-10) requester-chest=4/6 lab=2/0(-2)] 60 ghosts in 6 kinds against the network now (tick 14400); short[stone-furnace=10 lab=2] 12 stay ghosts until made or brought
  material: what robots build here is 254 iron plates: 35% in inserters, 28% in labs, 28% in chests, 9% in poles; 208 copper plates: 64% in chests, 16% in inserters, 14% in labs, 6% in poles; and 136 steel plates, 50 stone, 28 plastic bars
```

`ITEM=need/have`, and `(-N)` where the network holds N too few. With nothing short the line names
the thinnest margin instead (`the thinnest is assembling-machine-1 (3 for 3, +0)`). A build's
apply prints the same two lines as `apply: bill[...]`, and `out\apply.txt` keeps them under its
head line.

**`fk material`** says any bill in materials: each item down its recipes to iron, copper and steel
plates, plastic bars, stone, coal, wood and sulfur (a fluid is free; an ore an item takes as it is
counts as itself), and the share of each material by what holds it: belts, inserters, poles,
pipes, assemblers, furnaces, drills, chests, roboports, labs, power (an item that places nothing
is its own group, `iron-gear-wheel`). `fk material FILE.fkp` is a layout, `FILE.fkp --against
OLD.fkp` what a stage adds and what it takes up, `--bill transport-belt=618,fast-inserter=26` a
bill, `--stock` the network's stock (the last read; `--live` reads it now), `--made` the share of
the plates made that sits in each group's products (production statistics, `--live`):

```
material s2.fkp against s1.fkp: 60 entities new, 75 stand in both, 2 only in the old one
  what the new stage adds is 254 iron plates: 35% in inserters, 28% in labs, 28% in chests, 9% in poles; 208 copper plates: 64% in chests, 16% in inserters, 14% in labs, 6% in poles; 136 steel plates: 82% in chests, 18% in poles; and 50 stone, 28 plastic bars
  bill[inserter=22/22 medium-electric-pole=12/55 passive-provider-chest=10/0(-10) stone-furnace=10/0(-10) requester-chest=4/2(-2) lab=2/0(-2)]
  against the last read, 2 s old (out/stock.json, tick 20000): short[stone-furnace=10 passive-provider-chest=10 requester-chest=2 lab=2] 24 stay ghosts until made or brought
```

On the p1 planner at 0h22m, `fk material --stock --live --made` said:

```
stock: 1,443 items in 24 kinds, the network now (tick 79200)
  the network holds 2,818 iron plates' worth: 37% of it as power, 21% as belts, 13% as roboports, 12% as inserters, 7% as pipes, 10% the rest; 2,560 copper plates' worth: 66% of it as power, 18% as roboports, 5% as inserters, 3% as chests, 3% as belts, 5% the rest; 642 steel plates' worth: 58% of it as power, 17% as poles, 14% as roboports, 11% as chests; and 552 coal, 198 plastic bars, 195 stone, 11,987 uranium-ore, 18 copper-ore
of the 400 iron plates made by 0h22m, 18% went into labs, 82% elsewhere (intermediates, science, stock, burnt)
```

A product made counts once, with the plates its parts hold (a gear in a belt is the belt's); what
sits in intermediates, science or a chest, or was burnt, is "elsewhere". When the products made
hold more plates than the base made (their parts came from a kit), the line says so and counts
against what they hold.

The numbers are exact for what they count (a bill, a layout, a read of the game); only the
before-route carriers are an estimate, and they say so. A share of a plate is a share of the
plates the bill takes, not of the base.

## The build script

`game\nauvis.build.py` is the build `fk build` runs: a Python script that calls the steps of
`fkcore.build` in order. Each step takes the step data the one before returned and returns new
step data (`d = place(d)`); it never changes what it was given, so the script may look at a
result (`d.verdict`, `d.layouts`, `d.report`), hold two and pass on the one it chooses. The
template is in your game folder (a copy of `.toolkit\fkcore\default_build.py`) with a comment
per call. Keep it or change it. Options are Python values, as keywords of the call:
`hands(d, "minimize", allow=["inserter", "fast-inserter"])`, `route(d, again=["coal"],
avoid="FP", for_nets=["coal"])`, `cover_power(d, pole="any", robust=1)`; a misspelt keyword is
the call's `TypeError`. Each step's docstring in `.toolkit\fkcore\build.py` is its reference. It
reads no game and pastes nothing: `fk diff` and `fk apply` are their own commands. The template:

```python
from fkcore.build import *

def build(game, fresh=False):
    d = read_surface(game, "nauvis", fresh=fresh,
                     unread={"hand": "fast-inserter", "pole": "medium-electric-pole"})
    d = read_terrain(d, "map")
    d = run_models(d)
    d = elaborate(d)
    d = size(d)
    d = report_rates(d)
    d = asks(d)
    d = place(d)
    d = stock(d, "before_route")
    d = route(d, only="stale", retry_failed="changed", failed="keep", effort="normal",
              hand="any", ug="yellow")
    d = hands(d, "minimize", allow=["inserter", "fast-inserter", "bulk-inserter"])
    d = tier(d, "minimize", allow=["yellow"])
    d = judge(d)
    d = cover_robots(d, "logistic")
    d = cover_power(d, pole="any")
    d = stock(d, "after_cover")
    d = floorplan(d)
    d = checks(d)
    d = write_layout(d)
    report_rates(d, later=True)
    return d
```

`fk build` runs it with a run context around it: each step's result is saved (`out\steps`) and
taken again while its inputs are as they were, each step says its line (the call and the head of
its report: `[10] route(only='stale', ...)  gears: 2 routed, ...`) and writes `out\<step>.txt`,
a stop request is taken between steps, a patch that misses is said by name, and the last line is
the verdict (a script that never calls `judge` has its last result judged). The run holds no
build data: run with plain Python, the same calls return the same values, with nothing saved
or said. `fk build --fresh` passes `fresh=True` to `build`.

- `read_surface(game, "nauvis", unread={"hand": "fast-inserter", "pole":
  "medium-electric-pole"})` says what `any` takes where no stock was read (no
  `out\avail.json`): a row's `inserter=any` (or no `inserter=`), `route(d, hand="any")`,
  `cover_power(d, pole="any")`, `floorplan(d, bridge_power="any")`. With a read it says nothing,
  and `any` chooses from the read. Without it, `any` with no read stops the build: `hand=any: no
  stock read (out/avail.json) to choose from: name the hand kind (inserter, fast-inserter, or
  another; ...), read the stock (fk avail --save on the game host, or fk diff --stock), or say
  what any takes with no read (read_surface(..., unread={"hand": "fast-inserter"}) in a build
  script)`. A run reads its stock before its first build; the template's `unread` holds in a
  lab or a copy of a game folder without `out\`. (`fk check` and `fk
  rates` on one file lay nothing for the game and take a fast inserter and a medium pole, and
  say so.)
- `malformed` is the one stop every build has: source that does not read stops the build, and
  every other finding is reported and the build goes on. `d = stop_on(d, "no-route",
  "no-power")` right after `read_surface` stops it on those codes' findings too, from that call
  on (a stopped build writes no layout). `fk apply` holds its paste on a hand edit the diff
  lists (`by-hand`) until `--yes`.
- `size(d)` counts the `n=auto` lines; `size(d, payback="2h")` also counts what the design draws
  over two hours.
- `asks(d)` writes the ask table, `out\asks.txt`: a figure for each connection of each net, items a
  second, and each net's total, with where each figure comes from (`recipe`: the machine at
  full speed; `stated`: your `rate=`; `net`: what the rest of the net makes or needs;
  `intermittent`: owed connection only). It is worked once, before the route, and the route,
  `hands`, `tier` and `judge` all size to it: a hand or a lane is raised until it carries the
  figure of the end it serves, and no further.
- `route(d, only="stale", retry_failed="changed", failed="keep", effort="normal",
  hand="any", ug="yellow")` is the template's call (above): `ug="yellow"` because its `tier`
  step, after the route, allows yellow.
- `hands(d, "minimize", allow=["inserter", "fast-inserter", "bulk-inserter"])` raises only the
  hands whose flow needs more (`out\hands.txt`), to the kinds `allow` names; `hands(d,
  "maximize", allow=[...])` takes the fastest allowed hand everywhere; `downgrade=True` may take
  a standing fast hand back. `allow` has no default, in either mode: `hands(d, "minimize")`
  without it stops with `hands minimize: allow= is required: the inserter kinds this build may
  lay as short hands, from inserter, fast-inserter, bulk-inserter`.
  Where even the best hand is too slow the router lays up to 6 inserters between a machine and its
  belt (or the next machine), as many as fit, counted in the best hand the network can build at
  the force's hand sizes (with no stock read, the fast inserter; the bulk inserter where its bulk
  hand makes it faster; with `route(d, hand="inserter")`, the plain one). A mall (chests of things
  you build with, or of several products, and the machines that only feed them) keeps one
  inserter a link. `hands` takes the bulk inserter only where it carries more than a fast one. A hand that still carries less
  than its link needs is a `too thin` line of this step's report, long-handed ones too, each hand
  at its share of the link: a prediction, no finding (judge.txt grades the asks). Its `research:` line says what it read: the hand sizes (`out\force.json`
  and its tick, or hands of 1 assumed) and what robots can build (`out\avail.json` and its tick).
  Without `out\avail.json` (a copied folder: git keeps no `out\`) a hand the committed layout has
  keeps its kind, and new ones take the kind their flow needs with a `research-unknown` check; a hand the
  read lowers (`downgrade=True`) is counted.
- `tier(d, "minimize", allow=["yellow", "red"])` lays red belts where a yellow lane is too thin
  (`red=N` caps how many; `"maximize"` the fastest allowed everywhere; never down a tier without
  `downgrade=True`). `allow` has no default: `tier(d, "minimize")` or `"maximize"` without it
  stops with `tier minimize: allow= is required: the belt tiers this build may use, from yellow,
  red, blue, turbo`. `tier(d, "yellow")` names its tier and needs none.
- **Belts and inserters are settings you choose for each build.** The router lays every net
  under exactly what is set; nothing upgrades on its own. Say what this build may use, from what
  you have researched and in stock:
  - `route(d, hand="fast-inserter")` (or `"any"`) sets the hand the router lays;
  - `hands(d, "minimize", allow=["inserter", "fast-inserter"])` sets the types the hands step
    may raise to;
  - `tier(d, "minimize", allow=["yellow", "red"])` sets the belts, and `route(d, ug=...)` the
    ribbon tunnels.

  `minimize` still takes the cheapest of what you allow that carries each figure. The template
  allows every hand kind and yellow belts only: allow more belts when the verdict says `short`
  and you have them. The `hands` and `tier` calls must say their lists; there is no default. A
  net's
  width is its own line's `width N`. For one net or module, a `settings` line in its source sets
  the router's hand choices: `settings fe: far off` (no long-handed inserters), `count 2` (that
  many hands at an end), `fast-inserter only`, `ground off` (laid once, without negotiating
  ground with the unit's other nets), `share off` (never rides another net's belt). `accept
  NAME` says a shortfall there is your choice: the judge reads it as `limited by setting`, not
  as the router's. `route(d, settings="...")` sets the same for the whole build.
- `judge` grades every route against the ask table and gives the build one verdict line, in
  `out\judge.txt` after a line for each factory, before the checks it raised:
  `verdict: complete (15 nets: every net connected, nothing leaking, every ask met)`, or
  `verdict: short (15 nets: 0 not routed, 0 design-bound, 0 limited by setting, 1 unresolved)`.
  Each net that is short has a line saying why, in one of three classes. `design-bound` is said
  only when a stated bound proves it: the net's drivers supply less than a consumer asks, a
  port is narrower than its figure even at the top belt tier, or a pipe run needs a pump.
  `limited by setting` is said when the build capped the toolkit's effort (`route(d,
  hand="inserter")` names one hand; the `tier` step's `allow` list when one of the net's lanes
  is full or a port's lanes would carry its figure at a tier the list leaves out, the `hands`
  step's `allow` list when one of its hands is; the judge writes them `route(hand='inserter')`,
  `tier(allow=['yellow'])`, `hands(allow=['inserter'])`), or a net's own settings turned something off or accepted it (`far off`,
  `accepted: count`). `unresolved` is every other shortfall, and blames neither side: `net
  cable: unresolved: circ/m0 gets 1.2/s of 3/s copper-cable` is a hand or lane you can raise,
  a route you can lay again, or a design to change. A net of two items grades each end against
  its own item: a requester of plates and gears into science machines is owed what they take
  of each. Fluid ends are not graded for rate: a pipe that joins them counts as their full
  figure (whatever it really moves), and a segment too long to move fluid without a pump as
  nothing. `not routed` and `leak`
  are the route's. Each lane is graded on what really rides it: a lane holding an item its net does not
  carry reads `unresolved`, naming where the item gets on (a held or hand-laid route; the router
  never lays one). The router fails a net it can only lay that way, with the reason
  (`the lanes can't be kept: ...`, `its route would put items on another net's lane: ...`). The judge stops nothing: `stop_on(d, "design-bound")`, `"unresolved"` and the rest
  stop the build (and so the layout it would write) on that class if you want them to.
- `cover_robots(d, "logistic")` lays roboports so every logistic chest and `logistic=` hand is
  in a logistic area; `cover_robots(d, "build")` so every entity is in a construction area. The
  mode is required. The roboports are joined into one logistic network: two join when their logistic
  areas (squares) touch or overlap, and the step lays roboports between the parts where free
  spots allow (`robots-split` names what stays apart). The design's own `Roboport`s and the
  surface's network stand, serve and join; one that serves nothing is `robots-idle`. None on a
  free surface, where a `Roboport` goes in the design; no storage chest, so put one in your hub.
  `cover_power(d, pole="any")` the
  poles, medium where the network can build them, else small (`floorplan(d,
  bridge_power="any")` the same for the bridge to the plant's grid). The choice comes from
  `out\avail.json`, written by `fk diff --stock` and `fk apply`; with none, from read_surface's
  `unread`, else the build stops (`pole=any: no stock read ...`). `pole=` also takes a list in
  order of preference, `pole=["small-electric-pole", "medium-electric-pole"]`, and `"any"` in a
  list is the pick above, then every
  other kind the network can build. The cover lays the first kind; a machine no free spot of it
  can power ("all 25 spots ... are taken") gets the next kind, that machine alone, and so does a
  gap the first kind's wire cannot cross. The report gives the poles per kind. A small and a medium
  pole are both 1x1, so one fits wherever the other does: the order matters between a 2x2 pole
  and a 1x1 one, from a small pole's reach to a medium's, or where a medium's wider supply would
  reach another power domain.
- `cover_beacons(d)` lays beacons for every machine whose source asks for them (`beacons=8,
  beacon=speed-module-3` on the machine or row, the counts the rate model already takes): each
  such machine ends in the effect area of that many beacons, the design's placed beacons
  counted. Put it after `place` and before `route`, since beacons take cells the routes go round.
  A machine left short is a `beacons-short` line. `beacon="KIND"`.
- The covers keep nothing of an earlier build: `cover_robots` and `cover_power` lay their
  roboports and poles from this build's layout alone, the same ones for the same layout. A pole
  or roboport that should stay is one the design places (`Pole`, `Roboport`); it stands, serves
  and joins. Two poles join when the straight-line distance between them is within the lesser
  wire reach.
- **Stages from one design.** Build the full design first and keep its `.fkp` as the last step
  file. For each earlier stage add a `dnp a, b, ...` line for the parts that come later, build
  again and keep that `.fkp` as the stage's step file. Every step file then has the same rows
  at the same places under the same keys: the stage's poles and roboports are the full
  design's, and no pole is laid for the stage alone, so a later step's paste under the same
  name orders nothing of an earlier one out. What differs is `dnp=1`. With `trim=True` (the
  default) a pole that powers nothing built and joins nothing built is `dnp=1`; a DNP pole the
  built part needs for power or to stay one network is built. `cover_power(d, ..., trim=False)`
  builds every pole in every stage. Roboports are not staged this way: `cover_robots` covers what
  is built, so each stage gets the roboports its own built part needs. `hands(d, "minimize",
  ...)` is not part of
  this: built stage-first it can pick a slower inserter for a stage's smaller flow, which the
  next step's paste then replaces.
- A design can plan its own power: `Pole` instances in the `.fk` (in a module or at the top
  level) are the design's and no step moves them. `cover_power` counts them and adds a pole
  only where they leave a machine unpowered or two networks apart, without saying which
  machine it was for. `cover_power(d, check=True)` lays no pole and takes the cover's own out: it
  judges the design's poles, with a `NO_POWER` line for each built machine in no supply area
  (the nearest pole and its distance) and a `power-split` line for each network out of wire
  reach of the first (`game\out\cover_power.txt`; `stop_on(d, "no-power")` holds the build).
- With the world's grid read (the surface's `power grid X,Y`, below), `cover_power` takes that
  grid's poles near each plot as fixed roots and wires the plot's poles to them (the grid's poles
  are never laid or moved: they stand in the world). `floorplan` says which plots are on the
  world grid, with its id and stats, and `NO_POWER` names it for a plot that reaches neither it nor
  a generator; one `power-short` line per plot weighs its full-load draw against the grid's spare
  capacity. `stop_on(d, "no-power")` is how a build script makes `NO_POWER` hold the build.
- `cover_power(d, pole="any", robust=1)` lays extra poles so the power stands a loss: any one pole goes
  (destroyed, mined, its tile taken by a re-route) together with every pole in its wire reach,
  and only what those poles alone cover goes dark. `area=N` makes a loss blank every pole in
  the box N tiles wide round the lost one (30 to 50 tiles for a second route that keeps well
  apart from the first; `area=` without `robust` means tier 1). `robust="5%"` lets no loss
  darken more than 5% of the draw. The extra poles stand outside the lost area, so they make a
  second route, not a second pole beside the first. `seed=(x, y)` (in the factory's frame;
  `seed=True`: the `power grid` pole) makes every box round that point one network, so a build that grows outward
  from it is powered at every step. Poles count as connected when they are within wire reach of
  each other. Each option adds a line to the report (the worst loss and what it strands); what
  no free spot can fix is a `power-fragile` check (`stop_on(d, "power-fragile")`), such as a corridor
  too narrow for a second route. A pole holds as many copper wires as reach it (measured on
  2.1.24: 40 on one pole; the 5 a hand-placed pole joins by itself is not a cap), so every pole
  in reach of another is wired into its network.
- `fk apply` pastes only what is stale; `fk apply --area A` one region. `write_layout(d)` writes
  the `.fkp` files the next build keeps to (the one before is
  kept in `out\fkp-history\`, the last 8 of each).

### Power and roboports as tools

In the build script the poles and roboports can be calls of your own instead of the
`cover_robots` and `cover_power` steps. A tool returns what it would add and changes nothing:
you see the bill, decide, and hand the layouts on yourself (`take`). It reads no game, stock or
`avail.json`, keeps every standing pole and roboport where it is and in its kind, and marks
nothing `dnp`. The template runs the two steps; the tools are for a script of your own.

```
from fkcore import power, robots, stock

power.poles(layout, cat, *, kinds=("medium-electric-pole",), roots=(), keep=None, frame=None,
            targets=None)                # targets: power only these keys
  .poles        new poles, keys power/pole<k>      .unpowered  [(key, reason)]
  .networks     wire networks, roots included      .bill       {pole item: count}
  .split        [[pole keys]] each network when they are not one
power.check(layout, cat, roots=())     # .unpowered, .networks, .splits; lays nothing
robots.ports(layout, cat, *, mode, kinds=("roboport",), targets=None, keep=None, network=None)
  # mode "logistic" or "build"; joined into one network (connect=False: not)
  .ports  .uncovered  .bill  .split [[keys]] parts apart  .idle  kept ones serving nothing
robots.check(layout, cat, *, mode, targets=None, network=None)   # the same findings; lays nothing
beacons.wants(flat)                    # {machine key: (count, [modules])} the source's beacons=N
beacons.cover(layout, cat, *, wants, kinds=("beacon",), keep_out=())
  .new  .missed [(key, reason)]  .have {machine key: beacons reaching it}  .bill
beacons.check(layout, cat, *, wants)   # .missed, .have; lays nothing
robots.reach(layout, cat, roboports)   # the entities no construction area reaches
stock.bill(layout, cat)                # {item: n} of the built rows
stock.read(game_folder)                # the last saved stock (out\stock.json), or None
stock.short(bill, stock)               # {item: missing}; {} when it fits
stock.over(layout, cat, stock, laid=result.new)   # [Over] items the result takes past the stock
layout.with_(result)                   # a new layout with the result in
d.layouts  d = take(d, layouts=...)  say(text)  stop(d, reason)   # fkcore.build
```

`kinds` lists the kinds allowed, first preferred: a later one goes only where the first has no
spot or cannot bridge a gap. `roots` are what the network must join (the plant's poles: keys,
poles, or tiles a pole stands on). `keep` (default: every pole of the layout) stand; a pole
outside it is laid without. The poles and roboports the tools lay (`power/pole<k>`,
`robots/port<k>`) are not carried into the next build: each build lays them again from its own
layout, so the same design gives the same grid under the same keys, whatever the build before
wrote. A pole you place yourself under another key is carried and kept.

`docs\examples\build-power.py` is the default build with the two steps replaced by a function
of its own, `d = lay_power(d)` after `judge`:

```python
def lay_power(d):
    have = stockmod.read(d.root)
    done = {}
    for factory, lay in d.layouts.items():
        rp = robots.ports(lay, d.cat, mode="logistic")   # roboports for the chests
        lay = lay.with_(rp)
        got = power.poles(lay, d.cat, kinds=MEDIUM, roots=plant)
        if got.unpowered:
            stop(d, ...)                                 # nothing half-powered is written
        short = stockmod.short(got.bill, have)
        if short:                                        # the script's own policy
            small = power.poles(lay, d.cat, kinds=SMALL, roots=plant)
            ...
        done[factory] = lay.with_(got)
    return take(d, layouts=done)
```

Copy it into `game\` as `nauvis.build.py` (the template's place) and `fk build`.

### Stages as a cut

In the build script a stage can be a call instead of a `dnp` line and a build of its own: route the
whole design once, then cut each stage from the routed layout. A cut takes a few milliseconds
(13 stages of a 1,000-row base in a third of a second), where laying each stage out again took
seconds to minutes.

```
from fkcore import stage

stage.cut(layout, flat, cat, *, without=(), only=(), cells={})
  .layout    every row of layout at its place under its key; what the stage leaves out dnp=1
  .left_out  [(key, why)]: each instance cut, and ~<net> for each net that lost carriers
  .starved   [(key, why)]: a kept end whose every driver (or consumer) on a net is cut
  .trees     [(~net, why)]: a fluid net kept whole though some of its ends are cut
  .bill      {item: n} of the built rows        .counts  rows cut, rows built
```

`layout` and `flat` are a factory's (`d.layouts["world"]`, `d.flats["world"]`). `only` names the
instances the stage holds, `without` the ones it leaves out (inside `only` too: `only=("boot2",),
without=("boot2.kc",)`), and `cells={"fur": 2}` keeps a Stack's first two cells, as
`Stack<built=2>` does. A belt, pipe or inserter of a net stays when it carries from a kept driver
to a kept consumer; a belt with two nets on its lanes stays while either net has one, and a pipe
network stays whole while it has one. A machine whose feed or sink was cut is in `.starved`
(a chest fed by a second net of the same item is not). The cut reads no game or file, writes
nothing and never changes the layout you give it; a row of `.layout` is its own, so a recipe you
set on one stage is not set on another.

Poles and roboports are not cut: lay them per stage with `robots.ports` and `power.poles` on
`.layout`, an earlier stage's kept, so the grid only grows. `docs\examples\build-stages.py` routes
the default build once, cuts three stages, lays their roboports and poles, and writes each
stage as `out\stages\<name>.fkp` with `fkp.save` (a plain write; `write_layout` writes only the
committed design, the last stage). Copy it into `game\` as `nauvis.build.py` and `fk build`.

**Pieces.** A file of some rows of the layout, without the rest (a piece pasted on
its own, a settings-only file), is cut with `stage.settings_of(layout, keys)`, where `keys` names
instances or rows. When a branch onto a lane pair lands in the piece and the pair's trunk in
another (`~coal|ore/rb0 net=ore`: no row of the piece carries `coal`), the cut writes a
`net coal` line into the piece. That line says `coal` is a net of the whole the piece came from,
so the layout check passes. A piece that is broken in itself still fails: two rows on a tile, a
belt with three lanes, or a `~net` that the whole doesn't carry either. A script that builds its
own piece from a layout writes the same lines with
`layout.copy(entities=rows, wires=..., nets=stage.piece_nets(layout, rows))`; there's no need to
carry a standing trunk row along.

### The ladder: throughput options and the feedback that names each

The ladder is the ordered set of options that lift a net's throughput. Nothing climbs it for
you: each build lays every net under the options you set, and the reports say which option holds
a net back. You raise that one and build again. Here are the rungs, lowest first, with the
setting that raises each and the line that says it binds:

| option | rungs | raised by | the line that says it binds |
|---|---|---|---|
| hand kind | inserter, fast-inserter, bulk-inserter | `hands(d, "minimize", allow=["inserter", "fast-inserter"])` (the build); `settings NET: fast-inserter only` (one net, in its source) | judge.txt `net N: limited-by-setting: ... the settings cap it: hands(allow=['inserter'])`; hands.txt `too thin: net N: ... a faster rung`; route.txt `short: M gets 0.86/s of 1.47/s by 1 inserter; 1 fast-inserter would meet it` |
| long hands | off, last (only where no short hand routes), auto | `settings NET: far auto` | judge.txt `... the settings cap it: far off` |
| hands per end | 1 up to 6, as many as fit | the router lays the count the flow needs; `settings NET: count N` fixes it | route.txt `short: ... by 4 fast-inserter; no set of the force's hands meets it on the machine's perimeter`; judge.txt `count 2` or `accepted: count` |
| belt tier | yellow, red, blue, turbo | `tier(d, "minimize", allow=["yellow", "red"])` | judge.txt `... the settings cap it: tier(allow=['yellow'])`, or `port P carries 15/s as laid (2 lanes) and is asked 18.8/s, which its lanes carry at red; the settings cap it: tier(allow=['yellow'])`; tier.txt `158 entities need more than yellow carries (up to 21.07/s a lane)`; report_rates `~N/b2.L (yellow lanes): 11.985/s required of 7.500/s, ratio 1.60` |
| lanes and width | one lane, two lanes, `width N` belts | the net's own line: `width N`, `lane L`, a pair `lanes A \| B` | judge.txt `design-bound: ... port P carries 15/s as laid (2 lanes, 60/s at turbo) and is asked 70/s` |
| splitters and undergrounds | laid by the router where the route needs them | no setting; they take the tier of the belt they stand in | route.txt `routed N: ... 20 belts, 2 underground ends, 1 splitters`; tier.txt counts them with the belts |

- **The judge names the binding option.** A net is `limited-by-setting` when an `allow` list
  or a net's settings stop it: `tier(allow=[...])` where one of its lanes is full,
  `hands(allow=[...])` where one of its hands is. The words after `the settings cap it:` are the
  list to lengthen.
  `design-bound` is a stated bound: a consumer asks more than the drivers supply, or a port's
  lanes carry less than its figure even at the top tier. A port that a faster tier would carry
  is the `tier` step's `allow` list's: `which its lanes carry at red; the settings cap it:
  tier(allow=['yellow'])`. `unresolved` blames neither side.
- **report_rates says what the build carries.** After the route, its `routed` table gives each
  net's `asked/s` and `got/s` and the connector that holds it (`critical connector`, with its
  tier and ratio).
- **The scope of each option.** The `allow` lists are the whole build's. `minimize` gives the
  higher rung only to the connectors whose figure the lower ones miss, so a net that isn't short
  keeps its yellow belts and plain hands. For one net, the hand kind, the count and long hands
  go in a `settings` line of its source, and `width` and `lane` on its own line. All of these
  route the net again.
- **Without `out\avail.json`** a hand the committed layout has keeps its kind, whatever
  `allow` says. In a copied folder the climb then starts from the hands the last build laid.

`docs\examples\build-ladder.py` climbs in code. It routes once, then runs rounds of `hands`,
`tier` and `judge` on the routed draft. It starts from the rungs it chooses (`hands(d,
allow=["inserter"])`, `tier(d, allow=["yellow"])`). After each round it reads `JudgeNet.cls`
and `.why` for every net (`d.judged`). Each `allow` list that a `limited-by-setting` net names
goes one rung up, and the loop stops when no net is limited by setting or each list that binds
is at its top:

```
round 1: hands(allow=['inserter']); tier(allow=['yellow']); 55 limited by setting
round 2: hands(allow=['inserter', 'fast-inserter']); tier(allow=['yellow', 'red']); 55 -> 11 limited by setting
round 3: hands(allow=['inserter', 'fast-inserter', 'bulk-inserter']); tier(allow=['yellow', 'red', 'blue']); 11 -> 0 limited by setting
ladder: stopped, nothing limited by setting
```

That is belt-switch.fk built fresh. Copy the script into `game\` as `nauvis.build.py` and `fk
build`.

## Surfaces

A surface is a game surface with a surface file, `game\<surface>.surface`: what is true of the
surface itself. The world design (`design nauvis.fk`) says where the plots go (chapter 12).

```
surface  nauvis
terrain  map                                  # map.terrain.json: the bare ground, read at kickoff
cliffs   block                                # ignore, once you have cliff explosives: routes, rows and poles cross cliffs, and `on-water-or-cliff` lists each cliff to blast
catalog  base
design   nauvis.fk                            # the plots, from the world design
watch plots:      keep                        # something placed by hand in a plot: kept, listed
watch sanctioned: mark 2h                     # ... outside every plot: marked for two hours
notify   nearby                               # alerts for what is built: nearby, all or off
target automation-science-pack 10/min         # a rate the whole surface should make
power grid 10.5,-3.5                          # a standing pole: its network is the world's grid
keep-out water^2 + north-road                 # a footprint no factory lays anything on (fk fp)
```

Properties: `free` (things are free there: a paste's ghosts are revived at once, nothing is built
by robots, a slot is emptied by a direct destroy, a look may take the whole design, `notify`
defaults to `all`, `cover_robots` places nothing; a file without `free` is a base), `force NAME`
(whose the paste is, default `player`; the lab's is `force lab`), `terrain NAME|none`, `catalog`,
`design`, `notify`, `remind`, `watch`, `target`, `power grid X,Y` (one standing pole, in map
coordinates, whose electric network is the world's grid), `robots`, `claim` (a box every factory's
build keeps clear), `keep-out FP` (a footprint, Footprints below), and the older `place`
lines (`place iron = iron origin 40,-20 rot 0 box 0,0 29,29`: the plot's origin, its turn and its
area in the factory's own cells; `fk migrate-surface` writes a world design from them). A
file written before 3.1 had `mode play|lab`: still read with a note, `fk migrate-surface
--mode-only` rewrites it. The lab's file is `surface lab`, `free`, `force lab`; it needs none.

Every top-level sealed instance of the world design is a **plot**: its name the factory's, the
file it is imported from the plot's `.fk`, `@(x, y)` its origin in map coordinates, `box (x0,y0)
(x1,y1)` its ground about that origin (or the file's own top-level `box` line); `gap N`, `retired`, `temporary until ...` and `@patch(resource)` go on the instance line.
A plot owns every tile inside it, plots never overlap, and a plot may not hold the surface's own
buildings, which is why a template gives a new run one plot with the kit and the plant declared
inside it. Move a plot by changing its `@(x, y)`: the build takes up what stood on the old ground.

### Building on the lab surface

Chapter 13. The lab is a game surface like any other (`free`, `force lab`), where none of the
fair-play rules apply and Rory watches with `/lab`. `fk alone NAME --surface lab` (or `fk lab
NAME`, which adds the stand-ins) gives NAME.fk a workspace `lab\NAME` with a surface file that
places it on a slot of its own, runs the build script there, and the apply pastes and revives it.
A blueprint goes on the lab as a Literal in a file of its own, then `fk lab try`. `fk alone`
builds a module alone on any surface (`--surface nauvis`: robots build it, nothing is destroyed).
Power, stock and infinity feeds are god-mode stand-ins you ask for by name, only where things are
free: `fk standin NAME supply | feed | ore` (`ore --copy-ore AREA --to X,Y`, `ore --ore iron-ore
--area A [--amount N]`, `--clear-ore`). `fk lab NAME --from stages\4` builds from a stage's folder. `fk clear GAME AREA [--surface S]`
empties an area of a free surface (everything but characters and resources), so a surface-level
design pastes on clean ground; an apply on a free surface destroys the toolkit's own entities the
design has dropped (a re-routed net's old belts) where they stand, cancels the deconstruction marks
the paste left, and puts each machine's modules straight into its slots (no robot comes to fill
an item request there). `Chest<infinity, item=, rate=>`
is the stand-in source a design declares itself (LANGUAGE.md), pasted and diffed like any chest.

## Bounds and obstacles

A design is laid out from its source and the terrain file, never from the live world. To keep a
factory in bounds, give it a plot. To make the design go round what stands in the world, read it
in on purpose: `fk read-terrain --surface nauvis --area X0,Y0,X1,Y1 --entities` puts every built
entity there that the design does not own into `map.terrain.json` as blocked tiles, and the next
build routes, poles and roboports round them. Ghosts, trees, rocks, cliffs and units are never
obstacles; without `--entities` only the bare ground (water, cliffs, ore) is merged; `--replace`
drops everything first. The read also records where a new pipe would join a standing pipe,
pipe-to-ground or machine (`standing pipes: ... tiles` in its summary): the router lays no pipe
on those tiles, and starts or ends a net with a pipe-to-ground where its port tile is one. A
terrain file read before 4.0.33 has no such record (`standing pipes: not recorded`), and a pipe
routed beside a standing one joins it; reading the area again with `--entities` adds it. `fk robots [AREA]` reads the standing roboports against the design's
logistic chests and changes nothing (chapter 14).

`--entities` also records every roboport on the surface, so robot reach needs no game after it.
`floorplan` judges each plot against them, the design's own roboports joining where they reach:
`out-of-reach` names the rows no construction area covers (`stop_on(d, "out-of-reach")` holds
the build), and `no-robots` a logistic chest and `logistic-out-of-range` a `logistic=` gate outside every
logistic area (such a gate never fires). `read_terrain(d, "map", reach=True)` in the build script blocks the ground no powered
roboport builds, and the tiles under trees and rocks that reach out of it, so route, poles and
placements stay where robots work. Lay a new roboport first and read again to widen it.

When the surface file names `power grid X,Y`, `--entities` also records that grid: the pole
nearest X,Y (within 1.5 tiles), its electric network id, every pole on that network and the
network's stats over the last minute (power made and used per entity, and the rated capacity of
its generators, solar at noon). `read_terrain` prints it, `cover_power` wires to it and
`floorplan` judges `NO_POWER` and `power-short` against it. A read that finds no pole there says
so. Read again after the grid has grown: the stats are the read's, not live.

## Placements

Chapter 14. A placement is one paste: which module (or file) stands where, in
`out\placements\<surface>.json`, one record per paste (id, module and instance, artifact
`store:<key>` or `rows:<sha>`, origin, rotation, area, tick, source `build | alone | paste |
register`); a rebuild of the same id replaces its record. A placement id brings its surface: `fk
look ID`, `fk diff ID`, `fk adopt ID` and `fk capture --from ID` read the surface the placement
stands on; for an area on another surface give `--surface S`. A value that starts with a minus
sign goes with `=`: `--from=-300,-300,-101,-101`, `--at=-300,-300`.

**Foreign things hold their tiles.** A paste goes only onto tiles it can explain. A world
entity on a design entity's tiles that the toolkit did not paste there (built by hand, by another
paste, by an older toolkit) is `foreign`: the diff names it and its owner (`placement <id>`, `hand
edit by <player>`, `unknown`), the apply holds that row and pastes the rest, and a `foreign` line
gives the area and the two ways out:

- `fk adopt AREA --write`: it becomes source. A foreign machine of the row's group and size (a
  hand-built assembling-machine-1 under a designed -2) is written into the instance's line as its
  building (`machine=assembling-machine-1`), so the next build mates it and lays nothing there;
  settings changed in the world become `set` lines. Without `--write` it prints the change.
- `fk own AREA`: it becomes the toolkit's. Nothing is written into the source; the next build
  decides it as it does its own: an identical row mates, the same group is upgraded, another size
  is replaced, and what the design doesn't have is taken up.

`fk apply --over-foreign` (and `fk paste --over-foreign`) does the `fk own` for one paste. Mating
is not foreign (same name, position and direction: `ok`); inside another placement's area what
the design does not match is `placed`.

`fk paste` runs on the same engine as a build: what stands is diffed, kept, upgraded, turned or
written in place, foreign things hold their tiles, and its rows are the toolkit's under
`paste/<id>`. A paste again at the same origin is the rebuild of that placement: it places
nothing and writes nothing when nothing changed, and takes up only the rows of its own that the
file dropped.

## Saving, loading and starting over: `fk map`

`fk map save NAME` saves the live map (the game goes on); `fk map saves` lists the run's start,
the map the server runs and your saves; `fk map load NAME` saves the map as it stands first
(`before-load-STAMP`), then restarts the server on NAME; `fk map restart` is load start, set up as
the kickoff set it up; `fk map pause | resume`. A load restarts the server (about half a minute).
Your designs in `game\` stay as they are.

## The speedrun planner: `fk sim`

A second game of your own map on this machine: same seed, same first tick, yours to try a plan in,
as fast as the machine allows, never the live game. `fk sim fetch [--live now]` (your map as it stood
after the kickoff, or now), `start [NAME] | stop | status`, `kickoff`, `speed 100`, `run 3600 |
run 90s | until 1h5m`, `save NAME | load NAME | saves`, `place FILE @X,Y` (built at once and free; a `.fkp`, a
blueprint string or `{"bp": ...}`), `paste FILE @X,Y [as NAME] [on SURFACE] [over] [settings-only | keep-settings]` (ghosts for the robots; `over` also pastes over what another placement has on the tiles, where a row is held without it; `settings-only` writes only settings on what stands, and `keep-settings` writes none on NAME's rows that stand, see "Settings-only pastes" below; `on SURFACE` pastes on another surface than nauvis, `place` too, see "A space platform" below), `remove
AREA | decon AREA`, `play plan.sim` (a plan, below), `game CMD ARGS...` (any game command on the planner: `fk sim
game tech oil-processing`, `fk sim game lab mall`, `fk sim game lab mall --measure 60`, `fk sim
game lua --file q.lua`, and `alone`, `standin`, `measure`, `research`, `recipes`, `stock`, `look`,
`request`, `robots`, `stats` the same way; it prints what the command prints and ends with its exit
code. A relative `--file` is read from `game\`, as a plan's `game lua --file` reads it, else
from the folder you stand in. While a play runs, the commands that only read go through (`tech`,
`recipes`, `stock`, `stats`, `look`, `robots`, `measure`, `research` with no name, `lab NAME
--measure S`, ...) and so does `lua`, with a line saying that the play's checkpoints do not know
what a chunk changes; a command that changes the game (`research NAME`, `lab NAME`, `standin`,
`request`, ...) waits, as `paste` does. Without the `fk` wrapper it is `python -m fkcore sim game
game CMD ARGS...`: the first `game` is the game folder). In a planned run, whose game is the
planner, every `fk` game command (`fk stock`, `fk lua`, `fk look`, `fk research`, ...) runs on
the planner as `fk sim game` runs it, so one that changes the game (`fk paste`, `fk research
NAME`, `fk apply`) waits while a play runs. A `.fkp` is in its design's own tiles, so `world.fkp` goes in at the world
plot's corner. A planner `place` or `paste` runs on the paste engine, as `fk paste` does: what
stands is kept, another tier upgraded, settings written in place, and a file pasted again under
the same name (`as NAME`, else the file's name) orders out what it no longer has, so a plan can
paste each stage of one design as `paste base-s4.fkp @0,0 as base`. The planner adds nothing to a
file (poles, fixes) and checks nothing: what it reports is what the game did.

**A plan** (`fk sim play plan.sim [--fresh]`) is a file of statements, and **every statement
starts when the play does**: nothing waits on the line above it. The only order is what the plan
writes, with two kinds of block. In `[ a b c ]` each item starts once the item before it is done;
in `( a b c )` the items start together, and the block is done once all of them are. Blocks nest,
and the file itself is one `( )`. A comma that ends a word is a newline (`@0,0` and areas keep
theirs), so `[ at +3m, paste s2.fkp @0,0 as base ]` is one line. The statements:

- `from SAVE`, first: the save state it plays from (else the game as it stands);
- `end 8h` or `end +2h`: where the play ends, a game time or that long after it starts (`12000`
  ticks, `3m20s`, `1h5m`, `90s`); with no end line the play ends once every statement is done;
- an action: `paste`, `place`, `remove`, `decon`, `game research ...`, `save NAME`, `speed 100`,
  `stop "REASON"`, `warn "TEXT"`. It acts as soon as it starts, and is then done. A planner
  starts at speed 1000, as fast as the machine allows, until a `speed` line sets another
  (`speed 1` is real time);
- a trigger, `on NAME [repeat TIME] when COND do ACTION [; ACTION]` (below): it acts the first
  time its condition holds once it has started, and is then done (with `repeat` it goes on);
- a wait: `when COND` is done once the condition holds; `at 46m` once the game is at that time
  (at once if the game is already past it), `at +3m` 3 game minutes after it starts. A wait does
  nothing else, so a wait that nothing waits on (one that is not followed by something in a `[ ]`
  block) is refused, with the line to write instead.

```
from start
end 2h
speed 100
paste boot.fkp @0,0 as boot
on research when time>=0s do game research automation
[ when built:boot>=100%
  ( paste smelt.fkp @40,0 as smelt
    paste mall.fkp @0,40 as mall )
  when ghosts<=0
  paste s2.fkp @0,0 as boot ]
```

The boot, the speed and the research go at the first look; smelt and mall wait for the boot to be
built and go together; `s2` waits for both to be built. "Done" is "has acted": a paste is done
when it is pasted, so a stage that should wait for robots says so (`when built:NAME>=100%`, `when
ghosts<=0`). A trigger inside a `[ ]` block starts with the item before it done and then still
waits on its own condition. The game is looked at every 10 game seconds while a started statement
waits on a condition, and at each `at` time; when nothing waits, time runs straight on. At a look
the statements that have started are read in the file's order until none more is done, so what
one look does (a paste, a fired trigger, a block's item done) starts what waits on it in the same
look, and the game is read again after an action. The line of a wait that is done says when:
`sim: when ghosts<=0: holds, 0h03m10s after it started; ghosts 0`. The forms of an earlier plan
are refused with the line to write: `run 600` (`at +600` in a `[ ]` block), `when ... by 46m` (the
deadline goes in the condition: `when ghosts<=30 or time>=46m`), and an `at` or `when` that holds
nothing. A condition's tests: `ghosts<=N` (your ghosts on the surface), `ITEM>=N` or `ITEM<=N`
(the item in the logistic networks' stock), `made:ITEM>=N` (made in the last game minute:
`made:iron-plate>=750` is "the new iron row is on") and `researched:TECH`, and those below. On a
server started `--spectate`, a `--fresh` play runs through for the person watching: the game is
not stopped at the minutes or at the looks, and no checkpoints are saved.
**Triggers:** `on NAME [repeat TIME] when COND do ACTION [; ACTION]` is a trigger: once
it has started (at the play's start, or in a `[ ]` block once the item before it is done), its
condition is read at every look and the first time it holds its actions run (`place`, `paste`, `remove`, `decon`, `game`, `save`, `speed`, and `stop` and `warn`, below); `repeat 5m`
arms it again 5 game minutes after each firing. Triggers never wait on each other or on the
plan's other lines but where a `[ ]` block puts them after something, or a condition reads
`fired:NAME`. Conditions (in `on` and `when` lines) join tests with `and`, `or`, `not` and parentheses.
Besides the tests above: `total:ITEM>=N` (made in all), `cbots_active<=N` (and `cbots_idle`,
`cbots`, `lbots_active`, `lbots_idle`, `lbots`: robots in the logistic networks, out or docked),
`finished@X,Y>=N` (the crafting machine there: its products finished), `time>=2h`,
`built:NAME>=90%` (the share of placement NAME's rows built), `stocked:NAME>=100%` (the share of
what its unbuilt rows need that the network holds) and `fired:NAME` (`fired:NAME+TIME`, below); each takes `<`, `>`, `<=` or
`>=`. `free:ITEM>=N` is the stock `ITEM>=N` reads less what is still owed out of it: one placing
item for each of your ghosts on the surface, and the modules and other items your ghosts and
item-request proxies ask for, from any placement (`ITEM>=N` counts stock those ghosts are about to
take). Triggers that hold at the same look fire in the file's order, and a later one's `free:` test
reads the ghosts the earlier one just pasted as owed, so two pieces gated on `free:` never claim
the same stock; the line says it: `free:assembling-machine-1 1 (stock 3, owed 2)`.
The same look holds for `fired:NAME`: a trigger reads NAME as fired in the look NAME fired in, so both act at the same tick (`on sw_req when ...` then `on sw when
fired:sw_req` switch together, with no game time between them). For a gap, `fired:NAME+TIME`
holds once at least TIME of game time has passed since NAME first fired (`fired:sw_req+10s`,
`fired:boot+1m`; times as `at` takes them). Looks are 10 game seconds apart, so `+10s` acts at the
next look and `+15s` at the look after; its line reads `sw_req fired 10s ago`.
**Asserts:** two actions only a trigger has. `stop "REASON"` ends the play in the look
the trigger fires in: `on assert_boot when time>=10m and not fired:boot_built do stop "boot not
built by 0:10"` prints `sim: stopped by assert_boot: boot not built by 0:10 (at 0h10m)`, and the
game is left as `fk sim stop` leaves it (paused at that tick, the planner up); the actions after
it and the statements after it in the file don't run in that look. The never-fired lines still
follow, `sim\play.json` keeps `"stop": {"by": "trigger", "trigger", "line", "reason", "tick"}`
(`{"by": "fk sim stop"}` for yours), and `fk sim read` ends with `play: stopped p.sim at tick
36000 (0h10m) by trigger assert_boot (line 4): boot not built by 0:10`. `warn "TEXT"` prints
`sim: WARNING from NAME: TEXT (at 0h10m)` and plays on (with `repeat`, every time it fires).
The text runs to the next `;`; its quotes are optional.
A trigger's line says what the game read: `sim: on b fires: cbots_idle>=1 and
total:iron-plate>=1; cbots_idle 50, iron-plate 57947 made in all`, and the play ends with which
statements were never done. However the play ends (its end, `fk sim stop`, an error), each
statement never done gets a line: a trigger or a wait with its last look, the tests that held it first, each with what the
game read: `sim: on head never fired; at 1h00m it waited on: assembling-machine-1>=3 (2),
free:fast-inserter>=4 (1: stock 5, owed 4); held: fired:burners (true)` (an `or` names each of
its parts, `not X` names X as it read; a wait reads `sim: line 7 never done: when ghosts<=0; at
1h00m it waited on: ghosts<=0 (4)`, and what never started names what it waited for: `sim: line
8 never done: paste s2.fkp @0,0 as boot; it never started: it waits on line 7`); `fk sim read` prints these lines again after the play has
ended, from `unfired` in `sim\play.json`.
**Settings-only pastes: switches as triggers.** A cumulative stage paste can't fire out of
order: an earlier stage's file pasted after a later one orders the later rows out. A switch that
only changes makers' recipes, requests and caps (a boot maker from red to green science once
logistic science is researched) can be a trigger of its own instead, behind no stage's gates:
`on g1 when researched:logistic-science-pack do paste st/g1.fkp @0,0 as base settings-only`
(`fk sim paste FILE @X,Y as base settings-only` too). For each row of the file whose entity (or
its ghost) stands on the row's position under the row's name, facing its way, pasted by `base`,
it writes what a paste writes in place: the recipe, requests and their limit, the logistic and
`if` conditions, filters and `cb.`/`bp.` settings; the file's circuit wires between rows that
stand are added where missing (none cut, no copper). It places no ghost, orders nothing out,
re-lays, upgrades or turns nothing, and leaves rows of other placements and of `base` that the
file lacks alone. One line says what it did: `sim: paste g1.fkp as base settings-only: 3 settings
written (boot2/m0 recipe automation-science-pack -> logistic-science-pack, ...), 1 rows not
standing (skipped: boot3/m0)`; a row that does not stand is named, never placed. `base`'s records
keep every row (the written ones with their new settings), so the next cumulative paste of `base`
diffs against what stands; a plain paste of a stage file without the switch writes the old
settings back. The file is any `.fkp` holding just those rows at their places in the base's own
keys, the full rows as the stage file has them: `fk cut world.fkp boot2.m0,boot2.rq --to
plan/st/g1.fkp` writes one (paths from `game\`), and in a build script `stage.settings_of(layout,
["boot2.m0", "boot2.rq"])` cuts them (and the wires between them) out of a layout, for
`fkp.save(got, path, b.cat)`. A switch file that is the whole design with one maker changed
writes every maker in it back to the file's settings, undoing the switches before it. As with any recipe swap in place, the makers' input hands are left
as they stand. **keep-settings:** the base chain pastes its stages `paste st/s3.fkp @0,0
as base keep-settings`, and switches happen only by settings-only triggers. A keep-settings paste
is a paste as any other (new rows placed with their file's settings, what the file lacks ordered
out, other tiers upgraded, turned rows re-laid, wires laid), but `base`'s rows that stand as the
file has them (the same entity on the same position, facing the same way, built or a ghost) keep
the settings that stand, whatever the file says: so a stage file pasted before the research
doesn't switch a maker early, and one pasted after the trigger doesn't switch it back. One line
names the rows where the file differs: `keep-settings: 1 standing row's settings left as they
stand (boot2/m0 recipe logistic-science-pack, file has automation-science-pack)`. It goes in a plan's
paste, a trigger and `fk sim paste`; with `over` too, where what another placement had is taken
and gets the file's settings; never with settings-only.
A step pasted on the unfinished step before it competes with it for the same robots and stock, and
robots do not build the oldest ghosts first; `[ when ghosts<=0, paste ... ]` pastes it when the
last one is down, whatever minute that turns out to be. Game time is ticks (60 a second) or carries
its units: `h`, `m`, `s`, as in `1h5m`, `3m20s`, `90s`, `1.5m`. A colon time such as `at 3:20`
reads two ways (3 h 20 min, or 3 min 20 s), so the play refuses it before it runs anything and
names both ticks. Before its first look a play says where the plan ends: the end line's tick, that
time, and the wall time its ticks take at the ticks per second measured at its speed before (or
that none is measured yet), or that it ends once every statement is done. While time runs it prints one line a game minute, `8h37m tick
1864800 made[fe=452 cu=138 ...] ghosts=1(passive-provider-chest=1) cbots=0/50 lbots=0/50
research=low-density-structure 51% techs=51` (made that minute, ghosts by kind, robots busy/all,
research), and one line an action, `[  5]  0h01m30s tick     5400  sim: paste ...` (a paste's
line with its `bill[...]`, `short[...]` and `material:` lines under it, "Stock and material"), also into
`plan.log`, with each minute's raw numbers (in ticks) in `plan.jsonl`. **A play runs on its own:**
`fk sim play` starts it in a process of its own beside the planner and returns within 30 s of
wall time (`--wait S` for another bound, `--to-end` to stay to its end) with the lines so far
and one status line: finished, or still playing at tick X of Y. `fk sim read` prints the lines
since the last read (it too waits up to 30 s, `--wait 0` returns at once; `--all` prints the
whole play; `--until 1h40m` holds until the play reaches that game time or ends, `+10m` from
where it is; `--grep "game capital"` prints only the lines it finds; `--stop` with `--until`
ends the play there; `--table red,green,research,ghosts,cbots` prints the minute lines as one
table, a column a field: `research`, `ghosts`, `ghosts:KIND`, `cbots`, `lbots`, `techs`, or what the
minute made of an item by its short name, `--every 5m` a row every 5 game minutes), `fk sim status` says whether a play runs, on which script and at which tick, and
`fk sim stop` ends it at once and leaves the planner up and paused where it stopped (a second
`fk sim stop` stops the planner). A runner that is gone, or a game whose tick has not moved for
a minute, is said on the next read or status. While a play runs, the commands that change or move
the game (`play`, `run`, `paste`, `save`, `load`, ...) wait: they say so and do nothing. `run` and
`until` are plans of one end line (`end +N`, `end T`; `sim\run.log`), with the same 30 s bound.
A play from a `from` line saves a checkpoint after a look in which a statement was done (at most
one a game minute, and one at its end): save state `play-` and 12 hex of the plan as far as it
had started (each started statement's place and words, and the files of those that had acted).
A rerun loads the newest checkpoint that still matches, prints the lines it printed before, and
plays on from there: edit a stage file, or a block that had not started, and it replays from the
last checkpoint before that paste or that block; the end line is not in the key, so a later end
plays on from the old end. `--fresh` plays from the top. A save keeps the paste records beside it, so a paste
after a load diffs against that game. A `paste` or `place` of a build's layout (a `.fkp` with
that build's `out\` beside it) writes the force's hand sizes at that tick into the build's
`out\force.json`, so the stage's next build counts its inserters at the research it is pasted
into (capacity research: fewer hands, bulk ones where they carry more). The planner's files are
in `sim\` of your run folder.
**A space platform.** A layout with a `space-platform-hub` in it is a platform: the hub is
`Chest<plain, hold, chest=space-platform-hub>`, nets fill it and drain it, and every machine
stands a tile off it. The build lays it no poles (a platform is one grid; solar panels are
`Entity<name=solar-panel>`), and `report_checks` has a `platform` line: the foundation it needs
(a tile under every entity; the hub's own tiles and one row round them stand from the starter
pack), with a collector's front row and three rows beyond kept empty space and every enclosed
empty tile filled, since a platform lays no tile that closes a hole in. A platform lays only
foundation that touches what stands, so an entity whose foundation is joined to the hub's by no
tile is `platform-island` (`!! PLATFORM ISLAND` at the top of the report: it would stay a ghost
for good), and foundation in a collector's mouth is `platform-mouth`. `fk sim GAME paste
plat.fkp @X,Y as plat on platform-1` pastes it on the platform's surface: the layout's hub goes
on the platform's own (a wrong `@X,Y` is refused with the right one), the foundation goes down
first as tile ghosts, the same check lines are printed before the paste's line, and the platform
builds tiles and entities from its hub. A piece with no hub pasted `on` a platform's surface gets
its foundation the same way, judged against what stands there. In a plan the line is the
same: `paste plat.fkp @-24,-24 as plat on platform-1`. A play's `when` tests and minute lines
still read nauvis.
**Explore mode** (`fk sim
explore on [--budget 36000] [--minutes M]`) hands the planning to the planner in short rounds, each
with a manifest of items to make; `status`, `next`, `off`, `archive`, `best --to plan.sim`,
`reset`.

### Plays on the Linux host

`fk sim` also runs on the Linux game host (computah-ct, Factorio 2.1.27 headless at
`/home/computah/factorio/2.1.27`), so a second play can run there beside the laptop's. A play needs
no routing (the Windows-only `fkroute` is not loaded), only a copy of the run folder's parts:

- `game\` and `data\`, the plans and the stage files they paste (`plan\`, `plan\st`), and
  `sim\portal-mods.txt`;
- `sim\write\saves\start.zip` (and any save state a plan starts `from`), not the rest of
  `sim\write\saves`, which is history;
- the portal mods `portal-mods.txt` names (`robot_attrition_0.7.0.zip`): put them in a folder on
  the same filesystem as the copy (a portal mod is hard-linked, never copied) and name it with
  `FK_PORTAL_MODS`. Without it the sim reads `~/.factorio/mods`.

Owned by `computah`, run as `computah`, with the toolkit deployed beside the others
(`/home/computah/factorio/fk-v5-<sha>`):

```
cd /home/computah/fk-sim-test/exp10/game
export PYTHONPATH=/home/computah/factorio/fk-v5-<sha>
export FK_LAPTOP_FACTORIO=/home/computah/factorio/2.1.27/bin/x64/factorio
export FK_PORTAL_MODS=/home/computah/fk-sim-test/portal-mods
python3 -m fkcore sim . start
python3 -m fkcore sim . play ../plan/p5.sim --fresh
python3 -m fkcore sim . read --until 10m
python3 -m fkcore sim . stop
```

`FK_LAPTOP_FACTORIO` names the binary (the default is the laptop's Steam `factorio.exe`). The host
runs the live servers, so on Linux the planner's server and a play's runner start in a session of
their own at nice 19 (`FK_SIM_NICE`, 0 for the caller's own niceness): they take the CPU the live
servers leave, and closing the ssh session leaves them running. One play at a time there keeps it
that way: 8 cores, about 6 of them busy with the live servers. Measured 12-09 on exp10's first
stage: 1x ran 7200 ticks in 120 s, and speed 1000 ran 7200 early ticks in 5.4 s (the laptop: 2.4 s).
The host's Factorio is the same build as the laptop's (2.1.27, build 88162), and that is what makes
a play there the same game, plate for plate: the same script from the same save gave the same
minute lines, entities, ghosts and stock on both. A save from another build loads, but it is
not the same game.

## Planning ahead: `fk stage`

`fk stage` keeps a plan of stages in git beside `game\` (`.stage\`, folders `stages\N`): `main` is
what is built, the plan one commit per stage on top of it, each commit's message the stage's spec.
`fk stage list` (the stages, each one's plates per minute and state, and the horizon: the planned
base against the built one); `insert "oil plant" --goal "..." --needs "..." --rates "plastic-bar
30/min" --test "..."` (`--after K`, `--first`); `edit N`; `check N [--render [AREA]]` (stage N
built in `stages\N` through report_checks); `next [--apply]`; `done [N]`; `rebase [-m "why"]`;
`drop N`; `reorder N --after K`. A stage folder is a scratch copy of the whole game folder. When
main moves the plan replays stage by stage, and a conflict comes back with markers. A plan 1.5 to
2 times the built base stays about the same span of play ahead.

## What `fk look` says

Every designed entity in the area gets a verdict: `ok`; `ghost` (robots on their way); `ghost
SHORT` (the network holds none of the item); `ghost needs-research` (`fk tech ITEM` says which);
`not-placed`; `dnp` (a built thing on a DNP piece is `unowned`: the apply takes it up); `other-entity`; `settings-changed` (`re-laid` for a belt,
underground, splitter, inserter, pipe-to-ground, pump or drill standing turned: the next build
lays it again); `UNPAIRED` (an underground with no partner); `other-item` (a belt or pipe holds an
item its net doesn't; `fk fresh AREA` takes those up). Anything the design doesn't explain is
`claimed`, `marked` (placed by hand, listed under "changes here" with who placed it), `placed`
(inside another placement) or `unowned` (the next build removes it).

`--zoom N` draws N tiles in one cell (1, 2, 4, 8, 16 or 32; chapter 8 shows zoom 4); from zoom 8 up
each plot is its outline with its name and machine count, counts per cell, no verdicts.
`--layers NAME,...` (or `all`) adds a panel per layer, design | live: `robots` (logistic areas,
`!` a ghost outside every construction area), `power` (`X` a machine with no power, `~` low),
`defense` (turret ranges, `T` a turret, `0` one with no ammo, `@` a nest), `pollution`, `pipes`
(each pipeline in its own letter), `recipes` (each machine's recipe tag and status: `*` working,
`n` no ingredients, `f` output full, `P` no power), `tags` (your plots and instances). `--image`
writes a PNG instead (`out/look-X0_Y0_X1_Y1-zN.png`).

`fk walk X,Y` walks a machine's belts: each net in and out, how full each lane is, the machines
that feed it and take from it and their state, as deep as `--up` and `--down` say, marking where
the flow stops; the first starved machine upstream whose own inputs are fine is the place to
look. `fk walk X,Y --frame X0,Y0,X1,Y1` checks a module frame before you draw it: every belt that
crosses the edge as a ready `port` line, and "sealable as drawn" when only belts cross.

## Footprints

A **footprint** is a set of map tiles: where something stands, or where something may go. It is
in map coordinates, the ones `fk look` uses, and `fk fp` makes, draws and saves one. One
expression names it everywhere a footprint is taken: atoms joined by `+` (both), `-` (minus) and
`&` (where they meet), each with spaces round it; `atom^N` grows an atom by N tiles (`^-N`
shrinks it), and brackets group: `"(net:coal + net:iron)^1 - water"`. `*` in a name matches
anything (`net:mall/*`).

| atom | tiles |
|---|---|
| `net:NET` | every belt, pipe, underground, splitter and inserter of the net |
| `inst:PATH` | every entity of the instance, at any depth (`inst:core/lab3`) |
| `entity:NAME[,NAME]` | every designed entity of those names (`entity:beacon`) |
| `plot:FACTORY` | the plot's box |
| `frame:PATH`, `hull:PATH`, `claim:PATH`, `territory:PATH` | a module's frame as the router keeps out of it, and its sources (chapter 6) |
| `design` | every designed entity |
| `water`, `cliffs`, `blocked`, `standing`, `ore[:NAME]`, `patch:NAME#k` | the terrain file's ground (`standing`: what `read-terrain --entities` read) |
| `free` | `--area` (else every plot) minus `design` minus `blocked` |
| `live[:NAME,...]` | what stands in the game in `--area` (read on the host) |
| `box:X0,Y0,X1,Y1`, `tiles:X,Y;X,Y` | a rectangle; single tiles |
| `NAME` | a saved footprint, `footprints\NAME.fp.json` |

`fk fp EXPR` prints one line (tiles, box, pieces) and the tiles as text: `#` a full cell, `+` part
of one, `.` none, `--zoom N` tiles a cell (default: what fits 160x100). `--and EXPR` draws up to six
together, each its own digit, `*` where they meet. `--image` also writes a PNG
(`out\fp-NAME.png`): the footprints in colour over the design in grey (`--over terrain` draws
water, ore and cliffs under them, `both`, `none`). An atom that matches nothing says so.

`--save NAME` writes `footprints\NAME.fp.json`: `runs` (`[y, x0, x1]`, x1 not included) and,
when it is at most 120 tiles each way, `art` (rows of `#`, from the box's top-left) so the file
shows its shape, and `made`, the expression (`fk fp --remake NAME` evaluates it again after the
design moved). A file you write by hand can instead hold `boxes` (`[[x0, y0, x1, y1], ...]`, each its first and last cells),
`tiles`, `shape` (a polygon, as a module's) or `art` with `at: [x, y]`.

**Routing with one.** In the build script's route call: `avoid="FP"` keeps the nets laid off
its tiles; `within="FP"` lets them stand only on its tiles and within 2 tiles of their own ends
(room for a hand and the belt beside it). A tunnel may still pass under tiles outside it, as it
passes under anything. `for_nets=["NET", ...]` says which nets. A
net's own ends are never kept off. Belts, pipes and the nets inside a sealed module all take it;
a sealed module's stored route is keyed on the footprint too, so it is laid again under a new one
and never taken from the store under the wrong one. The route line says how many tiles each
footprint holds and which nets it is for.

**In the design.** Written in the source, a footprint is part of the plan and every build keeps
to it (a route already laid across one is routed again, `stale ... its route stands on N kept-out
tiles`):

- `net NAME: a -> b within "FP"` (or `avoid "FP"`) on a net line: that net's route, and the nets
  it becomes (a split's, a `net each`'s cells, a chain's segments);
- `keep-out "FP"` at the top of a factory's file: nothing the build lays (belts, pipes, poles,
  roboports, combinators) stands on it in that factory;
- `keep-out FP` in the surface file: the same for every factory, and a surface `claim NAME box
  X0,Y0 X1,Y1` is kept clear the same way.

A footprint in the source never says `live` (a build reads no world): `fk fp ... --save NAME` on
the host, then name it. The route step's report lists each keep-out (`keep-out water^2 (surface
file:12): 940 tiles, 312 in main's frame`, `claim road (24,29 32,34): kept clear (a road)`).

**Laying out with one.** `fk layout FILE [MODULE] --avoid FP` places no instance (and no frame,
for territories) on it; `--within FP` places them inside it only (the top level needs its plot).
A module's footprint is read under every placed instance of the module, as its ground is. The top
level's layout keeps off its plot's terrain too (water, cliffs, what the design doesn't own).

**Seeing one over the base.** `fk look AREA --fp FP` (again for more) draws each footprint as a
layer of its own: `~` where it covers free ground, `@` where something stands; with `--image` it
is a tint over the picture. `--layers frames` draws every module's frame and hull the same way.
`--layers terrain` is one panel: `~` water, `#` cliffs, and each resource by its own letter (`i`
iron, `c` copper, `k` coal, `s` stone, `u` uranium, `O` crude oil, `o` any other), `@` where
something stands on it, with a count of cells for each.

```
fk fp "box:400,-200,459,-181 - water" --save north-lane --image
#   game\nauvis.build.py: d = route(d, ..., within="north-lane", for_nets=["coal", "iron"])
fk route coal,iron                                   # the two laid again, inside the lane
fk fp "net:coal + net:iron" --and north-lane         # check: 1 and 2 meet as *, nothing else
```

## The checks

Checks are report lines, never errors: the build goes on and tells you, and `stop_on(d, ...)` in
the build script names the ones that stop it (and so hold the layout it would write). The capitals are the point: a loud one means something
will stop working. The chapters quote each where it first appears; this is the list.

**Loud:** `CLOG` (a mixed belt or chest an item can fill and stop; `limited "why"` or `split`,
chapter 9), `SHARED_SINK` (a chest on a net with machines: whoever stands first gets its fill),
`SUSHI_SINK` (a sushi net reaches a machine that doesn't take every item), `SUSHI_LIMIT` (a
`limit=` on a mixed belt's chest), `SPILL` (a net's route touches another net), `leak` (judge.txt: a
net's items reach another net's end, or a lane carries items the player did not put together,
chapter 4), `NO_POWER` (chapter 1), `no-source` / `power-short` / `switch-never` / `domain-overlap`
/ `copper` (chapter 10), `TILE_SHARED` (two pieces of one net on one tile), `UNREACHED` (diff:
ghosts no powered roboport's construction area reaches), `REACH` (`fk diff --stock`: the same
per item), `out-of-reach` (floorplan: the same offline, from the roboports
`read-terrain --entities` recorded), `power-fragile` (`cover_power(d, robust=...)` or `seed=`
could not be held), `wire-cap` (a pole past a copper wire cap; only in a pack whose game has one).

**What is where:** `no-feed` / `no-taker` (an input with no net; an output going nowhere),
`short-feed` (chapter 1), `cannot-carry` (a net names a machine with no endpoint for its items), `feed-rides-on` (chapter 9), `no-limit` (chapter 6), `no-rate` (chapter
2), `could-pair` (chapter 3), `no-match` (a `set` that matches nothing), `two-nets`, `port`,
`crosses-frame`, `overlap`, `flat` (a level that routes more than 60 nets, or searched more than
60 s: the hierarchy is missing there), `ports-touch` (two fluid ports of different fluids on
adjacent tiles of one side: the pipes join), `no-pole-spot` (an entity in a sealed cell that no
free tile inside the cell's frame can power from), `port-not-in-line` (a pair port `a | b` whose
straight stem inside the frame has something standing in it) (chapter 11), `CIRCUIT`, `cannot-filter`, `no-signal`, `no-wire`,
`wire-too-far`, `wires-share`, `gate-open`, `require-not-met`, `gate-auto`, `limited` (LANGUAGE.md,
"Circuits"), `taken-up` (the build takes up a lot and the robots need minutes; `fk merge` when a
factory moved), `rate-not-met` / `target-not-met`, `size` / `does-not-fit` (chapter 5),
`pipe-too-long` (a pipe segment past 320x320 tiles; a `Pump`), `ug-facing` (two undergrounds of
one tier on one line within reach whose tunnels face each other with nothing between: two
entrances pointing at each other, or two exits back to back. The game links them and turns the
one it builds second round, so neither tunnel is the one laid. Back to back with the tunnels
facing away is fine, and so is another tier), `ug-order` (the same with underground ends between
them: if the two are built first they link, and one stays turned round), `unreached` /
`unbalanced` / `one-lane` (a net's `reach` or `balance` not met: drivers whose items miss a
consumer, shares that differ, a consumer's belt that gets a driver's items on one lane only;
LANGUAGE.md, `net ... reach / balance:`), `balancer-spare` (a `Balancer` output with no consumer:
its belt fills and stops), and no `too-thin` (the routed rates are a prediction:
report_rates.txt's notes, and the `hands` report's `too thin` lines, say where a lane or inserter
runs full: `tier(d, "minimize", allow=["yellow", "red"])`, a second belt; `hands(d,
"minimize", allow=["inserter", "fast-inserter", "bulk-inserter"])`, room for a second hand, or hand-size research), `no-route` / `partly-connected`
/ `unused`, `no-destination` (a maker whose product reaches none of its sinks), `bootstrap` (chapter 9), `no-robots` (a logistic chest outside every logistic area, chapter 2),
`logistic-out-of-range` (a building with a `logistic=` condition outside every logistic area: it
never fires; `!! LOGISTIC OUT OF RANGE` in the step line, at the top of `report_checks`, and in
`fk lab` / `fk alone`), `platform-island` / `platform-mouth` (a space platform: foundation joined
to the hub's by no tile is never laid, and a collector's mouth must be empty space; "A space
platform" in the planner's chapter), `on-water-or-cliff` / `no-water` / `no-ore`, `mixed-patch` (an `@patch` row with no spot that
keeps every drill's mining area off a second resource: the drills that reach it, filtered to the
row's resource when the drill has a filter, left out when it has none; no drill of the game has
one, measured on 2.1.24, so they are left out: chapter 3), `by-hand` (diff: who changed what, where, and what
the paste does; `out\hand.txt` keeps every one), `foreign` (chapter 14; `mismatch` is the
same word), `stuck` (the lab: a mark nothing carries out), `re-laid`,
`short-stock` / `needs-research`, `over-stock` (`cover_robots` or `cover_power` laid more of an
item than the stock holds: against a stock read at tick 0, the kit, every built row of the layout
counts; against a later one, what is new against the committed layout; the build's stock lines say
it again as `short[...]`), `research-unknown` (no `out\avail.json`: hands laid at the kind their flow
needs, which nobody judged buildable), `malformed` (always stops), `no-terrain`.

`fk check FILE` prints the check lines, then `advice` lines about how the source is written
(`limited-why`, `row-cell`, `gate-auto`); only `fk check` prints advice. A refusal is not a check:
a design the language can't take stops `fk check`, `fk rates` and the build with one error line
naming the file, the line and the fix (`no-fluidbox`, a missing module parameter, an index past
the end of a list, `unknown template`).

## Reading the base

- `fk inspect [X0,Y0,X1,Y1 | X,Y] [--name A,B] [--type T,U] [--count] [--ghosts] [--limit N]`:
  what stands there as the game has it now, one line per entity: a crafter's recipe, state,
  input, output and how many it made; a belt's lanes; a hand's held item, pickup and drop; a
  chest's contents, a requester's requests, a storage chest's filter, what robots are bringing
  (`coming`); a pole's network; a drill's ore; fluids; a ghost and what its insert plan asks for.
  No area: the whole surface. `--count`: a census, one line per name and recipe or ore: how many, around where, and their states;
  `--ghosts`: the ghosts by name against the network's stock (`SHORT`). `--taps`: free spots for a
  hand and a chest beside each machine, chest or belt listed; `--carrying ITEM`: only belts with it
  on a lane (`fk inspect AREA --carrying coal --taps`: where to tap coal); `--room WxH AREA`:
  distinct free rectangles there, whether a roboport reaches all of each, and the nearest pole.
  Open fluid connections read `unconnected boxN input to X,Y`. Reads only.
- `fk stock`: what the base holds, per item: chests, roboports, your pack and the robots in the
  air (a robot in a chest is an item and does nothing).
- `fk capital [--area A]`: working capital, what the base owns in raw units, working against idle;
  `--park AREA --why TEXT` leaves an area out on purpose.
- `fk material --stock [--live] [--made]`: the network's stock in plates and what holds them, and
  the share of the plates made that went into belts, inserters, ... ("Stock and material").
- `fk stats`: the whole base in one report: research and its rate, capital, made and used a
  minute, power by domain, machines by state, the trend. `--items iron-plate,copper-plate
  [--window 10min] [--series 30] [--fluids]`: the production panel's numbers. The game's
  other graphs, with the same `--window` and `--series`: `--pollution` (emitted and absorbed per
  entity or tile, and the surface's pollution now), `--kills` (what the force killed and lost),
  `--built` (built and mined), `--power` (every electric network's id, poles, made and used; one
  network's graph per entity with `--network ID` or `--at X,Y`, a pole). `--surface S` reads
  another planet or a platform. `--history`: every 5
  game minutes a sample keeps what changed (items, power, research, machines working, short, full
  or unpowered); `--page` writes `game\out\stats\index.html`.
- `fk chart`, `fk alerts`, `fk research`, `fk tech NAME`, `fk recipes [--enabled]`, `fk request
  X,Y|KEY ITEM N` (robots bring N to a standing entity), `fk catalog learn NAME` (BUILDING.md).

## Programming the game yourself

Each `fk` command is Python sending Lua over RCON, readable in `.toolkit\fkcore\` (`link.py` holds
most Lua chunks; `alone.py`, `standin.py`, `sim.py`, `capture.py` their own). `fk lua "CODE"` runs
anything the game API can do that no command does yet, and your own scripts (Python or PowerShell
in `helpers\`) chain `fk` commands. The rules are the same either way (`FAIR-PLAY.md`): you build
by ghosts, and you may press any button a player could press. What you place outside the design
reads `marked` in `fk look`; `fk capture world AREA` keeps it for good as a Literal. The chunk
goes to the game as you wrote it (a 40 kB file works); a big answer is better written to a file on
the game host (`helpers.write_file`). The link refuses Lua that registers an event handler, a
command or an interface: that made every save unjoinable once. Try risky Lua on the planner first
(`fk sim game lua ...`).
