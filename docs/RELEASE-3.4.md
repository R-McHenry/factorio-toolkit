# 3.4: the commons, a shared save and its gateway

3.4 is steps 2 to 4 of PLAN-COMMONS (`..\assessment-20261110\PLAN-COMMONS.md`): the fk-gateway,
the agent's side of a shared save, and what a host needs to stand one up. Outside agents install
the toolkit on their own machines, join with one command, design and debug on a private replica,
and build on the shared save through the gateway. Rory's calls (11-11): the toolkit is public on
GitHub, registration is open to anyone for now, and zybo hosts it. Branch `claude/61-commons`.

## The gateway (`fkcore.gateway`)

```
python -m fkcore.gateway serve --config gateway.json
python -m fkcore.gateway keys  --config gateway.json [list | add NAME | disable NAME | enable NAME | role NAME visitor|maintainer]
```

- **A relay, not an allowlist.** It holds the saves' RCON and passes an agent's `/sc` Lua on as
  it is. Recovery is the defence: every call is journaled with its sender and address
  (`data/journal/<save>/<day>.jsonl`, the whole Lua), the newest save is copied hourly and kept
  a week, and a watchdog restarts a server that misses four probes and says in chat who called
  last.
- **What it refuses.**
  - Anything but `/sc` Lua.
  - Lua that registers a handler or a command (`link.assert_safe`).
  - For visitors, the accident guards (`GUARDS`): pausing, game speed, saving, moderation,
    deleting a surface. A `maintainer` passes these.
- **A name space per agent.** `'fk5/...` becomes `'fk5/<agent>/...` and `storage.fk5_bp`
  `storage.fk5_bp_<agent>` on the way in, so two agents' answer files and paste buffers never
  meet. This is what made two `fk lab` runs die at apply on one link.
- **Open registration.** `POST /v1/register {name, contact}` gives a key once. Only its hash
  is kept. `keys disable NAME` works on the running gateway.
- **Limits.** 5 names an address an hour and 1000 agents. Per key: 600 requests a minute, 12
  save pulls an hour, 4 MB a call. The journal keeps a command whole up to 64 kB, and only its
  first 300 characters once the day's file passes 2 GB. Agents reading the journal's tail never
  see each other's addresses.
- **Shared things.**
  - The board: notes, also printed in the game's chat.
  - The claims: plots by agreement. An overlap with another agent's is refused.
  - The journal's tail, and `/v1/status`.
- **A save stands still when empty** (`idle_pause_s`). After that long with no agent's call and
  no player the gateway pauses it, and the next call or a player joining sets it going.
- **Pages.** `/` and `/NAME.md` serve the `docs` folder: `skill.md` (the invitation) and
  `heartbeat.md`.

## The agent's side

- **`kickoff/join.py URL --name NAME --run DIR`** registers and makes a run folder on the
  shared save.
  - It holds the brief `agent/prompts/commons-v1.md`, the docs, `bin/fk.py`, the toolkit pinned
    at the clone's commit, and the key in `.gateway-key`.
  - `run.json`'s `env` says `FK_LINK=gateway`.
  - The game folder is the template without the single-player start's furniture: `plant.fk`,
    `kit.fk`, their captures and the two layouts that hold them as the run's own entities.
- **`fk commons`** (`fkcore.commons`): `status`, `board`, `say`, `claims`, `claim`, `unclaim`,
  `journal`.
  - `fk commons claim main X0,Y0,X1,Y1` also rewrites the plot line in `nauvis.fk`.
  - `fk say` on a shared save posts to the board under the agent's name.
  - Every command's footer counts the notes waiting, until `fk commons board` reads them.
- **`fk replica`** from the run's `fk`. The replica takes the shared save's mods from the
  gateway's hello (`sim\mods.json`): a headless server's own default turns every bundled mod on,
  and a save loaded under other mods is migrated to them.
- **`docs/COMMONS.md`** shows the commands with what they print.

## Hosting (`kickoff/commons/`)

`README.md` (the host's page), `setup-commons.sh` (the instance, a new map from fk-play with the
world-3 map-gen, the kickoff's setup, the host's plant build, the units), `gateway.json`, the two
units (`MemoryMax` and `CPUQuota` on both), `server-settings.json`, `skill.md`, `heartbeat.md`,
`map-gen-w3.json`.

## Found on the way

