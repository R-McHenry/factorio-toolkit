# 4.0.39: the spider with no mod: a vanilla spidertron, no hands, and the keeper on fk's side (2026-11-29)

The user turned down a mod in the swarm's game, because every joining client has to sync it. The
user's design, relayed by marten:

- a full vanilla spidertron;
- its grid filled by script for the kit's one;
- no hands: its robots do all the moving;
- Lua placement from a landed pod only where nothing else can do it;
- the research keeper on fk's side.

**What changed:**

- **The mod is gone.** That is `fkcore/mods/fk-spider` and the sim's toolkit-mod list (sim.py is
  back to 4.0.35 but for its read rule and the keeper hook).
- **`fkcore/spider.lua`** holds the commands as vanilla Lua functions. Each `fk spider` command
  sends it, plus one call, as a console command (about 16 KB). Nothing is registered, and nothing is
  kept in `storage`.
- **Verbs:**
  - list, state, go (straight legs; no pathfinder without its event), stop;
  - request and trash;
  - clear (trees, rocks, fish, cliffs) and empty (landed pods ordered out, so its robots carry
    their contents into the trunk);
  - equip (the kit's equipment as grid ghosts that robots fill);
  - board, launch and drop;
  - deploy (a spidertron placed from a landed pod, with that pod's construction robots);
  - pods and grant.
- **Gone:** take, put and place (hands), install, landed, and go --path.
- **`board`** needs an empty trunk, because a spidertron item weighs 1000 kg, a whole rocket.
- **The kit step** grants a vanilla spidertron with a fission reactor and two personal roboports,
  and moves up to 10 construction robots out of the kit roboport's robot slots. Docked robots never
  answer a request: 2 of 20 came in 45 s from a network with 11,485.
- **`fkcore/research_keep.py`:** `sim\research-keep.json` and one game call at every game minute of
  a play (`sim._time`). `fk spider GAME research ...` sets it and tops up at once.
- **FAIR-PLAY "The spider"** now says: no hands, the robots move everything, and the Lua steps are
  named.

**Measured on a copy of the swarm's HEAD** (`juniper-coalline-158h`, no mod), as `agent\docs\SPIDER.md`
lists:

- grant with 10 robots taken from the kit roboport;
- walking and requests;
- trash, then board, then launch to swarm-1's hub, where it arrived with its grid;
- drop on Vulcanus 156 tiles from any roboport, then deploy with 20 robots, then empty (the pod's
  contents into the trunk);
- building a roboport, a pole and 3 panels from ghosts;
- equip filled by the base's robots;
- the keeper putting a queue cut to 1 back to 4 in the next play minute.

Test scaffolding: the second rocket's load was inserted into the hub, the platform was moved by
script, and the equipment for equip was put in a storage chest.

**What only a mod could do:**

- a cheaper recipe or other stats;
- the pathfinder;
- stepping out the moment a pod lands;
- the keeper acting in the tick a level ends.

**Tests:** test_spider, 14 pass. The swarm adopts it with this toolkit and no mod: `fk spider game
grant X,Y --label kit-spider --robots 10`, then `fk spider game research mining-productivity
steel-plate-productivity`.

# 4.0.38: the research keeper (2026-11-29)

The swarm's research queue kept running dry. An infinite technology leaves the queue when a level
finishes, and with 44 fast labs a 6-entry queue drained in about 10 game minutes. It happened 4
times in one day, and the labs stood idle each time. Marten asked for a keeper in fk's mod (research
by script is fair play there). The fk-spider mod (0.2.0) has two runtime-global settings:

- `fk-research-keep`: comma-separated technology names; a base name means its infinite stage.
  Blank means off.
- `fk-research-min`: N, from 1 to 7 (default 4).

On `on_research_finished`, `on_research_cancelled`, a change to either setting, and every 3600
ticks, the mod adds those technologies to the back of the queue while it holds fewer than N. It
picks the one the queue holds least first, and skips any that can't be added.
`fk spider GAME research [TECH ...] [--min N] [--off]` sets the settings and shows the queue.

Measured on the starter copy with 11 labs:

- keeper off: mining productivity level 3 finished and the queue went from 1 to 0;
- keeper on, `--min 3`: level 4 finished and the queue was back at 3 on the same read.

Setting `researched = true` by script finishes a level without taking it out of the queue, so it
can't stand in for labs in a test.

Tests: test_spider, 13 pass.

The swarm turns it on with `fk spider GAME research mining-productivity steel-plate-productivity`
once its game has mod 0.2.0, which needs a restart of the server with the new mod.

# 4.0.37: the spider costs 100 fish and 1000 wood more (2026-11-29)

Rory wanted the crafting cost to be high, so that building more spiders doesn't become the way to
play. The `fk-spider` recipe (mod 0.1.1) now also needs 100 raw fish and 1000 wood, on top of
40 steel, 10 engines, 30 green circuits and 10 batteries. The kit spider is still free. `fk spider clear`
now orders fish out too, so the spider's robots catch fish from water in reach the way they cut
trees. Measured on the starter copy: one marked fish came back as 5 raw fish in the trunk within
4 seconds, so 100 fish is 20 caught. There were 22 fish within 60 tiles of the test spot, and fish
don't come back. Tests: test_spider's 12 pass.

# 4.0.36: the robots' body: a small spider, the fk-spider mod and `fk spider` (2026-11-29)

The swarm (agents playing one 2.1 Space Age save through `fk`) kept hitting jobs that need a
body: the first roboport on a new planet from the pods, robots taken out of roboports for a ship's
hub, trees in front of poles. Each one became a scripted exception. The user wanted robots to play,
not humans, so there is still no player character. The body is a low-tier spidertron that is a
mobile roboport with free power of its own. It is free in the kit, can be crafted after robotics,
and rides a platform to another planet.

**The mod** (`fkcore/mods/fk-spider`, 0.1.0, Factorio 2.1, Space Age optional; it ships inside
`fkcore`, so every copy of the toolkit carries it):

- **The unit:** vanilla's spidertron body and legs. It has no guns, 1000 health, a 30-slot trunk
  and 10 trash slots, and walks on a void energy source (no fuel).
- **Equipment:** a locked 4x2 grid holding a personal roboport mk1 (10 robots, radius 15) and a
  750 kW generator with no burner. The mod puts both in on every kind of build.
- **Crafting:** recipe 40 steel, 10 engines, 30 green circuits, 10 batteries (about 385 plates).
  The `fk-spider` technology (after robotics, 100 x red, green and blue) unlocks it and gives
  vehicle logistics, which vanilla gives only with logistic-system.
- **Interface:** a remote interface takes one JSON string in and gives one out. Its handlers are
  the mod's own, in control.lua; nothing is registered over RCON.
- **No weapons:** it is a worker, and a weak gun would only invite fights it can't win. Defence
  stays with turrets.

**Up and down** (the least magical way found, measured): the spider travels as an item.

- `board` folds it, trunk and all, into a ready rocket's cargo. In 2.1 that is the silo's
  `rocket_silo_attached_cargo_unit`, 10 slots; `rocket_silo_rocket` has 0 slots once the rocket
  stands.
- `launch` presses the silo's button. In 2.1 a built platform is a `station` destination (its
  hub). `space_platform` is only for a platform still waiting for its starter pack, and the silo
  refuses it otherwise. `launch_rocket()` with no destination sent the cargo to orbit, and it was
  lost.
- `drop` sends a cargo pod from the hub to the ground below. This is the ground start from the
  pods, ruled fair on 2026-11-28.
- When a pod's container lands holding a spider item, the spider steps out
  (`on_cargo_pod_delivered_cargo`). A landing pad or chest needs `deploy`.

**`fk spider`** (`fkcore.spider`; `agent/docs/SPIDER.md`):

- verbs: list, state, go (with `--path` and `--wait`), stop, take, put, place, clear, request,
  trash, board, launch, drop, deploy, landed, grant and install;
- hands and placing: reach is 10 tiles, a character's. Placing uses the game's manual build
  check;
- `clear`: its robots take trees, rocks and cliffs within its construction radius. Cliffs need
  cliff explosives;
- reads (list, state, landed) go through while a play runs.

**The sim's mods:** `sim\toolkit-mods.txt` (written by `fk spider GAME install`, or env
`FK_TOOLKIT_MODS`) adds the toolkit's mods to a game folder's sim. With no pack, every bundled
mod stays on as the headless default does. A pack's mods get the spider too.

**The kit:** `fkcore.kickoff_setup` (`fk sim kickoff`, `setup_v1.py`) has a fourth step. In a
game with the mod, it builds the one free `kit-spider` at 14,4 east of the kit roboport, with an
empty trunk. It refuses a second one, and without the mod it says so.

**FAIR-PLAY.md** gets a short section, *The spider*. What it does with its own reach, cargo and
robots is fair. It is the only body: there is no player character.

**Measured** on a copy of the swarm's starter map (2.1.25 with Space Age, headless) and on its
lab:

- **Load:** the mod loads beside base, elevated-rails, quality, space-age and recycler.
- **Hands:** the kit spider took 10 robots out of the kit roboport and kit items from the chests.
  A chest 11 tiles off was refused.
- **Walking:** 8 tiles in a few seconds. `--path` covered 104 tiles in under 40 s.
- **Building:** its robots built 13 ghosts (assembler, inserter, chest, pole, provider, 8 belts)
  from its trunk, 100 tiles from any roboport. On the lab they built 8 ghosts.
- **Requests and trash:** with vehicle logistics, robots raised poles from 5 to 20 and inserters
  from 3 to 10, and took 12 belts away.
- **Crafting:** a second spider was crafted in an assembling machine 1. The test copy's power
  and ingredients were put in by script; the spider took the unit out by hand and placed it as
  `spider-2`.
- **Clearing:** it cleared 5 trees, and 18 wood came back to its trunk.
- **The ride:** `spider-2` took robots, a roboport and poles by hand, boarded a silo's rocket and
  was launched to platform `ride`'s hub. The platform was moved to Vulcanus by script on the test
  copy (it has no thrusters). `drop` brought the spider down at Vulcanus 0,0, where it stepped
  out. Its hands emptied the pod container, its robots cleared 9 lichen trees, and it placed the
  roboport and a pole.
- **Logistic robots** (marten, from the live landing: a silo's request never gets them, because
  roboports take every free robot first): the spider took 20 logistic robots out of the kit
  roboport by hand. They rode up with it and came down in the pod, and it put them into the
  roboport it placed on Vulcanus, whose network then counted 20.
- **Exploring:** a straight walk from Vulcanus 0,0 to 261,0 generated the ground round it, from
  81 to 100 chunks, and the new ground held 31 more geysers. `--path` refuses a goal on ground
  that isn't generated yet; its message now says to walk straight.
