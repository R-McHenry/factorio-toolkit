# The spider: the robots' body (`fk spider`, toolkit 4.0.36)

There is no player character. In a game with the **fk-spider** mod, the one body in the world is
a small spider. It is a mobile roboport with free power of its own:

| part | what it is |
|---|---|
| body | vanilla's spidertron body and legs, tinted blue, 1000 health. It walks at the spidertron's own speed on its autopilot and needs no fuel |
| roboport | a personal roboport mk1: 10 construction robots at a time, construction radius 15. Robots launch only from what is in its trunk |
| generator | 750 kW, free, with no fuel. It fills the roboport's 35 MJ buffer in under a minute |
| trunk | 30 slots, plus 10 trash slots. It takes logistic requests and trash once the force has vehicle logistics |
| weapons | none. It is a worker. Enemies are for turrets, or set `peaceful.lua` |
| grid | 4x2, locked: no hand puts equipment in or takes it out |

One comes free in the kit (`kit-spider`, east of the kit's roboport) with an empty trunk. Its first
job is to take robots out of the kit's roboport. More come from the **fk-spider** technology
(after robotics: 100 x red, green and blue). Its recipe is 40 steel, 10 engines, 30 green circuits,
10 batteries, 100 raw fish and 1000 wood: about 385 plates, plus fish and trees that take real
fishing and clearing, so a spider costs a lot more than the robots it carries. The same technology gives **vehicle logistics**, so a
spider's requests and trash work. New spiders are named `spider-2`, `spider-3` and so on (their
entity label), and every command takes that name.

## Commands

`GAME` is the design folder, as for every `fk` command. In a game folder, use
`./fk sim game game spider ...`. Add `--json` after the verb for the mod's own answer.

| command | what it does |
|---|---|
| `fk spider GAME list` / `state NAME` | where each spider is, its cargo, trash, robots (free of all), power and requests |
| `fk spider GAME go NAME X,Y [X,Y ...]` | walks there on its own autopilot, through the points in turn. This takes game time: the game has to run |
| `... go NAME X,Y --path` | asks the game's pathfinder for a way round water and sets the waypoints. `landed` shows the answer |
| `... go ... --wait S` | waits up to S seconds of wall time until it gets there, then says how many game seconds it took. Use it on a running game |
| `fk spider GAME stop NAME` | stands still |
| `fk spider GAME take NAME X,Y ITEM N` | **hands**: moves N of ITEM from what stands at X,Y into the trunk. That can be a chest, a roboport (robots), a machine, a landed pod's container, a landing pad or a hub. It must be within reach: 10 tiles from the spider to the edge of the thing. `--entity E` picks one of several at X,Y |
| `fk spider GAME put NAME X,Y ITEM N` | **hands**: moves ITEM from the trunk into it. `--inventory chest` (a `defines.inventory` name) picks the inventory, and `--trash` also empties the trash slots |
| `fk spider GAME place NAME ITEM X,Y [--dir N/E/S/W]` | **places by hand** from its trunk, within reach, where the game's own build check allows it. It costs one ITEM |
| `fk spider GAME clear NAME [X,Y] [--radius R]` | orders trees, rocks, fish and cliffs there out for **its robots** (the area has to lie inside radius 15). The wood and fish come back to its trunk. Cliffs wait for cliff explosives in the trunk |
| `fk spider GAME request NAME ITEM=MIN[:MAX] ...` | logistic requests: `-ITEM` drops one, `--clear` drops them all, and `--trash-unrequested on/off` sets the trash flag |
| `fk spider GAME trash NAME ITEM ...` | robots take every ITEM away (a request of `0:0`) |
| `fk spider GAME board NAME X,Y` | folds into the rocket of the silo at X,Y, within reach, trunk and trash with it. Each stack takes a slot, and so does the spider (10 slots) |
| `fk spider GAME launch X,Y PLATFORM` | the silo's launch button: its rocket goes to that platform's hub. The platform must be over this planet |
| `fk spider GAME drop PLATFORM X,Y [--with ITEM=N,...]` | a cargo pod from the platform's hub to the ground below at X,Y, carrying a spider and what `--with` names |
| `fk spider GAME deploy SURFACE X,Y [--label L]` | a spider item in a landing pad or chest at X,Y steps out beside it as the unit |
| `fk spider GAME landed` | the spiders that stepped out of pods, and the answers to `--path` |
| `fk spider GAME grant X,Y [--surface S]` | the kit's free unit. This is a kickoff step, like the kit's roboport, not a move in play |
| `fk spider GAME install` | turns the mod on for this folder's sim (`sim\toolkit-mods.txt`). Start the game again afterwards |

## The research keeper

