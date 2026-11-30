# The spider: the robots' body (`fk spider`, toolkit 4.0.39, no mod)

There is no player character. The body is a **vanilla spidertron**, driven by fk with vanilla Lua
and no mod:

- 3000 health, an 80-slot trunk and 20 trash slots, a 10x6 grid, and 4 rocket launchers (which
  fire only with rockets in its ammo slots);
- it walks without fuel, about 13 tiles a second.

The kit's one comes with a **fission reactor** (750 kW, no fuel) and **two personal roboports**
in its grid, so it is a mobile roboport with free power. Its robots work within 21 tiles.

**It has no hands.** What it moves, robots move:

- its own robots build ghosts from its trunk and clear trees, rocks, fish and cliffs into it;
- they empty a landed pod into it;
- the base's robots fill and empty it through its logistic requests and trash.

Vehicle logistics comes with logistic-system.

Every command sends one call from `fkcore/spider.lua`, run once as a console command; nothing is
registered in the save. In a shared game folder the commands run through the sim:
`./fk sim game game spider VERB ...`.

## Getting one

- **The kit's free spider** (`kit-spider`, east of the kit's roboport): a kickoff step. It moves 10
  construction robots out of the kit roboport's robot slots into its trunk, because robots docked
  in a roboport never answer a request.
- **More come from the vanilla recipe** (the spidertron technology: Gleba's agricultural science,
  rocket turrets and fission reactor equipment). `equip` asks robots to fill a new one's grid.
- New spiders are named `spider-<number>` (their entity label) the first time fk sees them, and
  every command takes that name.

## Commands

| Command | What happens |
|---|---|
| `fk spider GAME list` | every spider: where it is, its trunk, robots, grid, power and requests |
| `fk spider GAME state NAME` | one of them |
| `fk spider GAME go NAME X,Y [X,Y ...] [--wait S]` | walks through the points in straight legs. There is no pathfinder (its answer comes only as an event), so give a way round water as waypoints; legs step over cliffs and buildings. `--wait S` holds until it arrives while the game runs |
| `fk spider GAME stop NAME` | stands still |
| `fk spider GAME request NAME ITEM=MIN[:MAX] ...` | logistic requests: robots bring the items. `-ITEM` drops one, `--clear` drops them all, `--trash-unrequested on/off` sets the trash flag |
| `fk spider GAME trash NAME ITEM ...` | robots take every ITEM away (a request of `0:0`) |
| `fk spider GAME clear NAME [X,Y] [--radius R]` | orders trees, rocks, fish and cliffs there out for its robots (the area has to lie inside their radius). The wood, stone and fish come back to its trunk. Cliffs wait for cliff explosives in the trunk |
| `fk spider GAME empty NAME [X,Y] [--radius R]` | orders the landed pods there out: its robots carry what they hold into its trunk |
| `fk spider GAME equip NAME` | puts the kit's equipment (a fission reactor, two personal roboports) in its grid as ghosts; robots bring the real equipment from the network |
| `fk spider GAME board NAME X,Y` | folds into the rocket of the silo at X,Y, standing within 10 tiles of it, with an empty trunk |
| `fk spider GAME launch X,Y PLATFORM [--surface S]` | the silo's launch button: the rocket goes to the hub of PLATFORM, which must be overhead |
| `fk spider GAME drop PLATFORM X,Y [--with ITEM=N,...] [--spiders N]` | a cargo pod from the hub to the ground below, with N spidertrons (1) and the items named |
| `fk spider GAME deploy SURFACE X,Y [--label L]` | the spidertron in the landed pod there is placed beside it, with the construction robots in that pod in its trunk |
| `fk spider GAME pods` | landed pods on every surface and what they hold |
| `fk spider GAME grant X,Y [--surface S] [--label L] [--robots N]` | the kit's free unit; N construction robots out of the nearest roboport's robot slots. This is a kickoff step, not a move in play |
| `fk spider GAME research [TECH ...] [--min N] [--off]` | the research keeper (below) |

`--json` after the verb prints the game's answer as it is.

## Riding to another planet

A spidertron item weighs **1000 kg, a whole rocket**, so it rides alone with an empty trunk.

1. **Empty it:** `trash NAME ITEM ...`, then `request NAME --clear` once the robots have taken
   everything.
2. **Board and launch:** walk it beside a silo with a rocket ready, then `board NAME X,Y`, then
   `launch X,Y PLATFORM` (the platform over the silo's planet). It reaches the hub as an item, its
   grid kept.
3. **The landing kit goes up in other rockets:** construction robots, a roboport, poles and solar
   panels.
4. **Over the new planet, everything comes down in one pod:**
   `drop PLATFORM X,Y --with construction-robot=20,roboport=1,...`.
5. **Once the pod has landed** (`pods` shows it):
   - `deploy SURFACE X,Y` places the spider with the pod's construction robots;
   - `empty NAME` has them carry the rest into its trunk.

   From there its robots build from the trunk.

## The research keeper

An infinite technology leaves the queue when a level finishes, so a queue of them drains. The
keeper is a file, `sim\research-keep.json`, and one game call at every game minute of a play: while
the queue holds fewer than N (4), the named technologies go to its back, the one it holds least
first. A base name like `mining-productivity` means its infinite stage.

- `research mining-productivity steel-plate-productivity --min 4` turns it on and tops up now.
- `research` shows the keeper and the queue.
- `research --min 6` changes N.
- `research --off` removes the file.

It acts between game minutes, not the tick a level ends. A 6-entry queue lasts about 10 minutes
with 44 labs.

## Measured on a copy of the swarm's save (158h, 2026-11-29)

- **Kit:** `grant 14,4 --robots 10` gave a fission reactor and 2 personal roboports, and moved 10
  construction robots out of the kit roboport at 8,8. The 16 KB console call ran without trouble.
- **Walking:** 54 tiles in under 600 ticks (about 13 tiles a second on the open ground before).
- **Requests:** 50 iron plates, 10 poles and a roboport arrived within 2400 ticks. Trash emptied
  the trunk.
- **Ride:** `board` refused while the trunk held anything. Empty, it boarded, launched to swarm-1's
  hub, and arrived with its grid.
- **Landing:** with the landing kit in the hub (put there in the test, standing in for a second
  rocket) and the platform moved to Vulcanus (by script, in the test only), `drop` sent one pod
  with the spider, 20 construction robots, a roboport, 10 poles and 10 solar panels to -80,-80,
  156 tiles from the nearest roboport.
  - `deploy` placed the spider with the 20 robots.
  - `empty` had them carry the rest into the trunk, and no pod was left.
- **Building:** its robots built the roboport, a pole and 3 solar panels from ghosts. That was
  every ghost that stood; a fourth panel ghost overlapped another.
- **equip:** a bare spidertron got 3 equipment ghosts. Once the equipment was in a storage chest
  of the network, robots filled the grid (750 kW, 2 roboports) within a game minute.
- **Research keeper:** with the queue cut to 1, the next game minute of a play put it back to 4
  (`research keeper: queued steel-plate-productivity, mining-productivity-3,
  steel-plate-productivity`).