- **Charting** (marten's TOOLKIT-LIMITS #14): nothing is charted on a headless server with no
  player. `force.chart()` queues the request (`is_chunk_requested_for_charting` is true) and it
  is never processed. A bare vanilla 2.1.25 freeplay map, running freely and not stepped,
  charted 0 of 400 chunks in 2,900 ticks. So the stepped play is not the cause, and no toolkit
  fix is known. Untested: whether a player who joins starts it.

The test copy's silo, platform, power source and research were set up by script. Each is marked
in the test's Lua as a lab liberty.

**Tests:** `tests/test_spider.py` (12 tests) passes. Run module by module with a 4-minute cap, 193 of 206 modules pass (2,555 tests ran). The other 13 fail the same way on main at 39e7df4, before this release: test_cut_wires, drill_cells, lane_trace, learn, link, nauvis_terrain, m2m, plan, port_unpinned, ports, route_cost, routed, turned. test_layout hangs past 4 minutes on both, and that is what stalls `unittest discover`.

**Adopting it in a game folder** (the swarm):

1. upgrade the folder's `.toolkit\fkcore` to this release. The mod ships inside it, at
   `fkcore\mods\fk-spider`;
2. `./fk sim game game spider install`, then stop the game and start it from a save. The start
   line names `fk-spider` among the mods;
3. give the save its unit once, as a kit step: `./fk sim game game spider grant X,Y --label
   kit-spider`;
4. copy `docs\FAIR-PLAY.md`'s new section and `docs\SPIDER.md` into the folder's docs.

A client that joins needs the same mod in its own mods folder: it is not on the mod portal.
A save that has had the mod should keep it. Loaded without it, the spiders are gone.

# 4.0.35: belt or lane, reach or balance: the net modes, and a Balancer piece the router laid (2026-11-25)

Rory, on thick nets: "Maybe we can allow a special command to relax that constraint, enforce it,
or also enforce it with balance/equal distribution. Would be interesting to see if our router can
generate proper belt balancers too", and then: "another mode we might want is belt balanced or
belt connected vs lane balanced. inserters pull from both lanes so lane switching isnt normally
needed. but they do have priority to one side so people often have each lane go to each other."
The study is in `..\assessment-20261125\THICK-NETS.md` and its `balancers\` folder.

**The words** (`fkcore.lang`, after `width` and `lane`): `reach` / `balance`, each with `belt`
(the default) or `lane`. `any` with a mode is refused.

- `reach belt`: every driver reaches every consumer. A plain net asks this already; on a wide
  net (`width` above 2) it asks it instead of the ribbon's one belt each.
- `reach lane`: every driver's items on both lanes of every consumer's belt.
- `balance belt`: each driver's items reach every consumer in one share.
- `balance lane`: one share on each lane.

**The judge** (`fkcore.balance`, from `connect`): one unit of each driver's items is followed
through the lane graph, with every splitter halving each lane over its outputs (all of it to a
preferred output), side-loads onto the near lane, and loops followed until what goes round is
gone. A consumer's share is what passes the belt its inserter picks from, over the consumers that
draw from that stretch of belt (two furnaces on one belt share it). There are three new lines:

- `unreached`: a wide net's or a chain's driver whose items miss a consumer;
- `unbalanced`: shares that differ, with the lowest and highest consumer;
- `one-lane`: a lane mode where a driver's items reach one lane of a consumer's belt.

A plain net's own reach is judged as before. The router's repair rounds leave the modes out
(`connect(..., modes=False)`), and a build judges them once.

**The piece.** `bal = Balancer<belts=N> @(x, y, rot r)` is a Literal of a template in
`fkcore/data/balancers`, which `tools/make_balancers.py` lays with the router. Each template is
columns of splitters on pairs of belts, with a perfect shuffle between columns (the omega
network), and each wire is a 1->1 net the router routes with its own crossings. The tool keeps the
smallest pitch and gap that routes every wire with no check line, and only if the judge agrees.
Its words are `belts=2|4|8`, `mix` (a lane mixer on each output: a splitter whose two outputs
side-load one belt from opposite sides), `small` (log2 N columns: balanced, not
throughput-unlimited) and `tier=red|blue|turbo` (the yellow template renamed, cached in the temp
folder). In a chain, `net ore width 8 balance: drills -> bal -> furnaces` is:

- `ore`: the drills to `bal.i0 .. i3`, a ribbon;
- `ore@bal.o0 .. o3`: one net per output belt, the furnaces dealt out in order. One wide net's
  belts are one net, which the router may join, and a join after the piece undid its split: a
  4-belt piece on one wide net measured 1/4 and 1/2.

`balancer-spare` names an output with no consumer. Each output belt drives an even share of what
its inputs take (`_balancer_rates`, `route._driver_rate`), not a Literal belt end's unbounded
supply.

The templates (`python tools/make_balancers.py`, about 8 minutes, most of it the max-flow checks
of the 8-belt ones):

| template | columns | frame | splitters | ug ends | balanced | lane-balanced | throughput-unlimited |
|---|---|---|---|---|---|---|---|
| `belts=2` | 1 | 3x2 | 1 | 0 | yes | no | yes |
| `belts=2, mix` | 1 | 10x7 | 3 | 0 | yes | yes | yes |
| `belts=4, small` | 2 | 10x6 | 4 | 2 | yes | no | no (4 subset pairs short) |
| `belts=4` | 3 | 17x6 | 6 | 4 | yes | no | yes |
| `belts=4, mix, small` | 2 | 17x15 | 8 | 4 | yes | yes | no |
| `belts=4, mix` | 3 | 26x15 | 10 | 4 | yes | yes | yes |
| `belts=8, small` | 3 | 21x14 | 12 | 20 | yes | no | no (1268 pairs short) |
| `belts=8` | 5 | 39x14 | 20 | 40 | yes | no | yes |
| `belts=8, mix, small` | 3 | 32x31 | 20 | 20 | yes | yes | no |
| `belts=8, mix` | 5 | 50x31 | 28 | 40 | yes | yes | yes |

Two things the router needed. First, its wires are fenced between the first column's outputs and
the last column's inputs, and the tiles in front of every output are kept free: the first 4-belt
layout ran wires behind its own inputs. Second, the 8-belt pieces needed two free rows between
splitter pairs (pitch 4). At pitch 3, one wire into the last column stayed boxed in at every gap
from 2 to 12, whatever the route order or search limit. Of the layouts that route, the tool keeps
the smallest frame.

**In the game** (`tools/balancer_game.py`, a laptop server at speed 8; feeds filled beforehand,
two reads 6 s of real time, 48 s of game, apart, past the first items' trip):

Every template was built and measured:

| template | one input fed: share per output | one input lane fed (`mix`): per output lane | every input full, half the outputs shut: per open output | `small`: the judge's weakest pair, inputs 0-1 to outputs 0-1 (max-flow 15 of 30/s) |
|---|---|---|---|---|
| `belts=2` | 0.500, 0.500 | | 15.0/s | |
| `belts=2, mix` | 0.500, 0.500 | 0.250 each | 15.0/s | |
| `belts=4, small` | 0.250 x 4 | | 15.0/s | 15.0/s |
| `belts=4` | 0.250 x 4 | | 15.0/s | |
| `belts=4, mix, small` | 0.250-0.251 | 0.125 each | 15.0/s | 15.0/s |
| `belts=4, mix` | 0.250-0.251 | 0.125-0.127 | 15.0/s | |
| `belts=8, small` | 0.125-0.127 | | 15.0/s | 15.0/s |
| `belts=8` | 0.125 x 8 | | 15.0/s | |
| `belts=8, mix, small` | 0.125 x 8 | 22 / 23 of 45 a lane | 15.0/s | **10.1/s** |
| `belts=8, mix` | 0.124-0.126 | 22 / 23 of 45 a lane | 15.0/s | |

The split and the throughput claims hold everywhere. The one gap is `belts=8, mix, small` on its
weakest pair: 10.1/s where max-flow allows 15. Max-flow is an upper bound, and the game's
splitters did not reach it there. A piece that is not throughput-unlimited can run below its
max-flow when outputs back up. The lane counts of 22 and 23 are 45 items split by a whole item.

**Tests:** `tests.test_balance` (14): the words, the judge on hand-laid belts (a splitter, the
mixer, a loop back), every template balanced (and throughput-unlimited or not, by max-flow, up to
4 belts), the tier rename, and chests through a piece routed with no check line. A ribbon alone
gives `unreached` and `unbalanced`; `balance lane` without `mix` gives `one-lane`, and with it
none. The game check is `python tools/balancer_game.py b4.txt ...` (a laptop server, about 25 s a
template). The whole suite (4 h, one process): 2,566 tests, 18 failing and 1 error outside
test_balance (its one failure was the templates before they were laid again; alone it passes).
18 of them, the error included, fail on main at 4.0.34 too. The 19th,
`test_fluid_standing.test_a_literal_s_pipes_group_as_the_game_joins_them`, passes alone on the
branch: it failed only in the long run.

**Not done:** the router doesn't place a piece itself; the player places it with `@(x, y)`. Only
N in N out of 2, 4 or 8 belts are offered. k to m belts would need spare outputs looped back
(the judge follows loops already).

# 4.0.34: undergrounds that face each other: the game's pairing, measured (2026-11-25)

Rory: "if two underground belts are facing each other then they will link, so they cant both be
facing opposite directions. Its a very rare case but I think the agents hit it a few times. it
does come up when trying to build lane balancers or lane splitter things." The judge
(`connect._pair_undergrounds`, v4's rule) let an entrance look past any end of its tier that faced
the other way, and the router's guard (`route._ug_spans`) worked out tunnels the same way.

**The game's rule** (2.0.77, `tools/ug_facing.py`: 16 cases, each built four ways on a laptop
server: created in the listed order, in reverse, outer ends first, and pasted as a blueprint;
16 of 16 agree with the judge):

- Each end looks along its tunnel side, ahead of an entrance and behind an exit, up to its
  reach. The first end of the same name on that axis decides: one whose tunnel faces back links,
  and anything else stops it. Ends at right angles and other tiers are passed, as before.
- Two entrances that link (pointing at each other), or two exits (back to back, tunnels toward
  each other), become a pair because the game turns round the one it builds second. In a
  blueprint paste the revive order decides which one, so the flow can come out reversed. Back to
  back with the tunnels facing away links nothing.
- An end that is turned stays turned. Two such ends within reach with other ends between them
  link if the two are built first: "head to head" (two tunnels running at each other, exits in the
  middle) and "tail to tail" (two tunnels running apart from the same middle) both turned two ends
  round when built outer ends first. Chained tunnels in one direction are safe in any order: the
  entrance and the far exit link for a moment and the ends between take them back.
- By TOOLKIT.md, `fk look` calls an underground that stands turned `re-laid`, and the next build
  lays it again, where the game would turn it once more. That loop was not tried here.

**What changed:**

- `connect`: pairs by the game's rule. Linked ends of one type get no edge, and their net reads
  open as it will be in the game. Two new lines: `ug-facing` (nothing between them) and `ug-order`
  (ends between them). `Graph.facing`, `Graph.order` and `connect.tunnel_side` are new.
- `route._ug_spans`: tunnels as the game pairs them, so the tiles between two facing entrances
  are guarded too. An end of unknown type counts both ways.
- `route._judge` / `_repair`: a route whose end makes a `ug-order` hazard is laid again around that
  end. When no such route is found, the first one stands, its `routed` line says `kept with a
  ug-order end`, and the `ug-order` check line names both ends. A route is never refused for this,
  because the build order sets it off, not the layout.
- `fk hand check`: `UG-FACING` / `UG-ORDER` for a file's own undergrounds, nets or not.
- TOOLKIT.md: the two check codes and the hand-check line.
- No ROUTER bump. A standing route the old guard let through is judged by the new rule on its
  next build.

**Tests:** `tests.test_connect.FacingTest` (10), `tests.test_route_guard` (a corridor case kept
with a `ug-order` line, and `SpansTest.test_facing_entrances_hide_what_lies_between`),
`tests.test_hand.Undergrounds` (2). The game check is `python tools/ug_facing.py` (a laptop
server, about 4 s).

# 4.0.33: four limits the swarm hit writing its joins as one source: standing pipes, a Literal port in the rate model, a standing belt as a new end of a standing route, corner ends (2026-11-25)

The swarm (`C:\fk-exp\swarm`, five agents) now writes the joins between its designs as routed
nets in one shared source, on 4.0.32, and listed twelve limits
(`commons\marten-chain-source\TOOLKIT-LIMITS.md`). Its facilitator asked for these four, in this
order. Each was reproduced from the agents' own files first; copies are in
`tests/data/swarm_oil`, and wren's trunk is rebuilt in `tests/test_patch_ends.py`.

- **1. The router laid pipes touching standing pipes of another fluid** (heron's fourth refinery
  module: "heavy pipes full of water and gas", `other-item` on 13 rows). What stands in the game
  and is no entity of the design reaches the router as blocked tiles (`read-terrain
  --entities`), so its rule "no pipe next to another net's pipe" never saw a standing one. On
  heron's files the router laid 8 plain pipes on tiles that touch standing pipes.
  - **`read-terrain --entities` records the joins:** `entities.fluid` in the terrain file, every
    tile where a new pipe would join a standing pipe, pipe-to-ground or machine (with the
    standing tile it would join), and `entities.ptg`, the standing pipe-to-ground ends. Its
    summary says `standing pipes: a new pipe would join one on N tiles`. A file read before
    4.0.33 says `standing pipes: not recorded` and routes as before: **the swarm's
    `map.terrain.json` needs its oil area read again with `--entities`** (without `--replace`).
  - **The fluid router lays no pipe on a join tile**, and keeps its pairs clear of the standing
    pipe-to-ground pairs.
  - **A pipe-to-ground stands where a pipe may not.** It joins only at its open side, so a
    pair's end may stand beside a foreign pipe (a standing one, or another net's), its open side
    on its own net: a net whose port tile is next to a foreign pipe starts or ends with one,
    open to its port. These ends are searched only when the search without them finds no route,
    so every route that was found before is found the same.
  - **A Literal's pipes group as the game joins them** (`literal._name_nets`), not by touching:
    the standing block as one Literal of 189 entities had its crude header, water row and gas
    row in one group of 151 carriers (a pipe-to-ground beside a pipe "joined" them), each port's
    net named them all, and the judge refused the routes. They are 42, 81 and 26 now.
  - **Checked:** heron's module as nets with the block as obstacles: 0 carriers touching a
    standing one where 8 did; crude's port tile, beside the gas row, gets a pipe-to-ground. With
    the refinery where heron put it the water net fails (its port is under crude's tunnel) and
    says so; two tiles up all five nets route. With the block as one Literal (`oil7b_std.fk`,
    the form in the shared source) all five nets route and connect, no leak, at heron's own
    placement. Not checked in a game: no apply was run.
- **2. `rates.py` `KeyError: ('std/pipe40', 'out', 'heavy', 'heavy-oil')`** (heron and birch,
  `fk build --to diff` stopped in report_rates). A Literal's port drives what the machines
  behind it make and is a sink as well, so it holds no grant, and the solve wrote one. The four
  `tests/test_literal_ports.py` errors on main (`KeyError: ('ref/pipe5', 'out', 'gas',
  'petroleum-gas')`) are the same fault, there since 3.2.4, when the router began to size hands
  by the rate model (`git bisect`: `f73201d`); all 12 of that module pass now. Birch's copy of
  the shared source with plots o7 and o7b in it gets through report_rates.
- **3. A standing belt as a new consumer of a standing route** (wren's trunk taps: "no branch
  from the standing route reaches c1.first", and `--reroute` laid the whole trunk anew a tile
  over). Two causes:
  - the branch was found and then thrown away: its last belt points into the end's own belt, a
    Literal's, which the patch took for another net's (the whole search allows it; the patch
    did not). Every belt end added to a standing route failed this way;
  - an end that is the corner belt under a splitter's other half has the trunk on the tile
    behind it. The splitter is now cut in beside it and feeds it from the side, with no belt
    (`a splitter in place of ~iron/b14, 0 belts`).
  - **Checked** on the iron trunk as wren wrote it (82 belts, x 401.5): the three taps added as
    ends of one net come out as three splitters where the game's stand (402,25.5 / 402,53.5 /
    402,72.5), 79 of 82 carriers kept, connected, no leak, and the next build keeps the route
    as it is; added one at a time, each past the splitters before it, the same. So the trunk
    need not be cut at its splitters: one net with the taps as ends owns them.
- **4. Net ends on corner belts.** `as=first` means "from behind", and on a corner that sends
  the route round to the tile behind it (UNREACHED where that is taken). `port=NAME:SIDE`
  already names the side a belt is fed from (`fast-transport-belt 0.5 6.5 E port=first:n`), and
  a net into it comes straight in from that side, on 4.0.32 too: LANGUAGE.md says so now. New:
  in a patch the splitter's other half stands on such a port's tile where it can (it stood a
  tile up the trunk with a belt between).
- **Open:**
  - **Whether a corner should be found without being told.** A belt line holds a facing, not a
    shape, so the toolkit can't see that a standing belt is a curve. Options: (a) `fk capture`
    and `fk hand dump` read the belt's shape from the game and write the fed side as the port
    (today a captured corner on a frame's edge is marked `w1` by its facing, the wrong side);
    (b) the router tries the sides of an `as=first` belt when from behind fails (the goal is one
    tile and heading in 66 places of the search: a large change with a risk to standing
    routes); (c) as it is, `port=NAME:SIDE` by hand. Recommended: (a).
  - A net routed again whole (`--reroute`) still lays a trunk wherever is cheapest, not where
    it stands; the patch is the way to add an end.
  - A plain pipe may in fact stand beside the closed side of a pipe-to-ground; the router still
    keeps off (heron's placement would need it for the water net).
  - A route that already stands is not judged against the standing pipes' joins (only a net
    being searched is).
  - The other eight limits of the list are untouched.
- **Tests:** `tests.test_fluid_standing` (6), `tests.test_patch_ends` (5),
  `tests.test_rates.LiteralPortTest` (1); every new test fails on 4.0.32 except
  `test_a_stretch_that_ends_on_a_corner` (what 4.0.32 could do already). The whole suite, six
  modules at a time (5 min): 2,538 tests, 19 failing in 13 modules, each of them failing on
  main at 4.0.32 too; five that fail on main pass (the four of test_literal_ports and
  test_rekind's, the same KeyError).

# 4.0.32: one entity line: the `.fkp`'s words, centres, names, ports, nets and wires on the line; eject (2026-11-25)

`docs/DESIGN-ENTITY-LINES.md`, decided with Rory 11-25: "consistent explicit origins makes the most
sense", and build the rest. The hand line is now the `.fkp` entity line without its key, and a
file says where it stands.

- **`positions centre`** (a first line): X Y is the entity's centre and DIR its facing (`N E S W`,
  `NNE` ... for rails), the `.fkp`'s and the game's own numbers. Every dump, eject and capture
  writes it. A file without the line (juniper's, hand/bp.py's format) reads as before: top-left
  tiles, `n e s w` the way items move. `--corner` on a dump writes that form.
- **`at X,Y`** (a line): where the file's 0,0 stands. `fk paste FILE.txt` and `fk hand GAME check
  FILE.txt` use it when no `--at` is given; a dump writes it (the area's corner unless `--at`
  says otherwise), so a dumped file pastes back where it stood and its placement records a tight
  area.
- **The `.fkp`'s words:** `ug=in|out`, `filter=a|b`, `logistic=item<40`, `if=item<50`, `read=`,
  `signal=`, `signals=`, `pick=`/`drop=`, `net=NAME`; the line's own `bar=` and
  `request=item:n|item:n`; `raw={...}` (or `config=`) for any other game field. They are made into
  game fields by the codec, as a build's are. The first hand words (`lim`, `type`, `req`,
  `filter=a,b`, `sfilter`, `prio`) still read and make the same entity. A dump writes a word only
  where it says exactly the game's field; a field a word would only half say travels whole as
  `raw=`.
- **`as=NAME`** names an entity and **`port=NAME:SIDE`** makes a belt or pipe a port: a
  `Literal<file="x.txt">`'s `inst.NAME` and `inst.PORT` are net ends, as a JSON Literal's
  `"names"` and `"ports"` are. A dump marks the carriers that cross its frame's edge (`port=w1:w`,
  `capture.ports`).
- **`net=NAME`** on a carrier is kept by the Literal (`inst/NAME`), and `fk hand check` runs
  `connect` on the named nets: `NET plate: its 4 carriers lie in 2 pieces that do not join`, and
  `NET plate: line 5 feeds line 6 (net other)`.
- **`w red|green A[.in|.out] B`**: a circuit wire between two `as=` names. A dump writes a
  blueprint's wires this way (naming their ends `c1`, `c2`, ...).
- **Eject: `fk hand GAME dump --design [FACTORY/]INST [--fkp F] [--to FILE.txt]`**: a built
  instance's own entities and its own nets' routes as lines, with the `.fkp`'s words as they
  stand (`net=` too), each entity that is no carrier named by its key (`as=m0`), and the swap
  line for the `.fk` (`INST = Literal<file="FILE.txt"> @(x, y)`). Tested on
  `tests/data/south-over-iron` (`smelt`, 80 entities): the file read back as a Literal at that
  origin lays every entity where the instance's stood. Cover poles are the cover's, not the
  instance's, and stay out, as in `fk capture design`.
- **`fk capture --from ID|AREA --into FILE.txt`** writes the selection as lines (its 0,0 at the
  anchor). JSON stays the default: the capture tests and `box=` cuts are written against it.
- **`--bp`** writes hand/bp.py's own text for a file in its format, and the codec's blueprint for
  a file that uses anything newer.
- **Checked on a laptop server** (2.0.77): a dump of six standing entities, then `fk hand GAME
  check` on it (6 of the file's stand already; its real findings: no pole within reach, an
  inserter dropping onto nothing), `fk paste w.txt` with no `--at` (`paste: 6 same`, area
  445,105,463,112), and `fk capture --from AREA --into c.txt`.
- **Not built:** the nets that ended on an ejected instance's ports are not rewritten in the
  `.fk` (the swap line says so); `fk capture`'s default is still JSON; a `rep` block in a centre
  file works but a dump never writes one; `fk rates` does not run on a hand file.
- **Tests:** `python -m unittest tests.test_hand` (42).

# 4.0.31: the hand text is a Literal file: `fk paste x.txt`, `Literal<file="x.txt">`, `fk sim paste x.txt` (2026-11-25)

Step 2 of the hand system joining the toolkit (4.0.29 the check, 4.0.30 the world): the text
needs no `.bp` step and no script of its own any more.

- **The Literal file reader takes the text** (`literal._read_entities`, `hand.as_blueprint`): a
  text file whose first line starts with a letter is a hand entity list (a blueprint string starts
  with its version digit, and `.json` is JSON as before). It is read as the blueprint it makes,
  so everything that reads a Literal file reads it:
  - **`fk paste FILE.txt --at X,Y [--as NAME]`**: on the paste engine, so what stands is diffed
    (same, new, settings, upgrade, clear, foreign held) and the paste is a placement (`fk look
    NAME`, `fk diff NAME`, `fk capture --from NAME`). A file in world tiles goes `--at 0,0`.
  - **`Literal<file="x.txt"> @(x, y)`** in a `.fk`: the file's 0,0 at `@(x, y)`. Its machines are
    named as a capture names them (`asm1`, `furnace1`, `drill1`, ... in file order), so a net can
    end on `shop.asm1`.
  - **`fk sim paste FILE.txt @X,Y as NAME`** (`Sim._rows`): the planner's paste, the same way.
- **A line that would leave something out stops the read** (an unknown entity or key, a line that
  does not parse): a Literal holds what its file says. The error names the first three and points
  at `fk hand check FILE`. An unknown recipe does not stop it.
- **Checked on a laptop server** (2.0.77): `fk paste fuel.txt --at 0,0 --as fuel` beside a standing
  pole, belt and a wooden-chest ghost on `steel-chest 442 99`'s tile: `paste: 11 new, 1 clear`;
  `fk hand GAME check fuel.txt` then says 12 of the file's stand already, no problems; the same
  paste again: `paste: 12 same`.
- **Known:** a placement's recorded area spans its origin, so a file in world tiles pasted at 0,0
  records an area from 0,0 to its far corner (`fuel: area 0,0,450,106`); `fk look NAME` then covers
  all of it. `--at` with a file relative to its own corner keeps the area tight.
- **Not yet (step 3, a design note first):** the line format in step with the `.fkp` entity
  line (setting names, names and ports written on the line, a built instance exported as lines).
  A hand Literal has no ports yet, so a net can end on its machines but not on its belts.
- **Tests:** `python -m unittest tests.test_hand` (29).

# 4.0.30: `fk hand` reads the world: the check counts what stands, and the world comes out as hand lines (2026-11-25)

Rory, 11-24, on 4.0.29's "cannot check what is outside the file": "an option to read the world
sounds key. Perhaps even the default mode of look could be to dump in handplaced." About 20 of
juniper's files reported missing power or a missing pickup only because the pole or belt stood in
the world already.

- **`fk hand GAME check FILE.txt [--at X,Y] [--margin N] [--surface S] [--offline]`**: with a game
  folder and the link on, one snapshot (`link.snapshot`, built entities and ghosts) of the file's
  box plus `--margin` tiles (10) is read, and what stands joins the checks:
  - a standing pole powers, and a standing belt, chest or machine gives and takes;
  - a file entity that stands already as written (same name, same centre) is counted in the first
    line, not reported;
  - `WORLD tile x,y: line N ... is on the world's NAME at X,Y (a ghost)` for anything else on a
    file tile, and one `WORLD` line counts trees and rocks there;
  - `POWER-SPLIT` is left out (the world's pole networks reach past the read).
  - `--at X,Y` says where the file's 0,0 stands (default 0,0: the file is in world tiles, as
    juniper writes them). `fk hand check FILE.txt` with no game, `--offline`, or no link checks the
    file alone, and the first line says which it was.
  - `fk sim game hand check hand/x.txt` works from where the caller stands (`sim.game_argv`), and
    is a read, so it goes through while a play runs.
- **`fk hand GAME dump --area X0,Y0,X1,Y1 [--to FILE.txt] [--at X,Y]`**, and the same as
  **`fk look GAME --area A --hand [FILE.txt]`**: what stands there as hand lines, top-left tiles
  in world coordinates (or relative to `--at`), sorted by row. The read is `fk capture`'s
  blueprint, so settings come along: a key where one says exactly the game's field (`recipe`,
  `req`, `filter`, `lim`, `bar`, `type`, `sfilter`, `prio`), and every other field as
  **`raw={...}`**, the game's own JSON to the end of the line, which `fk hand check` and `--bp`
  carry back. What a line cannot say (an entity the catalog lacks, a direction that is no n e s w:
  rails) is named in `# not written:` lines. A ghost is written like a built entity.