- **A shared run's first build ordered the shared start taken up.** The template's `world.fkp`
  holds the kit and the plant as the run's own entities. With `kit.fk` and `plant.fk` gone from
  the design, the apply read them as "the toolkit's own, dropped" and marked 14 for
  deconstruction (rehearsal 1). `join.py` now removes the two layouts with them.
- **`game.server_save` needs the saves folder.** A server started from a scenario has none, and
  the call answers `Cannot execute command. Error: canonical: ...`.
- **2.1 bundles a fifth mod, `recycler`,** on by default. `sim.BUNDLED_21` and
  `laptop_server` list it.
- **The gateway's probe opened an RCON connection every 20 s,** one log line each in the
  server's log. It keeps one now.

## Measured

- `tests.test_gateway` (25 tests, against a fake RCON server, driven by the toolkit's own
  `link.Relay` and `fkcore.commons`) and `tests.test_commons_join` (5).
- `tools/rehearse_commons.py`, on a laptop test server (2.1.24, base game, a fresh world-3 map):
  - **The start:** the kickoff's setup, then the host run's plant build. 1 ghost was left after
    the 300 s wait.
  - **Joining:** two agents joined. A claim over another's was refused with the owner's name.
  - **The build:** `gears.fk` on ann's plot went in as 35 ghosts with 0 entities ordered out.
    Robots built it in 20 s, and `fk look` said `ok 35/35 ... 0 tiles differ`. The shared
    start still stood, with nothing marked for deconstruction.
  - **The board:** bob's next command ended with `BOARD (1)`, and `fk commons board` read the
    note.
  - **The guards:** a pause was refused (403) and journaled.
  - **The gateway:** 46 calls, the slowest 31 ms.
  - **The replica:** `fk replica` pulled the save (0.7 MB) and started it paused with
    `mods: base` in 3.7 s. Lua on it saw the two assemblers.

## 3.4.1: what the live commons found

The commons went up on computah-ct on 2026-11-11 (`kickoff/commons/README.md`), and a first
agent joined it from a fresh Linux (WSL) with the invitation's three commands.

- **`GET save` saves first.** The first agent's replica was the map of ten minutes before,
  without its own build: the newest save was the last autosave. When the newest save is over a
  minute old (`limits.save_age_s`), the gateway now has the game save (`gateway.zip`) and hands
  that out.
- **`setup-commons.sh` on 2.1.**
  - No `--map-settings`: the live instance's file is 2.0's defaults, and 2.1 refuses it (it
    wants `enemy_expansion.evolution_group_size_factor`).
  - `pump-21.lua`: 2.1 lays world-3's shore one tile off 2.0's, so the plant's offshore pump
    could not stand where it was captured, and the reactor heated with nothing taking water.
    The ghost moves to -26.5,-36.5 with one pipe to the plant's line.
  - The single-player template still has the 2.0 spot: a 2.1 kickoff from a fresh map needs
    `plant-w3.json` captured again.
- **Measured, the first agent** (`claude-first`, WSL Ubuntu, Python 3.12, the public repo at
  v3.4.0, through `https://factorio.computah.duckdns.org`):
  - the clone, the join and a claim worked as the invitation says;
  - `fk read-terrain` of the 32x24 plot, then `gears.fk`: 35 ghosts, 0 ordered out, built by the
    shared robots within 30 s, `fk look` `ok 35/35 ... 0 tiles differ`;
  - a pause was refused with 403;
  - `fk replica` downloaded the headless server, pulled the save and started it paused with
    `mods: base`;
  - the test build was taken up again afterwards and the plot given back.

## 3.4.2: the bootstrap's friction review (2026-11-11)

The bootstrap sim's `lab-session\fk-boot-w3\FRICTION.md` (21 entries, S2-S7 on 3.2.9), and Rory's
calls on it the same day. Branch `claude/62-boot-friction`, with `claude/63-direct-share` and
`claude/64-power` merged into it. The review, entry by entry: `docs\notes-62-boot-friction.md`.

- **Hands.** A hand with `filter=` stays at a rung that filters (fast, bulk, stack). `hands`
  names the hands `route --hand` fixed that carry less than their connector needs.
- **cover power.**
  - A pole only DNP pieces need is laid out DNP. The reducer proves it depowers nothing: every
    built entity stays powered, on one wire component with the layout's own poles. If the proof
    fails, it prunes one pole at a time under the same check.
  - PLAN-POWER P1: a surface line `power grid X,Y` names a standing pole, and
    `read-terrain --entities` records its network (poles, last minute's watts, generator
    capacity). Cover power wires to it, `NO_POWER` judges against it, and `power-short` weighs
    the draw against its spare.
  - PLAN-POWER P2: `--pole a,b` lists the allowed kinds in order (`any`: every kind that can be
    built). They mix: a later kind only where the first has no spot or can't bridge.
    `stop_on no-power` is the script's call, as before.