The mod also carries a small research keeper, which has nothing to do with the spider. An
infinite technology (mining productivity 3 and on, steel plate productivity) leaves the research
queue when a level finishes, so a queue of them drains and the labs stand idle. With the keeper
on, whenever a level finishes (and once a minute anyway), the mod adds the named technologies back
to the end of the queue until it holds at least N. A base name like `mining-productivity` means
its infinite stage.

| Command | What happens |
|---|---|
| `fk spider GAME research mining-productivity steel-plate-productivity --min 4` | turns it on with those technologies; the queue is topped up right away |
| `fk spider GAME research` | shows the keeper, the current research and the queue |
| `fk spider GAME research --min 6` | changes N alone (1 to 7, default 4) |
| `fk spider GAME research --off` | turns it off; the queue keeps what it holds |

These are two runtime-global mod settings, `fk-research-keep` (comma-separated names; blank means
off) and `fk-research-min`, so they live in the save. A technology whose prerequisites aren't done
is skipped. Measured on the starter copy with 11 labs: with the keeper off, mining productivity
level 3 finished and the queue went from 1 to 0. With it on (`--min 3`), level 4 finished and the
queue was back at 3 straight away (mining productivity 5, steel plate productivity, mining
productivity 5).

## Riding to another planet

The spider travels as an item, the way a player travels in a pod:

1. **Up.** It walks to a rocket silo with a rocket ready, and `board` folds it into the rocket
   with its load. Then `launch X,Y PLATFORM` sends the rocket to the hub. (The base's robots
   might also take it up as an item by deconstructing it; nobody has tried that yet.)
2. **Across.** The platform flies as platforms do. The mod plays no part in this.
3. **Down.** Over the planet, `drop PLATFORM X,Y --with construction-robot=10,roboport=1,...`
   sends a pod from the hub. With no landing pad, the pod lands on the ground as a container (the
   ground start from the pods). When it lands, **the spider steps out** next to it. Its hands then
   empty the container (`take NAME X,Y ITEM N`), and it starts the landing:
   `clear` the trees, then `place` the first roboport and a pole, and its robots do the rest.

   Into a landing pad, the spider stays an item until `deploy SURFACE X,Y`.

A spider stepping out of a pod is the one thing the mod does by itself. The item turns into the
unit, the way a player steps out of the pod they rode down in. Nothing is made from nothing: the
item becomes the unit.

## Logistic robots to another planet

A silo's request can't get logistic robots into a rocket, because roboports take every free
robot first. The spider's hands can:

1. `take NAME X,Y logistic-robot N` from a roboport or a chest;
2. `board` and `launch`, then `drop ... --with logistic-robot=N` (or they ride down in its trunk);
3. on the planet, `place` the roboport, then `put NAME X,Y logistic-robot N` into it.

Its own roboport launches construction robots only. Logistic robots ride as cargo.

## Exploring

A walking spider generates the ground round it, and ore and other resources exist only on
generated ground. On Vulcanus, a walk from 0,0 to 261,0 grew the generated ground from 81 to
100 chunks (its east edge from chunk 4 to chunk 9), and the new ground held 31 more sulfuric acid
geysers.

Use `go` with straight points to explore: `--path` plans over generated ground only, and says
"no path" for a goal beyond it.

The chart is a separate matter. A headless server with no player connected charts nothing:
radars and `force.chart()` queue requests (`is_chunk_requested_for_charting` is true) that are
never processed. This held even on a vanilla 2.1.25 freeplay map running freely: 0 of 400
chunks charted after 2,900 ticks. So it isn't the sim's stepped time. Whether a player who joins
starts the charting has not been checked. What the spider finds,
you see where you look (`fk look`, or `fk lua` reads of the generated ground).

## Times measured (a copy of the starter map, 2026-11-29)

- walk: 8 tiles in a few seconds. With `--path`, 104 tiles took 105 waypoints and under 40 s
- hands: 10 robots out of the kit roboport in one call. Reach is enforced: a chest 11 tiles off
  is refused
- robots: 13 ghosts (an assembler, an inserter, a chest, a pole, a provider chest, 8 belts)
  built from its trunk within 30 s, 100 tiles from any roboport
- requests: with vehicle logistics, poles went from 5 to 20 and inserters from 3 to 10, and 12
  belts were trashed, inside the kit network in 40 s
- craft: one more spider in an assembling machine 1 (10 s recipe), taken out by hand and placed
- ride: board, launch to a platform's hub, drop to Vulcanus 0,0. It stepped out of the pod,
  emptied the container by hand, cleared 9 lichen trees, and placed a roboport and a pole

Each `fk spider` call takes about 2 s of wall time (Python start-up and one game call).