- **Checked on a laptop server** (2.0.77, `fk-play`): `power/fuel.txt` without its pole line beside
  a standing pole, the ore belt's end and a chest ghost reports only the ghost under
  `steel-chest 442 99` (offline: the PICKUP and the NO_POWER); the dump of nine entities (a
  filtered inserter, a requester, an underground, a splitter, a turned boiler) reads back as the
  same nine, all "stand already".
- **Not yet:** `fk paste FILE.txt` and `Literal<file="x.txt">` taking the text directly, and the
  line format brought in step with the `.fkp` entity line (the design note comes first). The
  world check does not judge upgrades (a fast inserter over an inserter is a `WORLD` line; `fk
  paste` would upgrade it), fluid boxes, belt direction or circuit wires.
- **Tests:** `python -m unittest tests.test_hand` (23).

# 4.0.29: `fk hand check`: a hand-written entity list, read as a Literal and checked (2026-11-24)

Rory: the hand system (juniper's `NAME X Y [DIR] [key=value]` text, turned into a `.bp` by its own
`hand/bp.py`, pasted with `fk sim game paste`) should meet the toolkit with the least change:
"naively convert it to literals and run some checks". bp.py had hard-coded sizes and no checks, and
that cost two faults `fk build` catches: a centrifuge with no size in its table whose ghost overlapped
the input inserter and kept vanishing, and an inserter nothing powered.