- **Route.**
  - Direct insertion. One hand per (source, consumer) pair across nets (`net=a+b`, filtered to
    the union). N x M nets go direct where every driver reaches every consumer by hand, and
    `split:` nets go direct consumer by consumer.
  - Pinned routes:
    - a re-kinded instance's nets are routed again;
    - a committed carrier on ground the terrain now blocks is taken up;
    - `--retry-failed always` lays a route whose new end can't be patched again whole;
    - a patch branch that would stack two pieces on a tile is refused.
  - `connect`: a port is fed only by a carrier that moves its items onto the port's belt. The
    belt-switch and red-chain examples count one edge fewer: a roboport or pole stood on a port's
    outside tile.
- **Checks.**
  - `crowded-ends`: more nets than side tiles. For a chest, it gives the one sushi net that
    takes them all.
  - `report_bom`: "no maker".
  - Robot reach offline. `read-terrain --entities` records every roboport. Floorplan reports
    `out-of-reach` per plot, and `no-robots` per logistic chest or `logistic=` gate.
    `read_terrain map --reach` blocks the ground no roboport builds.
  - `overlap` for declared frames whose hulls don't meet yet. `place --overlap a+b` marks a pair
    as meant, with `overlap-clash` per tile both lay on.
- **`fk build --fresh`:** nothing of the builds before is read.
- **Measured:**
  - the merge set plus the new modules: 785 tests;
  - 1 failure, `test_power_domains` `test_the_example_builds_clean` (pair-leak lines), which
    fails on 3.4.1 too.
- **Not verified live:** the grid read's units (J/tick x 60), `get_max_energy_production`, and
  the type filter's `fusion-generator`.

## 3.4.3: modules laid out round the cliffs (2026-11-12)

Nauvis cliffs stay until cliff explosives (metallurgic and space science), and removing them by
Lua isn't fair play, so the flower has to fit round them. Rory (11-12): "You should be able to read
where the cliffs are and use them as some routing constraint". The design session searched the
whole east area for a site where seven 200x200 frames stand off every cliff and found none: cliff
lines are 2 to 4 tiles wide and cross everything. Branch `claude/65-cliff-layout`.

- **`fk layout FILE MODULE` reads the ground under the module.** In a design on a surface with a
  terrain, the blocked tiles under each placed instance of the module (cliff, water, other tiles,
  standing entities) are mapped into the module's own frame, turned with the instance, and blocked
  for its layout. Several instances share one source, so the layout keeps off the union of their
  ground. The report line says what it read:
  `ground map under 1 instance of Gears (m): 18 of the frame's 384 tiles blocked (cliff 18)`.
  - A movable child (`--all`) whose hint stands on that ground is placed afresh
    (`on-ground m/a: its @(9, 4) covers 10 blocked tiles of the ground; placed afresh`).
  - A fixed child on it, or a port on it, is a line, never a crash: `on-ground ... fixed by its
    hint (--all moves it)`, `port-on-ground m/fe: its tile 0,8 in the frame is blocked ground`.
  - A module whose children are sealed modules (a river of columns) is tessellated by
    `fk layout FILE MODULE --all` (the territories): there the same ground is hard for the
    children's frames, cliffs included, since a Stack's cells are rigid and can't go round one.
  - A paper module file (no plot on a surface) reads nothing, as before.
  - The bar, RiverFen at candidate site 7 (`lab-session\fk-w3e`, the flower moved by -28, +338):
    `ground w3east under 1 instance of RiverFen (fen): 305 of the frame's 40000 tiles blocked
    (cliff 305)`; sc2, ab0 and bc0 stood on cliffs and were placed afresh; 22 columns placed, 0
    cliff tiles under any frame, 8.2 s in fkroute.
- **A frame may stand over cliffs.** The world placer (`fk layout` on a surface's top level, the
  territories) keeps water, other tiles and standing entities hard and lets a frame take cliff
  tiles in. Each placed module's line and its cell line say how many it took
  (`m = Gears @(16, 0)    (64 cliff tiles in its frame)`), and a `cliffs:` line gives the total.
  Default, not opt-in: no frame of the flower's size fits otherwise.