- **`fk hand check FILE.txt [--bp [OUT.bp]] [--literal OUT.json] [--all]`** (`fkcore\hand.py`):
  - reads the lines as bp.py does (`rep N DX DY` ... `end`, comments, `n e s w` as the way items move);
  - each entity's centre comes from the catalog's size (no table), then the entities go through
    the Literal file reader (`literal.import_entities`), settings as `config` (recipe, request,
    filters, limit, bar, splitter priority, underground end);
  - nothing is dropped silently: an unknown entity, recipe or key, a bad direction or number, and
    a `rep` with no `end` each get a line, and the entity or key is left out of the Literal;
  - the toolkit's own checks run on what the Literal read back: `OVERLAP` (`connect.graph`'s
    "tile is already"), `NO_POWER` and `POWER-SPLIT` (`cover.check_power`), `PICKUP` and `DROP`
    (the graph's inserter edges: the tile an inserter reaches holds nothing that gives or takes);
  - each line says the source line and its text; six of a kind are shown, `--all` shows all;
  - checks warn, never gate: the exit is 0.
- **`--bp`** writes the `.bp` text bp.py writes: the same entities in the same order, the same JSON,
  compressed alike, so a paste step does not change. Tested byte for byte against bp.py's own output
  on four of juniper's files. It differs from bp.py's file only where bp.py's table sizes an entity
  wrongly (the catalog's size is used).
- **`--literal`** writes the Literal's JSON, for a `Literal<file="x.json">` in a `.fk`.
- **Checked on juniper's real files** (swarm kit, 159 `.txt` files; about 75 are hand blueprints, the rest
  other formats the first line reports): OVERLAP in two (`power/outpost1.txt`: five pipe tiles
  written twice; `ful/power1.txt`: a medium pole on an accumulator's tile); NO_POWER in 20 files
  (mostly pieces whose poles are in the world already); PICKUP/DROP in 14 (mostly the belt or
  chest a piece meets, already built). `power/fuel.txt` as it stands: only the pickup from the ore
  belt end at 439,102; without `medium-electric-pole 440 104`, `NO_POWER line 2` for the inserter
  at 440,102; with the centrifuge written at 440,101, `OVERLAP` with that inserter.
- **Cannot check yet:** what is outside the file (a pickup, a drop or a pole already standing in
  the world is reported as missing; there is no `--at` to read the world); platform power; whether
  an inserter's filter or limit item exists; fluid boxes (a pipe against a machine); belt
  direction and underground pairs; circuit wires; a hand file does not name nets, so no netlist
  check applies.
- **Tests:** `python -m unittest tests.test_hand` (13; fixtures are copies of juniper's files in
  `tests\data\hand`).
- **The whole suite** (started on the 4.0.29 commit, finished 11-25 after 3 h 57 min while 4.0.30
  to 4.0.32 were being written in the same folder): 2,497 tests, 24 failing (18 failures, 6
  errors) in 15 modules, none in test_hand. 4.0.28's note counts 24 failing on main; the names
  were not compared one by one (the 4 in test_learn, the 1 in test_cut_wires and the 4 in
  test_literal_ports are known from main).

# 4.0.28: Gleba: spoilage in the netlist, the heating tower, filters that reach the build (2026-11-24)

Rory, 11-24: look at how the circuit system reads and starts and stops belts, and with the buffer
build Gleba designs: sushi loop factories, belt-end furnace or spoilage line factories. On
spoilage in a sushi loop: limit how much is made, an inserter pulling it off the loop onto a main
spoilage belt, every machine that makes spoilage with an inserter into that net, and the belt
into a buffer, consumers and a heating tower so it never backs up. On the rate model: it need not
account for spoilage; buffers can be taken to hold enough.

Built and measured on a Space Age lab (Factorio 2.1.25, `C:\fk-exp\gleba`, notes in its
`GLEBA-NOTES.md`): `gleba-flux.fk`, a bioflux sushi loop with that spoilage belt, 93 bioflux a
minute steady (560 in six minutes; 120 on paper), its own nutrients once the stand-in chest's
spoiled, no spoilage on the loop; `gleba-iron.fk`, iron bacteria on a loop with six furnaces,
147 plates a minute for ten minutes, 2.45 ore a second from 150 bacteria (about stock / 60 s).
A one-way belt-end line died in two minutes: no cultivator saw its own bacteria.

- **Spoilage in the netlist.** `facts.json` has `spoils` (13 items, read from the game). A
  machine whose ingredients or fuel spoil may drive what they spoil into, at 0/s (a biochamber
  drives spoilage, a cultivator iron ore). One with a net of its own that carries only that item
  gets a hand onto it filtered to it, its other hands leave it behind, and no `two-nets` line.
- **`Reactor<machine=heating-tower, fuel=spoilage>`**: any chemical fuel at up to 40 MW, 100 MW of
  heat. On the lab it burned every load with nothing drawing heat, 57 to 532 C (1000 C not read).
- **Filters that reach the build.** The circuit step cleared `filter` on every entity and wrote
  back only the source's `set` lines, so since the router began filtering from the netlist
  (2.0.76, 4.0.6) no such hand was filtered in a built `.fkp`: on the lab a chest of nutrients
  unloaded its spoilage onto a loop and the chambers put theirs back on it. They are worked out
  again after the source's settings; a drill's `resource_filter` is no longer cleared there.
- **Gate wires.** A wire's belt reader matched a belt's `net=` by name, and a net on both lanes is
  written `net=s|s`: every gate cell's reader was dropped (`no-wire ... has no belt to read`) and
  its gate stood open, so the first loop filled solid. `mall-loop` in test_examples_21, red on
  main at 4.0.27, passes. A `hold-all` reader of a `lanes` pair goes on the trunk past the
  side-loads (a side-load ends a transport line), and its paper signals include the partner's.
- **`fk catalog learn` on 2.1** keeps a product's chance (`independent_probability`; seeds were
  50 times too many on paper). The rate model takes a 0/s driver (a `KeyError` before).
- **Docs:** LANGUAGE.md "Spoilage" and the heating tower row; EXAMPLES.md chapter 16.
- **Game facts found:** bacteria cultivation needs Gleba's pressure (2000; on 1000 the game sets
  no recipe, and the catalog has no surface conditions); a chest of a spoiling item holds its
  spoilage too; a nutrient maker idle for minutes loses its own fuel and cannot restart; a
  sushi loop passes an item at (count / length) x belt speed.
- **Checked:** `tests\test_spoil.py` (12) with test_examples_docs, test_examples_21,
  test_split_lanes, test_buffers, test_learn and test_limits: the 4 test_learn failures are
  main's too. 18 modules run on the branch and on main at 4.0.27 and compared by name
  (test_golden, test_circuits, test_cut_wires, test_open_circuits, test_tap_filters,
  test_split_lanes, test_lanes_pairs, test_cells, test_paste, test_cleanpaste, test_limits,
  test_rates, test_route_taps, test_hands, test_tiers, test_examples_21, test_buffers,
  test_learn; 299 tests): 5 failing on the branch, the same 5 on main (4 in test_learn, 1 in
  test_cut_wires), and main's sixth, mall-loop, passes. The whole suite finished after the merge:
  2,484 tests on the branch and 2,472 on main at 4.0.27, 24 failing on each, the same 23 by
  name. Main's 24th is mall-loop, which passes on the branch. The branch's 24th is
  test_territory test_flower_tessellates: it took 61.2 s against its 60 s limit while both suites
  ran at once, and it passes alone on the branch and on main.

# 4.0.27: inserters as carriers in the search, a price on any item (2026-11-23)

Rory, 11-23: agents get undersized results; expected "many inserters going into a factory" and
"nets to use inserters as well as belts, splitters, and undergrounds", from "a connectivity
model, and a rate model, both of which know about inserters"; "the router should also be able to
put a cost weight on any item" (dear splitters -> inserters, dear belts -> a bucket brigade).

What the study found (v5 main 4.0.25, `de2e1c7`; merged after 4.0.26). The connectivity judge (`connect`) and the rate
model (`lanes`, `throughput`, `routed`) know inserters as connectors with a rate. The router's
search did not: its moves were belt, turn, underground and splitter, an inserter was only an end
fitting where a belt passes a machine (`steiner.TapSink`), and how many was a side table counted
before the search from nominal rates (`route._tap_counts`, 6 a link at most). Rates were judged
after the route, never weighed in it. Measured on one landfill assembler fed by 20 stone drills
(10/s; one fast inserter 2.5/s):

| written as | inserters in | stone delivered | why |
|---|---|---|---|
| `Assembler` + nets | 6 | 10.0/s | the router's taps, counted by `_tap_counts` |
| `Stack<cell=AsmCell1>` | 3 | 7.5/s (`too-thin`) | the cell's 7x3 frame holds 3 tiles of belt beside the machine |
| `AsmRow` | 1 | 2.5/s (`too-thin`) | the row's fragment lays one feeder a machine (`fragments.asm_row`) |

- **`carry`: an inserter as a move of the tree search** (`steiner`, Python search). From a belt
  tile, inserters beside it pick and drop two tiles on, onto a hold tile the path runs on from; a
  branch may leave the tree the same way, in a splitter's place. A move is `ceil(flow /
  carry_rate)` inserters side by side (the flow of the end it is for, `route._NEED`; the rate
  `lanes.inserter_rate` onto a belt at the force's hand sizes), `carry_max` 6. A tree keeps what
  flows through each group (`Tree.room`): no branch starts below a group with no room for it.
  A hold tile with one inserter in and at most one out is a wooden chest where `chest` is priced
  below `belt`. Laid reversed (a collector) the inserters turn round.
- **`route --cost` takes any item** (`PRICE_KEYS` + `tap`, `long_tap`, `carry`, `chest`;
  `PRICE_ITEMS`: `splitter=40`, `transport-belt=9`, `inserter=3`, `wooden-chest=1`; `belts=N`).
  `carry` has no default price, so a route without one is searched as before, in the kernel.
- **The rate model passes a route's chest on** (`lanes`: node kind `hold` for `~net/cN`): before,
  a brigade read as delivering nothing.
- On the fan-out example (one chest to three assemblers apart, 3 plates/s): default 1 splitter +
  1 merge; `--cost carry=2` 0 splitters, 3 carry inserters, the same 1.5 gears/s; `--cost
  belts=30,carry=2,chest=1` 33 chests and 33 carry inserters, 26 belts left of 68, 1.5 gears/s.

Not done: the kernel (`native/fkroute`) and the lane-state search have no carry move, so a route
with a `carry` price runs in Python and skips the lane hub; a flow above one inserter's keeps its
belts in a brigade (a group side by side needs a belt under its picks); taps are still counted
before the search and capped at 6; `AsmRow` still lays one feeder a machine; none of the carry
layouts has been built in the game yet (paper and the rate model only).
# 4.0.26: a space platform from a `.fk` design (2026-11-23)

A probe on 4.0.25 (`..\reference\space-platforms\README.md`, "fk-probe") designed, routed and
built a space science platform with the language as it is, and needed two helper scripts for what
the toolkit lacked. Both are in the toolkit now (`claude/platform-foundation-787a07`).

- **The sim's paste takes a surface:** `fk sim GAME paste FILE @X,Y [as NAME] [on SURFACE]
  [over]`, `place` too, and the same line in a play script. Nauvis is the default and a Nauvis
  paste is unchanged (same arguments, same records); the engine's own and placement records were
  already a file a surface (`sim\out\own\platform-1.json`).
- **`fkcore\platform.py`: the foundation, and what a platform will not lay.** A layout with a
  `space-platform-hub` is a platform. From its entities alone: a tile under every entity, the
  hub's pack (its tiles and one row round) standing; an asteroid collector's front row and three
  beyond kept empty; enclosed empty tiles filled (a platform lays no tile that closes a hole
  in); and foundation joined to the hub's by no tile, side to side, found.
  - **In the build's report:** `report_checks` has a `platform` line (tiles, fills, mouth) and
    the checks `platform-island` (named entity, how far off it is; `!! PLATFORM ISLAND` at the
    top) and `platform-mouth` (foundation in a mouth, or a mouth closed in). No game needed.
  - **In the paste:** on a platform's surface the foundation goes down as tile ghosts before the
    rows, with the same check lines before the paste's line. The layout's hub row is the
    platform's own hub (not pasted), and a paste that would put it anywhere else is refused with
    the right `@X,Y`. A layout with a hub pasted on a surface that is no platform's is refused.
    On a free `place` the tiles are set at once.
  - **`cover power` lays a platform no poles** (one grid): the cover's own are taken out.
- **The probe redone with the toolkit alone** (`C:\fk-exp\ready\plat-tk`, saves `plat0` and
  `toolkit-40m`): `fk sim game game lab plat` reports 14 of 14 nets, `foundation 183 tiles: 100
  stand, 83 to lay; 24 tiles kept empty before 2 collectors` and `!! PLATFORM ISLAND ...
  plat/pan3/m0`; `fk sim game paste lab/plat/alone_wrap.fkp @-24,-24 as plat on platform-1` laid
  83 tile ghosts and 34 ghosts in one call; one game minute later 33 of 34 stood on 74 new
  tiles, and the island panel was still a ghost on its 9 tile ghosts at 40 minutes, as the check
  said. At 40 minutes the hub held 315 space science packs in one run and 200 in a second (the
  same paste as a play script, `plan\plat.sim`; the probe read 270).
- **Not done:** `fk paste` and a build's `apply` on the live game lay no foundation (the sim's
  paste only); a play's `when` tests, minute lines and the paste's stock bill read nauvis and
  the robot networks, not a platform's hub; no collector or hub rate in the model; nothing caps
  what enters the hub; the collector is still a Literal with a belt tile.
- **Checked:** `tests\test_platform.py` (22 tests: the foundation, a flow build's report and
  poles, the paste words, the paste on a faked platform surface) with test_sim, test_cover,
  test_paste, test_lab, test_dnp, test_golden, test_agent_kit and test_examples_docs: 207 OK.
  The whole suite: 2,461 tests, 25 failing in 16 modules, the same 25 as main at 4.0.25 (the
  16 modules run on both and compared by name).

# 4.0.23 to 4.0.25: a belt mall the toolkit's way (2026-11-22)

Found by building a small mixed-recipe mall as a `.fk` module on a planner sim (`C:\fk-exp\ready\t1`),
after a plan session laid its mall with a home-made generator instead (42 tests, no play to the
launch). Rory, 11-22, on the gaps: "I dont like that keep= feature since it has never actually
worked. It is the responsibility of the designer to set up the logic of when machines run. It
should be easy to put a limit on an inserter"; "logistic logic out of logistic range should be a
loud problem"; the module model "should be able to assume unimplemented other side of ports";
poles: "cant we just have one grid, that is got extra poles removed for the earlier stages, or
just always there".

- **4.0.23 (claude/91-stage-cover): one pole grid for every stage of a design.** The committed
  poles and roboports are the grid; a build keeps each where it stands under its key and adds one
  only for a machine or chest none reaches. Staged build (parts marked `dnp`) against the full
  design: 3 poles the full design lacked and 14 keys renumbered -> 0 and 0, the same 268 rows;
  one maker added to a committed mall: 3 poles gone and 4 new -> 0 gone, 1 new. `cover power
  --trim on|off` and `cover robots --trim on|off` (on: a pole that powers and joins nothing built
  is `dnp=1`, a roboport only DNP chests need too; off: the whole grid in every stage). `cover
  power --check` lays nothing and judges the design's own `Pole`s (`NO_POWER`, `power-split`).
  Not fixed: built stage-first, `hands minimize` can pick a slower inserter for the stage.
- **4.0.24 (claude/92-sim-cli): `fk sim GAME game CMD ARGS...`** in the plain `python -m fkcore`
  form: any game command on the folder's planner (`lab`, `tech`, `lua`, `stock` ...), full output
  and exit code; reads go through while a play runs. `fk rates` / `fk check` on a module-only
  file model the module alone (open in-ports unlimited supplies, out-ports sinks) and `fk lab
  NAME --measure` shows that model (was an empty table and model 0). `fk tech` words a trigger
  (`trigger: mine crude-oil (no packs)`, was `cost mine  x1`). 2.1 recipes have `categories`:
  `fk recipes`, the explore tech dump and `fk catalog learn` read them (each crashed). A net
  driven by `Chest<infinity>` routes (`connect.HOLDER_TYPES`). No tool output names a person.
- **4.0.25 (claude/90-keep): `keep=` is retired.** It put its limit on every out hand of the
  maker, so a belt maker at 200 belts in stock starved the underground and splitter makers.
  `keep=N` is refused with the replacement written out; the limit is the designer's line on the
  stock path, `set MAKER.out -> CHEST: logistic=ITEM<N`, which lands on the hand that loads the
  chest and never on one that feeds another maker (`NOTHING IS LIMITED` when the route has no
  hand of its own into the chest); checks and rates list each limited hand and what it feeds.
  **A logistic condition outside every logistic square** is `logistic-out-of-range`, shown as
  `!! LOGISTIC OUT OF RANGE: N never fire` in the step summary, `report_checks` and `fk lab` /
  `fk alone`, on a free surface too; `cover robots` covers such entities like chests. Not done:
  the `fk look` verdict; `fill=` still stops the maker's input hands at a full chest.

# 4.0.22: triggers in a play script, and more tests (2026-11-18)

Rory, 11-18: "maybe we should have an option for the plan script to be fully trigger based
instead of time based. Triggers would exist independent of each other. The main conditions would
be Boolean expressions on quantities like active robots, and number of items created by a
particular machine, total items in stock, and time etc. each trigger causes an action and none of
them block each other", then "Percentage complete on an existing paste and percent in stock in an
existing paste are probably other important features".

- **`on NAME [repeat TIME] when COND do ACTION [; ACTION]`**: from its line on, while time runs
  (`at`, `run`, `when` lines), the condition is read every 10 game seconds and the first time it
  holds the actions run (`place`, `paste`, `remove`, `decon`, `game`, `save`, `speed`); `repeat`
  arms it again that long after each firing. Triggers do not wait on each other or on the
  script's lines. A script of triggers ends on a line that moves time, e.g. `when fired:launch by 6h`.
- **Conditions** join tests with `and`, `or`, `not` and parentheses, in `on` and `when` lines
  alike (a `when` line of tests side by side still reads as `and`).
- **New tests:** `total:ITEM` (made in all, production statistics), `cbots_active`, `cbots_idle`,
  `cbots`, `lbots_active`, `lbots_idle`, `lbots`, `finished@X,Y` (the crafting machine's
  products_finished there), `time`, `built:NAME` (% of the placement's rows standing built),
  `stocked:NAME` (% of the items its unbuilt rows need held in the network, item by item up to the
  need), `fired:NAME`; every test takes `<`, `>`, `<=`, `>=`.
- A placement's rows come from the paste record (`sim\out\own`, keys `nauvis:paste/NAME/...`).
- Checkpoints keep each trigger's state (fired, next, done); a rerun from one keeps what fired.
- The play's last line says how many triggers fired and which never did.
- With triggers armed, time runs in 10-second steps (on a `--spectate` `--fresh` play, it runs
  through and stops only when a trigger or the `when` line holds).

Measured on the 1:45:10 checkpoint of play 66 (`C:\fk-exp\trig-test`): `core 99% built (5114 of
5149), core 89% in stock (31 of 35 items its ghosts need)`; a furnace's `finished@42,60` read 89;
`cbots_idle 50, iron-plate 57947 made in all`; ten game minutes with six triggers armed took 3 min
26 s of wall time at speed 1000.

Tests: `tests/test_sim.py` `TriggerTest` (6).

# 4.0.21: a `when` line and a stock that reads below zero (2026-11-17)

v13 play 59 failed at `when roboport>=2` with "the game has no item roboport". The item exists:
`LuaLogisticNetwork.get_item_count` read **-1** for it, with one roboport in an active provider
chest and a robot on its way to carry it to storage (more promised than stored). The `when` line's
read used -1 to say "no such item".

- `link.lua_when` gives `false` for an item the game does not have and never a count below 0 (a
  negative network count is 0; a flow likewise). `_when_reads` refuses only `false`.

Tests: `tests/test_sim.py` `WhenTest.test_a_negative_stock_is_none_in_stock`.

# 4.0.20: a play someone is watching runs through (2026-11-17)

Rory, watching the v13 plan on the spectate server (192.168.1.31:34199): "it seems like the game
spends a lot of time paused ... Is that some bug? Or stopping to measure stats". It was the play:
`_time` ran the game a minute at a time and stopped it at each minute's end for the minute line, a
`when` line stopped it every 10 game seconds to look, and every `at`, `run` and `when` line saved a
checkpoint, which stalls the server. On the watch server's log a game minute at speed 4 took 18.9 s
where 15 s is the speed asked for.

- **A `--fresh` play on a server started `--spectate` is `smooth`**: each `at`, `run` and `when`
  line is one run (`Sim.run_through`: `game.ticks_to_run` set once). The minute lines are read
  while the game runs (a line's tick is the tick of its read, a few past the minute), a `when`
  line's tests are read every 10 game seconds while it runs and the game stands at the tick they
  first read true, and no checkpoint is saved. The play says so in its first lines.
- The game still stands still for what acts on it: a paste, a decon, a `game` line.
- A `when` line may hold a few ticks later than on the planner (the look comes while time runs), so
  a watched play is the same script, not tick for tick the same game. The planner is unchanged:
  not `--spectate`, or not `--fresh` (the timeline watcher, which resumes from checkpoints).
- `play(..., smooth=True/False)` sets it outright.

Tests: `tests/test_sim.py` `SmoothTest` (4).

# 4.0.19: a playback line that waits on the game: `when ghosts<=30 by 46m` (2026-11-16)

In the v13 plays (C:\fk-exp\v13) every step was pasted at a minute read off the play before, and
the same failure came four times (plays 38, 39 and twice in 47): a step pasted on the last ghosts of
the step before it took the robots and the stock, robots do not build the oldest ghosts first, and
an iron row that needed eight more drills stood dark for ten to fifteen minutes. The plan's own
step table had said "when 1's ghosts are down"; the script had no way to say it. Play 47 also
pasted assembler-2 ghosts before `automation-2` was researched, which nothing could then build.

- **`when TEST ... [by TIME]`** in a playback script: the game moves on until every test holds, or
  until the `by` time (a time as `at` takes them; `+10m` on when the line has none). Tests:
  `ghosts<=N` / `ghosts>=N` (the force's ghosts on the surface), `ITEM>=N` / `ITEM<=N` (the item
  over the force's logistic networks there), `made:ITEM>=N` (made on the surface in the last game
  minute: the production statistics' one-minute flow), `researched:TECH`. The game is looked at every 10
  game seconds (`WHEN_STEP`), minute lines come as in any run, and the line says which way it
  ended and what the game read: `sim: when ghosts<=40 inserter>=7: holds at tick 1883400
  (8h43m10s), 0h01m10s on; ghosts 30, inserter 7`, or `...: not by 8h42m45s, going on at tick ...`.
  A test that holds already runs nothing. An item or a technology the game does not have is refused
  by name.
- **After a `when` line an `at TIME` the game is past runs nothing** and says so (`8h42m10s is
  0h00m20s past (a when line moved the game on), nothing run`): it means "not before". Without a
  `when` line before it a past time is still refused as a slip, as before.
- A `when` line leaves a checkpoint as `at` and `run` do (the same key rule), so a rerun resumes
  after it. The script's planned end (`plan_end`, the first line of a play) takes each `when` at
  its `by` time: the latest the script can end.
- Same script, same save, same game: the test is read at fixed ticks from the line's start.
- `link.lua_when` reads only (ghost count, `get_item_count`, `get_flow_count`,
  `technology.researched`).

Tests: `tests/test_sim.py` `WhenTest` (9).

# 4.0.18: a sim paste line can go over another placement: `paste FILE @X,Y [as NAME] over` (2026-11-16)

In the v13 play (C:\fk-exp\v13) the second iron row stands where the opening's burner site stood.
The row's paste at 0:40 held 27 rows (11 drills among them) because the old site's drills and
furnaces, pasted under other placement names and already ordered out, still stood on their tiles;
nothing lays a held row when the ground clears, so the row waited for the next paste of the
design, up to nine minutes. Rory (11-16): "One possible option is force pasting which is meant to
replace what is there already by default".

- The game's paste was superforced already (`link.lua_paste`); the hold is the paste engine's
  `refuse` verdict for a thing another placement or the kit has on a row's tiles.
- **`paste FILE @X,Y [as NAME] over`** in a playback line and in `fk sim game paste`: the engine's
  `over_foreign` (what `fk build --over-foreign` and `fk paste --over-foreign` pass). Nothing is
  held; each such row is laid as a ghost with the old thing ordered out, and the paste's line says
  `N pasted over what stood there`. Without the word a paste holds as before, one MISMATCH line a
  row.
- `place ... over` takes the word too.

Tests: `tests/test_sim.py` `PasteOverTest` (3).

# 4.0.17: route --cost: the router's prices, and tunnels over open ground (2026-11-16)

The ledger of 11-16 found the middle of a run limited by robot placements, not material, and
Rory named undergrounds as a lever: they spend iron to cut placements (a pair stands in for up
to six belt tiles). Rory asked for a per-tile cost the router takes, and a way to price
undergrounds and splitters up.

- **`route --cost belt=B,turn=T,ug=U,split=S`** (any subset; `fk build --with 'route --cost
  belt=2'`, `fk step`, `route --compile` too). The prices go over `steiner.COSTS` and the lane
  search's copy for one `route_layout(costs=)`, and are put back after. Defaults: belt 1 a tile,
  turn 0.6, underground pair 6, splitter 3. The route step's first line says the prices. A
  `COST_BELOW_GUESS` line warns when a belt is below 1 a tile or a pair below 5, because the
  search's distance guess (1 a tile) then runs above the price and a route may cost more than
  the cheapest. Checks warn, nothing stops.
- **Tunnels over open ground.** The search offered a jump only over a blocked tile, so a dear
  belt alone never laid an underground on open ground. When a pair is cheaper than the belts of
  its longest jump (`ug < 5 * belt`; at the defaults 6 against 5, never), `COSTS["ug_open"]` lets
  every jump site take it. The Python searches (`steiner._astar`, `steiner.dw`, the lane leg) read
  it from their costs. The kernel reads it from `NativeGrid(ug_open=)`, so no kernel signature
  changed. At the default prices it is off, and every search runs as in 4.0.16.
- **A trunk of tunnels has no belt to split from.** On redgreen at `belt=2`, iron (one start,
  four ports in a row) went all underground to its nearest port, and the two ports further along
  were `UNREACHED`. A net that fails with open-ground tunnels is now searched again at the same
  prices with tunnels only under what stands (`route._prices`), and its line says so.
- **Keys.** A net's failure memo key and a sealed unit's compile key hold the prices when they
  differ from the defaults (`route.price_part`). A net or module searched at other prices is
  searched again, and the keys at the defaults are as before.
- **Kernel fkroute 0.5.2:** `NativeGrid(..., ug_open=False)`, read by the forward search's and
  the lane search's jumps (`search.rs`, `lane.rs`), so the hub has it too. fkcore passes
  `ug_open` only when on. With an older kernel an open-ground search runs in Python
  (`steiner._UG_OPEN_NEEDS`).