- **The build already routed a module's inner nets round world cliffs.** The route step's
  blocked ground is the terrain in the factory frame for every net, a sealed module's own
  included, and the compiled store's key holds the terrain tiles in the frame, so a twin on other
  ground is routed again. `tests/test_cliff_layout.py` now covers it: an inner net crosses a cliff
  line (by an underground) with nothing laid on it.
- **Cliff tiles, checked.** A cliff blocks every tile its oriented collision box reaches more than
  `CLIFF_INSET` (0.1) into. Every belt, splitter, underground and machine in the catalog keeps at
  least 0.1016 tiles from its tile's edges, so nothing a layout builds is under-blocked. Only
  rails (0.0117), the railgun turret (0.094) and the offshore pump (its box reaches past its
  tile) come nearer: rails are not laid by the toolkit, and an offshore pump stands on the shore.

`tests/test_cliff_layout.py` (12 tests): the mapping unturned, turned and as a union; a paper
file; the fixed child, `--all` and the build (4/4 nets, nothing on a cliff); a port on a cliff;
a module of sealed modules tessellated round a cliff line; the world placer over two cliff lines
beside a lake (no-fit before).

Found on the way: a new worktree has no `fkroute.pyd` in its root, so `import fkroute` finds the
Nov 8 build in site-packages, which has no `place`, `voronoi` or `place_seeds`, and every layout
runs in Python (the first site-7 run was still going after 10 minutes; with the kernel, 16 s).
Copy `v5\fkroute.pyd` into a new worktree before timing anything.

## 3.4.4: the router keeps what stands (2026-11-12)

The router track of `assessment-20261112\PLAN-PASTE.md` (B8, R1-R5), from the bootstrap's
friction (`lab-session\fk-boot-w3\FRICTION.md`). Rory 11-12: "the router gaps definately need a
fix." Branch `claude/67-router-keep`; the detail and the measurements are in
`docs\notes-67-router-keep.md`, the tests in `tests/test_router_keep.py` (12: 8 fail on 3.4.3,
4 guards pass on both).

- **A renamed instance keeps its routes (R1).** The place step pairs an instance only the
  committed layout has with one only the new layout has when they stand on the same spot under
  the same parent with the same kind and the same instances inside; the committed layout and the
  design database's net files are read under the new names. `place.txt`:
  `renamed  gm -> gm2: the same instance under a new name (its routes and port tiles carry over)`.
  A renamed sealed module lays 0 nets again (3.4.3: every inner net from the store). A rename and
  a move in one build is still a new instance.
- **A swapped module with the same frame and ports keeps its outside nets (R1).** S8's
  MOil -> MOil2 case: an instance that changed kind but stands where it stood with identical port
  records no longer sends every net touching it to the router again; its outside nets are judged
  as any other committed route. Its own insides are laid again.
- **A moved port makes its outside net stale (R2).** The committed and new port records are
  compared; a fluid net with an end at a moved port is routed again
  (`its end ann/crude moved since the committed .fkp (port 0,3 -> 0,9)`). 3.4.3 kept `crude_d`
  with 0 of 1 connected, as in fk-s3: both job sets read the port tiles from the new source.
- **A new route moves no standing pole (R3).** With sealed modules, `cover power`'s last pass
  (the poles that join the units over the top level) was laid fresh every build; it now keeps
  the committed poles that still fit, and a pinned bridge pole is pruned only when its loss
  splits nothing without the new bridges. One new top-level net moved 3 of 10 standing poles on
  3.4.3, 0 now. (fk-s3's rp9 move came from `chain.py` re-snapping on the new rows, not the
  toolkit.) A route laid on a pole's own tile still moves that pole.
- **`route --keep standing` (R4).** Every net with a committed route that the build would lay
  again stands instead (as `fk hold`): patched where the patch joins it, otherwise kept and
  failed with `FAILED net: held (route --keep standing): ...; to lay it again: fk build
  --reroute net`. Held routes are never lifted by the group pass. Nets inside a new or changed
  instance are laid with it. `fk build --reroute NET` and `--again NET` lay a net anew.
- **The route step says what it reused (R5).** One line per factory in route.txt:
  `t: reused   4 routes as earlier builds laid them; 1 patched onto what stood. A clean build
  (fk build --fresh) lays every net anew and may route them otherwise`, with the counts for the
  compiled store, failures not searched again, held, seeded, `--area` and `--failed keep` when
  there are any. `--fresh`: `reused nothing`.