- **Measured on games\redgreen** (12 nets, the carriers the route lays):

  | prices | belts | undergrounds | splitters | placements | nets connected | route |
  |---|---|---|---|---|---|---|
  | defaults | 410 | 28 | 7 | 445 | 12/12 | 1.2-1.8 s |
  | belt=1.5 | 156 | 82 | 7 | 245 | 12/12 | 0.4 s |
  | belt=2 | 240 | 58 | 7 | 305 | 12/12 | 0.6 s |
  | belt=3 | 177 | 104 | 7 | 288 | 12/12 | 0.9 s |
  | belt=2,ug=8 | 161 | 80 | 7 | 248 | 12/12 | 0.4 s |
  | split=6 | 334 | 24 | 7 | 365 | 11/12 | 3.1 s |

  belt=2 lays iron with tunnels under what stands only, so it has more belts than belt=1.5.
  Prices change the order nets claim ground. `ins_` (one driver to six consumers) routes alone
  at `split=6` but is walled off among the other 11 (also at `ug=7` and `belt=1.2`, both
  without open-ground tunnels). Laying it again at the default prices did not help, so that
  retry is not in.
- **Tests:** `tests\test_route_cost.py` (15): parsing, the open-ground switch, native against
  Python on test_native's random fields at belt=2, `FK_NATIVE=check` over a route, the keys,
  redgreen at belt=2.

# 4.0.16: builds and pastes say their stock and material cost (2026-11-16)

On 11-15/16 the p1 play script turned out brittle on item counts: one stage pasted 618 belts
against about 700 in stock, the design wanted 11 provider chests with 10 in the kit and 26 fast
inserters with 20. Each was found only when a replay died, because neither the build nor the
paste said anything about stock unless asked (`report_bom --stock live` is a late step of the
build script and is skipped without a game link). Rory: "both builds pre routing and pastes
should talk about stock", and "we need to have talk about the material cost of that stock ... So
stuff like 40% of the iron goes towards belts should be good talk". Everything below is a report
line: nothing stops on it, and no check code is new.

- **`fkcore\material.py`, new.** It turns a bill into materials and sentences:
  - an item goes down its recipes to iron, copper and steel plates, plastic bars, stone, coal,
    wood and sulfur (`raw`). A fluid is free. An ore counts as itself, so the asteroid-crushing
    recipe no longer turns concrete into asteroid chunks;
  - the shares are grouped by what an item places (belts, inserters, poles, pipes, assemblers,
    chests, power ...). "this layout is 17,268 iron plates: 38% in belts, 18% in assemblers,
    13% in inserters ...";
  - `bill[ITEM=need/have(-short)]` and `short[ITEM=N] K stay ghosts until made or brought`, or
    the thinnest margin when nothing is short;
  - the stock is the logistic networks' contents. A live read keeps `out\stock.json`; a read
    without the link takes that file with its age, or `out\avail.json`'s counts (`?` for an
    item it did not read), or says `stock unread`.
- **The build** (`fkcore\buildstock.py`, called from `flow._steps`) prints its stock and
  material lines in two places:
  - **before its route step:** what `place` laid, new against the committed `.fkp` (the same
    name at the same spot is kept, dnp apart), against the stock. Then an estimate of the
    carriers (each net's ends joined by a spanning tree of tile distances, one inserter per
    machine end), what the committed layout carries, and the estimate's material;
  - **after the last layout step:** the exact bill new against the committed layout, the
    routed carriers beside the estimate, and the material of what the build adds and of the
    whole layout.
  Both go to `out\stock.txt` as well. With the link on, the build reads the stock live once.
- **The paste engine** (`apply.apply`, so `fk paste`, a build's apply and a sim play's `paste`
  line) reads, after the paste, the ghosts and upgrade targets in the paste's area by item, and
  the networks' stock, in one small RCON call (`apply.area_bill`). It says two lines
  (`rep.stock_lines`) under its head line, keeps `out\stock.json`, and the build echoes them as
  `apply: ...`. In a play they sit under the paste's line, so a play's log reads as a stock
  history.
- **`fk material`**, a new command: a layout (`FILE.fkp`), a stage's difference (`FILE --against
  OLD`: what it adds, and what it takes up), a bill (`--bill ITEM=N,...`), or the network's stock
  (`--stock`, `--live` to read it now), each in materials and shares beside the stock. `--made`
  reads production statistics and gives the share of the plates made that sits in each group's
  products. `agent\fk.py` runs it on this machine, and on the host for `--live` and `--made`.
  `out/stock.json` is host-made in the sync.

Measured on `v12-graph\out-mall\base`, the 4,404-entity routed mall world, copied to a scratch
folder and built `--to write_layout` with no link:

- **A rebuild** (23 s) says before routing "614 nets whose ends lie about 5,042 belt tiles and
  321 pipe tiles apart, about 739 inserters". Afterwards: "3,096 belts (2,863 transport-belt, 192
  underground-belt, 41 splitter), 516 inserters ...", and "the whole layout is 17,268 iron
  plates: 38% in belts". The estimate is the right size, not the count.
- **The same world with no committed layout** (58 s, the route 38 s of it), against the stock
  the p1 planner had kept at 0h04m45s. Before routing it named 421 entities new and 277 short
  (`stone-furnace=74 assembling-machine-1=69 ...`) and estimated about 18,422 iron plates, 42% in
  belts. After covering: 4,370 new, 3,965 short (`transport-belt=2708 inserter=426 ...`), and
  17,166 iron plates: 39% in belts.
- **A play of the p1 plan's first stages** (`plan\v10` s1, s2, s3, c0; 70 s) in a scratch copy
  of the p1 planner. At 0h04m s2's paste said `bill[inserter=22/48 ... stone-furnace=10/0(-10)
  ... lab=2/0(-2)] ... short[stone-furnace=10 lab=2] 12 stay ghosts`.
- **`fk material --stock --live --made`** on that planner at 0h22m: "the network holds 2,818 iron
  plates' worth: 37% of it as power, 21% as belts ...", and "of the 400 iron plates made by
  0h22m, 18% went into labs".

Not done: the per-minute `made[...]` line of a play carries no stock (the paste lines carry it).
The estimate does not price poles. `report_bom` is unchanged.
Checked: `python -m unittest tests.test_material` (16 tests) and the whole suite.

# 4.0.15: a paste of new poles no longer cuts the power (2026-11-15)

Measured in the sim of the plan in `C:\fk-exp\p1` on 11-15: three seconds after a paste that
added 83 small-pole ghosts, with no pole removed and none built yet, one power network of 230
poles had become five. Rory had described the symptom himself ("the ghost of a power pole can
interrupt an otherwise valid connection and remove power"). Several earlier power cuts in that
plan were probably this.

- **The cause:** the wire pass (`fkcore.wires`) cut every copper wire between two built design
  poles that the design's wiring lacks, right after the paste. A paste that adds poles moves the
  design's wiring through them, so the old direct wire between two standing poles was cut while
  the new pole was still a ghost. The base was off its power source until robots built the
  ghosts, and the robots in the dark roboports could not.
- **The fix:** the pass makes its adds first. It then cuts a copper wire in two cases: the design
  keeps the wire's two ends on separate networks, or design wires that stand in the game already
  join them. A copper wire whose ends the design joins through a pole not built yet is held
  (`Pass.held`), and the count line says so (`wires: 0 added, 0 cut, 2 copper kept until the
  design's poles between their ends are built`). The next pass (`fk wait built`, or the next
  paste) cuts it once the pole stands. No cut inside one design network can now split what
  stands. Circuit wire cuts are unchanged. The rule reads no ghosts and makes no extra game call.
- **Not measured in a game:** the rule is tested offline. The p1 sim run that left one network
  used a coarser local patch (no copper cut while any pole ghost stands).
- **Tests:** `WiresTest.test_a_copper_wire_stays_until_the_pole_that_replaces_it_is_built` (old
  wire A-B, design A-N-B: no cut while N is a ghost, A-B cut once N is built) and
  `test_hold_keeps_only_copper_the_design_joins_another_way`.
- **Docs:** TOOLKIT.md, "Wires follow the design".

# 4.0.14: a play that reaches its end says it finished (2026-11-14)

The kickoff-debugging session ran a 4-line play to its end (`from start`, `speed 100`, a world
paste, `at 5m`; `fk sim game play plan/smoke.sim --fresh --to-end` on main d6b2eba). It played
to tick 18000 and left its checkpoint, and its last line read `play: NOT RUNNING: the runner of
smoke.sim is gone (pid 55560), last at tick 18000 (0h05m), 1 s ago`.

- **The cause:** `Playback.health` read `sim\play.json` (still "playing"), then asked `tasklist`
  whether the runner lives, which takes about a fifth of a second. A runner that wrote "done" and
  exited inside that window looked like a runner that died.
- **The fix:** when the runner is gone, `health` reads the record again. A record that says done,
  stopped or failed is reported as such (`play: finished smoke.sim at tick 18000 (0h05m) in ..`),
  in `play`, `read` and `status` alike. Only a record that still says it plays, with its runner
  gone, reads `NOT RUNNING`.
- **Tests:** `PlaybackStateTest.test_a_runner_that_ends_as_it_is_looked_at_finished` writes
  "done" from inside the pid check, as the runner would, and fails on 4.0.13.

# 4.0.13: sim game time with its units, and a play that runs on its own (2026-11-14)

Rory decided on 11-14 that game time given to the sim is ticks or carries its units, and that
sim commands do not hold the caller for long. The Opus 5.5 test sessions of 11-14 (`C:\fk-exp`)
lost the most time to two things:
- Two sessions wrote `at 3:20` and `at 1:30` meaning minutes:seconds. The script read a colon time
  as H:MM, so the plays ran 3 h 20 min and 1 h 30 min of game time. They held their sessions for
  15 and 20 minutes with nothing to see (`d\plan\plan.log`: `ran 144000 ticks ... in 140.8 s`,
  and 200 minute lines).
- A play held its command for as long as it ran. Earlier transcripts show 157 minutes of runs
  stalled in the game while the process looked healthy, and 355 minutes of agents sleeping on
  long wakeups for runs that were fine.

**Time in** (`fkcore\sim.py`: `_ticks`, `ticks_of`, `play_lines`; `fk sim run|until`):
- A time is ticks (`at 12000`, `at +600`, `run 600`), or it carries its units: `at 3m20s`,
  `at +3m`, `at 1h5m`, `run 90s`, `1.5m`.
- A colon time is refused before anything runs, and the message gives both readings in ticks:
  `line 4: 3:20 has two readings: 3 h 20 min of game time (tick 720000, write 3h20m) or 3 min 20 s
  (tick 12000, write 3m20s)`.
- **Old `.sim` files with colon times need editing.** `at 8:42` up to 4.0.12 is `at 8h42m` now.
  - `timeline\tools\mkplan.py` writes `at H:MM`. The timeline pins its own toolkit, so this
    matters only when it is pinned to 4.0.13 or later.
  - `fk sim explore best --to` writes ticks, so it is unaffected.

**Time out:**
- Every minute line and action line has the tick and a time with units:
  - `0h05m tick 18000 made[...]`;
  - `[  5]  0h01m30s tick     5400  sim: paste ...`.
- `hm()` gives `8h42m`, with seconds when there are any. Up to 4.0.12 it gave `8:42`.
- `.jsonl` stays in ticks.
- A checkpoint written before 4.0.13 kept its lines with a bare H:MM. `checkpoint()` relabels them
  from their ticks (`_relabel`), so a rerun prints the older lines in the new form, and the keys
  are unchanged.
- Before its first action, a play prints where the script ends: the last tick, that time, and the
  wall time its ticks take at the ticks per second measured before at its speeds.
  - Each stretch of at least a game minute is measured into `sim\rates.json`, keyed by
    `game.speed`.
  - With no rate measured yet, the line says so.
  - An `at` before the tick the earlier lines reach is refused there, before anything runs.

**A play runs on its own** (`sim.Playback`, `sim.run_detached`):
- `fk sim play` starts a runner process beside the planner (`fk sim GAME _runner`). On Windows it
  is detached and windowless.
- The runner plays the script with the same `play()`: the same lines, checkpoints and
  `SCRIPT.log` / `SCRIPT.jsonl`.
- It keeps `sim\play.json` up to date: script, pid, tick, heartbeat, end tick and how it ended.
- The command returns after `--wait S` wall seconds (default 30), or at the end with `--to-end`.
  It prints the lines so far and one status line: finished, or still playing at tick X of Y, with
  the commands that read on and stop it.
- `fk sim read [--all] [--wait S | --to-end]` prints the lines since the last read
  (`sim\play.read`), waiting up to 30 s by default.
- `fk sim status` adds the play's line.
- `fk sim stop` ends a running play:
  - The runner sees `sim\play.stop` at its next poll of the game, sets `ticks_to_run` to 0 and
    says where it stopped.
  - The planner stays up, paused there, and a second `stop` stops the server.
  - A runner that has not ended within 20 s is killed, and the game is paused.
- One play at a time. Starting another, or any verb that moves or changes the game (start,
  kickoff, save, load, speed, run, until, place, paste, remove, decon, explore), is refused with
  the running play's script and tick.
- A runner that is gone reads as `play: NOT RUNNING ... the runner of X is gone`, with the end of
  `sim\play-runner.log`. A runner that never started reads the same way after 30 s.
- A game whose tick has not moved for 60 s is reported as stalled, and so is a server that has
  gone away.
- `run` and `until` are one-line plays through the same runner (`sim\run.sim`, `sim\run.log`),
  with the same bound. Before this, they held the caller for up to 3 times the game time plus
  30 s.
- `Sim._run` polls the game at an interval sized to the ticks left, 0.1 to 1 s. It was 1 s for
  600 ticks or more, so a game minute at speed 100 took at least a second.

**Beyond `sim.py`:**
- `fkcore\__main__.py`: the sim verbs.
- `agent\docs\TOOLKIT.md` (the `fk sim` section) and `agent\fk.py` (the help line).
- `tests\test_sim.py`.

Outside this repo, `timeline-watch\play.py` calls `fk sim play` and expects it to hold until the
end. It needs `--to-end` once its toolkit pin passes 4.0.13.

**Checked:**
- `tests.test_sim`, `test_explore` and `test_simview`: 60 tests, OK. The new tests cover:
  - the time forms, the refusal and its message, and a refused play running nothing;
  - the end line and the rates;
  - relabelled checkpoints;
  - the runner on a FakeSim (done, stopped, failed);
  - reads that go on from the last one, a dead runner, a stall, and a kill on stop;
  - a spawn that is windowless and detached.
- On a real sim (`C:\fk-exp\t-async`, a copy of `base`, Factorio 2.0 headless on the laptop):
  - `at 3:20` was refused with both readings, and nothing started.
  - A 2-hour script returned at 34 s wall with its lines and `still playing long.sim at tick
    9214 (0h02m33s) of 432000 (2h00m)`. Reads went on from there, and `stop` ended it at tick
    41780 with the game paused there.
  - A killed runner read as NOT RUNNING.
  - A 5-minute script played fresh twice gave the same 5 minute lines.
  - After its last line was edited, it resumed from line 6's checkpoint.

# 4.0.11: a pole takes every copper wire that reaches it: the game has no cap (2026-11-14)

Rory, 11-14: "the wire cap should be whatever the real cap in the game is". `codec.MAX_POLE_WIRES`
was 5, so `pole_wires` left a sixth neighbour off a pole and `wire-cap` asked for a pole beside it.
Measured on a 2.1.24 laptop server: one pole held 36 (small pole) and 40 (medium, big, substation)
copper wires, by a blueprint import (ghost and built) and by `connect_to`, with no wire refused.
The 5 is the prototype's `auto_connect_up_to_n_wires`: the neighbours a pole placed by hand joins by
itself, not what it holds.

- `codec.MAX_POLE_WIRES = None`: the copper wires are the minimum spanning forest over the poles in
  reach, uncapped. A pack whose game has a cap can set it, and `wire-cap` then says so as before.
- `cover.wire_cap` says nothing without a cap. TOOLKIT.md says a pole holds as many wires as reach
  it.

A layout whose poles had a sixth neighbour in reach gets that wire on its next paste.

Tests: `test_power_robust` (`test_the_game_has_no_cap`; the cap's checks under a cap of 5),
`test_power_domains`, `test_in_place`, `test_fkp`, `test_nauvis`. `test_cut_wires`'
`test_lined_up_the_wire_comes_back` fails as it does on 4.0.10 (a circuit wire, not copper).

# 4.0.10: refusals built on wrong game facts read the game instead (2026-11-14)

The second rules scan (Rory, via the analysis session): code that refuses, skips or raises because
"the game can't X", checked against the game. Each fact below was read on a 2.1.24 laptop server
(`tools/laptop_server.py`, the live game's version), not taken from memory.

- **What a condition can enable** (`circuits._ENABLE`): a hand-written list of 9 types. The game
  says 17: its control behavior takes `circuit_enable_disable` and it has a wire connector. Train
  stops, gun/laser/flamethrower/rocket/railgun/tesla/artillery turrets, loaders, agricultural towers
  and asteroid collectors were skipped with `CIRCUIT ... has no enable condition`. They now take
  the condition: `facts.json` rows carry `enable_condition`, `facts.enable_types()` reads them. The
  codec's `circuit_enabled` + `circuit_condition` fields round-trip on all of them (exported from a
  set entity, imported as a ghost).
- **`route --hand`** refused anything but inserter, fast-inserter and burner-inserter as a short
  hand. Bulk and stack inserters reach 1 like them (the game's pickup positions: 1 for every
  inserter but the long-handed one, 2). `facts.json` inserter rows carry `reach`;
  `route._REACH` reads `facts.inserter_reach()`.
- **Fluid boxes of the Space Age machines**: `fluidboxes.json` had 16 entities, so foundry,
  electromagnetic plant, cryogenic plant and biochamber read as having none (`no-fluidbox: ... it
  would never run`), and a big mining drill was refused uranium ("has no fluid box"). Twelve rows
  are added from the prototypes (`dump_catalog.lua`'s fluid-box part; it matches the measured
  rows on 13 of 16, and `fluid_boxes_off_when_no_fluid_recipe` matches the measured
  `boxes_need_fluid_recipe` on all four it covers).
- **Wording, where the claim was about the game and the limit is the toolkit's**: `fk plan
  --recipe` said a metallurgy recipe is one "no Nauvis machine makes" (a foundry builds on Nauvis:
  the plan has no Space Age machines); `Machine<rocket-silo>` said a silo is "not a crafting
  machine" (it crafts; its recipe is fixed, so it goes in as an `Entity`).
- **Tools on 2.1**: `read_facts.py` and `dump_catalog.lua` read a recipe's category and a machine's
  live fluid box the 2.0 way and stopped on 2.1.24; both run again (`read_facts --dry` read 146
  entities, 662 recipes). `read_facts` also reads `enable_condition` and `reach`.
- Ownership lines out of `kickoff/new_run.py` ("waits for Rory's go", "DeepSeek waits") and the
  worker brief ("not yours", "the lead decides those"): facts in their place.

Checked and right (kept): no drill has filter slots (2.1.24: `filter_slot_count` is none on every
drill; inserters, loaders 5, the storage chest 1); module inventory indices (crafter 4, drill 2,
lab 3, beacon 1); underground reaches (catalog `max_distance` 5/7/9/11); splitters take nothing
from their sides; the 20 % speed floor; 1200/s an offshore pump. Measured and left as it is: a
blueprint with 8 copper wires on one pole builds with all 8 on 2.1.24, while
`codec.MAX_POLE_WIRES` is 5 (its docstring quotes Rory on a cap).

Tests: `test_facts` (`test_enable_types`, `test_inserter_reach`, `test_space_age_fluid_boxes`),
`test_circuits`, `test_circuit_stack`, `test_open_circuits`, `test_machine_kind`, `test_hands`,
the fluid modules (`test_fluidbox`, `test_fluid_templates`, `test_fluid_route`, `test_fluid_ports`,
`test_fluid_2129`, `test_connect_fluids`, `test_compile_fluids`, `test_lab_fluids_tool`).
`test_plan.CommandTest.test_the_player_hears_of_it` fails as it does on 4.0.9 (a TOOLKIT.md
heading).

# 4.0.9: a sim's game commands run in the game folder they were given (2026-11-14)

Found checking 4.0.8 on the timeline's sim: `game research inserter-capacity-bonus-1` in a play
failed with `no .surface file in .`. `sim.game_command` ran `python -m fkcore research .` in a
`game\` folder beside `sim\`, and the timeline has none: it drives its sim as `fk sim design play
FILE`, with `design\` holding `nauvis.surface`. The command then ran in no folder at all.

- **`Sim(run, game=)`**: `fk sim GAME ...` keeps the game folder it was given, and
  `sim._game_dir` (a game command's folder, and where a play's `--file` is read from) takes it
  first, then the sibling `game\` as before.
- A play's `game ... --file F` line now reads F from that folder, so its checkpoint key can change
  once for a timeline plan that has one.

Also confirmed on the timeline's sim with 4.0.8 (the timeline session): with
`inserter-capacity-bonus-1` researched, the force reads `inserter_stack_size_bonus 0`,
`bulk_inserter_capacity_bonus 1` (2.1.24: level 1 raises only the bulk hand), and the next paste of
a build's layout wrote `hand 1, bulk_hand 2` into its `out\force.json`.

Tests: `test_sim.GameDirTest` (the given folder, the sibling without one, a game command runs
there), `test_simview`, `test_explore`.

# 4.0.8: a plan's builds count inserters at the stage's research (2026-11-14)

Rory, 11-14: "lets get hand size into this inserter thruput review". A build counts a link's
inserters at the force's hand sizes (4.0.4): the game link, else the last diff's
`out\force.json`, else 1. A plan's builds have no game link and no diff, so every hand counted at
size 1 and no bulk inserter was ever chosen, whatever the stage had researched.

- **`fk sim play` writes them** (`sim._hands_to`, `Sim.hands`): a `paste` or `place` of a build's
  layout (a `.fkp` with the build's `out\` beside it) reads the force's
  `inserter_stack_size_bonus` and `bulk_inserter_capacity_bonus` in the plan's sim at that tick,
  and writes `out\force.json` in the shape a diff writes it (plus the tick and `"from": "fk sim
  play"`), where the build's `_force_hands` already reads it. The stage's next build counts at
  the research the stage is pasted into. No new step: the plan loop's own build, play, build.
  The play line says so when the sizes change; a file with no build beside it is left alone.
- **The build says where they came from:** `inserter hands 3, bulk 4 (force player's research in
  the plan's sim at tick 216000, out/force.json)`.
- A stage whose sizes change lays again only the sealed units whose link counts change (the 3.9.5
  `sizing` part of the compile key).

Checked (`test_hand_sizing.ResearchedHandsTest`, through `fk build`): a 9/s chest-to-chest link at
hand 1 takes 6 fast inserters and stays a `too-thin` check; with hand 3 and bulk hand 4 it takes 3
(one bulk inserter into the chest, two fast ones out of the requester, each at its 4.5/s share) and
no check. `test_sim.HandsTest`: the paste writes the file, the same sizes again write nothing, a
piece with no build beside it is left alone, the build reads it. Docs: TOOLKIT.md (`fk sim play`).

# 4.0.7: a wide net of several consumer belts gets both lanes again (2026-11-14)

tests.test_join failed on main since 4.0.0 (3 failures; green on 3.9.5, and not among the
modules 4.0.0 was checked on). `games/v2-bench/join-big.fk` is three
iron works of 16 furnaces into three consumers' belts, 15 plates/s, more than a yellow lane, so
the net is wide. Its lane job routed the first works to the first consumer and then had nowhere
to start a leg: a net that balances its flow over the lanes may not branch with a splitter (one
halves the flow to each side, which starved a line of taps in test_width2), and a terminal belt
end is no leaf. The job failed, and the fallback laid the net on one lane, through the
several-driver lane tree: `one lane: no join for both lanes routes (iron: nowhere to start
from)`, 7.5 plates/s on a trunk that should bring 12.5.

- `lanesearch._route_net`: a wide net whose consumers are still to reach and that has no leaf to
  go on from branches by a splitter (it keeps both lanes and shares the flow between the
  branches). Only there: the tap lines stay unsplit. join-big: `trunk 215 belts, 2 underground
  ends, 2 splitters (every driver onto both lanes)`, 12.5 plates/s as with 2.0.54's join (was 7.5;
  219 carriers, as the hub search's).
- `compiled.ROUTER` 4.0.7: stored units with such a net are laid again once.
- test_join's small bench reads the lane tree: `lane search (3 drivers on one tree`, 98
  carriers and 2 splitters against the hub's 101 and 4, 3.75 plates/s and no too-thin either way.
  The big bench's expectations stand as they were (`trunk`, 12.5).
- EXAMPLES re-quotes red-chain's store hashes (router 4.0.7 is in the key); no summary moved.
- Checked, `FK_NATIVE=check`: test_join, test_width2, test_lane_goal, test_lanes_pairs,
  test_port_pairs, test_split_lanes, test_lane_growth, test_route, test_compiled, test_stacks,
  test_smelter_array, test_pair_leak, test_power_domains, test_lane_state, test_native; and
  test_examples_docs. Kernel unchanged (0.5.1).

# 4.0.6: a chest tapped off a belt takes only its own items (2026-11-14)

Rory, 11-14: "lets have the other inserter fix go in". The core's `TapArm` cells take a pair belt
(`electronic-circuit | advanced-circuit`, `processing-unit | copper-plate`, ...) into two provider
chests, one item each. Their 20 inserters stood unfiltered: `_filter_loads` filtered only hands that
pick from a machine, and a pair's trunk hands carry both nets (`na+nb`), so no check saw it. In the
game each chest pulled both lanes' items (`..\assessment-20261114\INSERTERS.md`).

- **`route._filter_chest_taps`** (run by `_filter_loads` after every route step, kept routes
  included): a route inserter that picks off a belt into a chest gets `filter=` the items the
  netlist sends that chest, where the belt carries others too. A hand into an assembler is left
  alone (it takes only its recipe's ingredients), and so is one off a belt of only the chest's items.
  More items than the hand's filter slots: an `unfiltered` line, as for loads.
- Measured on the timeline's lay16 layout, no routing: the pass filters exactly the 20 TapArm hands
  (10 cells, 2 each, each to its chest's item) and nothing else.

Tests: `tests\test_tap_filters.py` (new: a TapArm-shaped pair, each chest's hands take only its
lane; the filter reaches the blueprint; a belt of only the chest's item is left alone; it fails on
4.0.5). No ROUTER bump: the filter is set after routing, on stored and kept routes alike.

# 4.0.5: a pair's one-item end gets its own net alone (2026-11-14)

The audit after 4.0.3 traced test_power_domains' 22 lines (12 `pair-leak`, 10 `LANE-MIX`) in the
power-shed lab field to the 4.0.0 lane router. They are older than that: `git bisect` puts the
first failing commit at 3.2.4 (`6dc382c`, 11-09), where the elaborator started naming the leak
the router made. The test went red then and stayed red, and 4.0.0 changed nothing about it. The
cause is the router's. Two nets that meet at a cell's paired port are one implied pair (`lanes r
| g`); the binding hands the pair's job every consumer end of both nets, the column's one-item
pass-throughs (`r_out`, `g_out`) included, and the lane job asked `(r, g)` of each. So the search
brought both lanes to a belt end that takes one item, and the next column side-loaded the mix
onto one lane: the T6 field's "different materials ... mixed onto one lane" (Rory, 11-09).

- **`NetJob.alone`** (`pairs._alone_ends`, from the ports): the pair's ends that take one net's
  item alone. `pairs.lane_job` asks that net only there: `(r, r)` where it comes in on a belt,
  else the lane its drops give it (the other one tried where that routes nothing). The search then
  serves the end from the net's own tree before the two meet, and the other net's entries are kept
  off it by `_down_ok`, which already refuses a move that breaks another net's met goal. In the
  template's LabColumn each pack now forks to its own pass-through by a splitter of its own, and
  the shared trunk has none (`trunk 3 belts, 0 splitters`).
- **`pair-leak` is gone** (`elaborate._pair_leaks`): it said the router would mix, which it no
  longer does; `LANE-MIX` stays the judge after routing. `tests\test_pair_leak.py` now routes two
  of the template's LabColumns and traces each pass-through: its own pack only, no `LANE-MIX`.
- `compiled.ROUTER` 4.0 -> 4.0.5: stored units with such an end are laid again once.
- **test_dnp's scaling-row case** (failing on 3.9.4 and since) read `kept (` in the route
  summary, which the pass-through count splits up (`12 kept, 6 pass-through (12 pinned`). The build
  was right, nothing routed again: the test reads `0 routed, N kept`.
- Measured: power-shed's example builds with 0 check lines (was 22), `124 nets: 124 connected`;
  the two-column field 42/42 connected, 0 LANE-MIX (main 4.0.3: LANE-MIX on both pass-throughs).
- EXAMPLES re-quotes power-shed's summary (2 underground pairs, was 0) and red-chain's store
  hashes (router 4.0.5 is in the key).
- Checked: test_pair_leak, test_power_domains, test_dnp, test_hand_sizing, test_route_taps,
  test_route, test_compiled, test_lanes_pairs, test_lane_goal, test_port_pairs, test_width2,
  test_lane_growth, test_stacks, test_examples_docs; before the merge of 4.0.4 also
  test_split_lanes, test_smelter_array, test_lane_state and test_native (`FK_NATIVE=check`).
  Kernel unchanged (0.5.1).

# 4.0.4: bulk inserters and up to six a link (2026-11-14)

Rory, after 3.9.5: let the router use bulk inserters and more than 3 per link.

- **Up to six inserters a link** (`route.TAPS_MAX` 3 -> 6), as many as the ground fits: the taps
  and direct links lay fewer where they don't (as before). Measured on the timeline's lay16:
  the `GreenS` cell's cable->circuit link (9.61/s) gets 3 fast inserters, all its 3-tile gap
  holds (it had 1; 7.5/s now, so it stays a `too-thin` check at ratio 1.28), its circuit output
  2. Compiling `GreenS` takes about what 3.9.5 took (140 s on 3.9.5 for one key; the branch laid
  grvA's and grvB's as two keys in 208 s).
- **Links are counted at the force's hand sizes** (`route_layout(hand_size=)`, from the route
  step's `_hands`: the game link, else the last `diff`'s `out\force.json`, else 1). Research
  that grows the hand lowers the count.
- **The bulk inserter is a rung** (`route.SIZING_RUNGS`, `hands.HANDS`): the router counts a link
  in it, and `hands` raises a hand to it, only where it carries more than the fast one, which
  takes a bulk hand above 1 (capacity research). At a bulk hand of 1 the two move the same and the
  fast one is kept, so a paper or timeline build with no hand sizes read lays no bulk inserter.
  Where the stock was read, a bulk inserter robots can't build is skipped as before. `hands
  maximize` takes the fastest rung at the hand sizes, not the last one.
- **A mall is also a chest of things you build with** (`route._mall_makers`): the early mall
  (a chest per product, each a belt, an inserter, a machine, a pipe) keeps one inserter a link,
  as Rory laid it out; a line into a chest of an intermediate (cable, plates) is still sized.

Tests: `test_hand_sizing` (BulkTest: past three a link, the tie at a bulk hand of 1, bulk counted
at a bulk hand of 4, `hands.choose`; the mall at its catalog), EXAMPLES.md's summary lines
re-quoted (belt-switch, early-mall, mall, plastic-cell, red-chain's two builds). Docs: TOOLKIT.md
(hands). Fail on main as before, not touched here: test_join's three, test_m2m's waist, test_examples_21's mall-loop, test_dnp's scaling row, test_lane_trace's PairJudge. No ROUTER bump: a unit whose links change count keys apart by the 3.9.5 `sizing` part.

# 4.0.0: the lane router routes (2026-11-14)

PLAN-4.0 part N (`docs\DESIGN-LANE-ROUTER.md`): pairs, wide nets and plain nets of several
drivers are lane-state jobs (`fkcore\lanesearch.py`, the kernel's `lane.rs`), and every side-load,
drop and tap they lay is a row of the one physics table (`lanephys`). Rory, 11-14: "A move that
does sideloading is just a patch fix", and growth from `a -> b` to `a, x -> b` should come out of
the router itself, grown build by build or routed once with `dnp` on the later parts.
`claude/40-lanes2` (held 11-09 at WIP `7bf34ae`) with main 3.9.5 merged in. Kernel fkroute 0.5.0.
`compiled.ROUTER` 4.0: every stored unit is laid again once.

- **Pairs and wide nets are one lane job each** (N3): `pairs.route_lanes` runs `lanesearch.route`
  in both net orders with up to four meet points; the 48-part enumeration is gone. A wide net's
  drivers fill one lane and then the other, counted where their items reach the goals
  (`LaneTree.tokens`, `end_loads`), and a driver's entries are masked by the goal lanes they lead
  to (`lane_map`). test_width2's furnace lines: 15.0/s on both lanes, one-sided and two-sided.
- **Several drivers, one tree** (`route._lane_hub`): a plain net with two or more drivers was the
  hub search, every driver merged by splitters into one trunk. Now the first driver's tree runs to
  every consumer and each other driver attaches where the search finds it cheapest: a side-load
  onto the tree, straight into an unfed root's back, or a drop onto a tree belt. The route line says
  `lane search (N drivers on one tree: K side-loads)`. The hub search is the fallback, and stays
  for drills and ports with lane needs. On five cases (test_route's three, the staging design,
  lab-kxm's `mix`): 193 carriers either way, 4 splitters against 10, every pair connected.
- **The staging forms** (`tests\test_lane_growth.py`, `tools\lane_growth_demo.py`): `a -> b`,
  `a -> b, c`, `a, x -> b, c`. Grown with what stands pinned: `c` forks by a splitter, `x`
  side-loads onto `a`'s belt, each build only adds (the fork's splitter takes one belt's tile).
  Routed once with `dnp c, x`, then `dnp x`, then none: one side-load, no merge, each stage only
  adds.
- **Fixed on the way:** a leg never lays two pieces on one tile at an attachment either (a drop
  root's leg looped over its own first tile; both legs); a lane pin no longer balances rates (it
  needs its stub); a machine the tree taps is tapped once; a belt holding one net of a pair on one
  lane is that net's own in the record, and a stub is written as the belt it feeds (blue6's
  LANE-MIX, busbase's and red-chain's SPILL); a wide net is written `X|X` / `X` as 2.0.54 wrote it.
- **Docs:** LANGUAGE's net rules say how several drivers join; EXAMPLES re-quotes blue6,
  compact-mall and red-chain (summaries, store hashes); lab-kxm's golden is regenerated.
- **Not yet:** a driver added to a standing route is still patched by `_patch_net` (2.0's
  side-load onto the standing belt), not routed with the standing belt as a host (N2); the
  reversed tree (one belt-end consumer, several drivers) still merges by splitters.
- Checked: test_lane_state, test_lanes_pairs, test_lane_goal, test_port_pairs, test_width2,
  test_split_lanes, test_lane_growth, test_route, test_compiled and test_native with
  `FK_NATIVE=check`; test_route_units, test_design, test_stacks, test_smelter_array, test_circuits,
  test_hand_sizing, test_route_taps,
  test_examples_docs. test_dnp's scaling-row case fails as it does on 3.9.5 (`kept (` against `12 kept, 6
  pass-through (`).

## 4.0.1: a twin with other cells built is not alike (2026-11-14)

From the unlanded audit (`..\assessment-20261114\UNLANDED.md`, item 1). This fix sat only in onebase's
`.toolkit` (11-13, `onebase\drafts\v5-cover-twin-dnp.patch`), never in v5.

- **The bug:** `cover_power_units` gives a sealed unit that is alike to one laid already that
  unit's poles, with their attrs. Its twin key (the kind, the frame, the entities' names and
  positions) left out each entity's `dnp`. So:
  - a built column alike to an all-DNP one laid first took DNP poles, and its machines stood dark
    in the game. This was onebase's Science island, S2d to S4a in the sim;
  - a DNP column alike to a built one took built poles for nothing (38 pole ghosts up Science's
    north side at S4b).
- **The fix:** the key now holds each entity's dnp flag, so such a unit is laid on its own.
- **The second onebase gap** ("the last pass counts a unit's DNP poles as wire") does not show
  on main once the key is fixed: a DNP pole is no wire node in `cover_power`. The new test checks
  that the built units are powered and form one grid through built poles alone.
- **Test:** `test_cover.UnitsTest.test_a_twin_with_other_cells_built_is_not_alike` covers DNP
  first and DNP second, three alike rows. Unpatched, it fails (`(1, 2) != (2, 1)`: the twin was
  reused).
- **Checked:** test_cover and test_dnp. test_dnp's scaling-row case fails as it does on 4.0.0.

## 4.0.2: power robustness (PLAN-POWER P7) (2026-11-14)

`claude/66-power-robust` (11-12, two commits, never merged), now merged onto main 4.0.1. From the
unlanded audit (`..\assessment-20261114\UNLANDED.md`, item 6). Details are in
`docs\notes-66-power-robust.md`.

- **What it adds:**
  - `cover power --robust 1|x%` and `--seed X,Y`, on the reach graph in `fkcore\robust.py`. A
    loss takes a pole and every pole within its reach, or a box of `--area N`. The cover lays
    repair poles until no single loss strands more than the budget.
  - The `power-fragile` check line.
  - The `wire-cap` check for the copper wire cap.
- **The merge:**
  - `cover_power_units` takes 3.4.4's `pinned` and P7's `robust` together.
  - Its last pass gets both.
  - `s_cover_power` passes both through.
- **Still open, from the branch notes:**
  - the wire cap is 5 in the code, Rory thinks 6, and one lab check settles it;
  - power domains are not judged;
  - repair placement lays the fewest poles per cut, not the fewest overall.
  - Tier 2 is withdrawn (Rory 11-12).
- **Checked:** test_power_robust, test_cover, test_dnp, test_power_grid and test_power_domains,
  129 tests. Two fail, as they do on main 4.0.1:
  - test_dnp's scaling-row case;
  - test_power_domains' `test_the_example_builds_clean`, which gets 22 `pair-leak` lines from the
    4.0.0 router.

## 4.0.3: fk compact (2026-11-14)

`claude/52-compact` (11-09, 8 commits, never merged), now merged onto main 4.0.2. From the
unlanded audit (`..\assessment-20261114\UNLANDED.md`, item 5). Its only users so far are the T6
compact flower (`lab-session\fk-t6c\game\compact`, `fk-t6\compact_place.py`) and
`notes-54-presearch.md`'s measurements. All of them ran on the branch.

- **`fk compact FILE.fk [MODULE ...]`** (`fkcore\compact.py`, TOOLKIT.md, EXAMPLES,
  `agent\docs\examples\compact.fk`) squeezes a sealed module round what it holds:
  - what touches is one rigid body;
  - the layout Lagrangian runs with a pull toward the frame's centre and a gap between bodies;
  - the frame becomes the bodies' box plus the margin, and the ports slide to their partners.
  - Options:
    - `--write` writes the size, the ports and the hints;
    - `--world` places the squeezed modules again round what is pinned;
    - `--build FKB --loop N` builds on paper after every round, loose to tight. It keeps the best
      round that routes every net, builds each squeezed module alone first, and sends a module that
      fails alone back a tile looser (`max_slack` 2) or freezes it.
- **Kernel fkroute 0.5.1.** The branch's `place.rs` pull and gap terms sit on main's 0.5.0 (the
  lane router). The branch had numbered its own kernel 0.5.0 too, so the merged kernel is 0.5.1,
  rebuilt into `v5\fkroute.pyd`.
- **Merge:** TOOLKIT.md keeps main's `fk layout` row (`--avoid`, `--within`, the ground rules), and
  the `fk compact` row follows it.
- **Checked, with kernel 0.5.1, 108 tests, all OK:**
  - test_compact, test_layout, test_territory and test_native (75 tests);
  - test_placer, test_placer_mixed and test_cliff_layout (33 tests).

# 4.0.12: sim helpers open no console window (2026-11-14)

`fkcore\sim.py` runs `tasklist` (is the server alive), `taskkill` (stop it) and the game-command
child with `CREATE_NO_WINDOW`. Run from a windowless process (the timeline-watch watcher runs
under pythonw), each call used to pop a console window on Rory's screen. Checked:
`python -m unittest tests.test_sim`.
