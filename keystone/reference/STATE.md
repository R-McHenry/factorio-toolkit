# State of Keystone, 24 December 2026, night

The goal is in `GOAL.md`, facts and fair play in `REFERENCE.md`. This says what stands. **Played**: a game ran it from ghosts on what the stages before it had made. **Bench**: alone, or on lent goods. *Drawn*: compiles clean, not run. The real run has not been started.

**`run.plan` now reads from the kit to the solar system edge** (`make_run.py`, some 2,750 lines): opening, shelf, mall, shelf2, science, steel, blue, m1, l1, r1, arms, m3, m4, m5a, react, m8, guard, m6, ship, m7, fulgora, gleba, m10, m11, albatross, aquilo, ram.

| stages | standing |
|---|---|
| kit to M6 (white packs, the freighter) | **played** in one chain several times; in the last one (`.game/raid2`, `run_r1b.plan`) M6 stood at 11:15 with 17 turrets lost an hour |
| M7 Vulcanus, Fulgora, Gleba | **played through in the chain** (`.game/raid3`): Vulcanus 18:51, Fulgora 33:18, Gleba 41:46, some goods lent. The play from the kit (`.game/full`), nothing lent: Vulcanus' works 16:32, Fulgora's landing 18:20 |
| M10, the launch yard | **played in the chain**, whole at 44:45 |
| M11: plastic from coal, yellow, purple, the parts shop, the floor works, explosives | **played in the chain**, whole at 53:52; purple had stood six hours for eight plants whose order was taken off too soon (mended) |
| albatross (the far freighter) | **on a bench** by her own plan on M11's base: hull in an hour, all that Nauvis gives for the first trips in two |
| Aquilo | **on a bench** from the landing by its own plan: works in 3:40, silo 5:25, then 24 cryogenic packs a minute, or 13 and 15 quantum processors, on 18 MW |
| Ram, hull and engine room (`ship/ramx.fk`) | **flown** whole from Nauvis on her own power, fuel, water and presses: every flight so far arrived (`notes/ship.md`) |
| Ram's yard, load and voyage (`make_ramplan.py`) | **on a bench** by her own plan on M11's base, from the first tile **to the edge**: hull in 40 minutes, some five hours of pressing with 650 carriers, 92 minutes of flight; whole floor, 19 of 20 railguns |

## Now (26 December)
- **The fresh run** (`.game/clean`, `run.plan`, from the kit, nothing lent) has every study done at hour 107.8 and Ram's hull, floor, spares and railguns ready; at hour 119.7 she has 1,780 of 2,800 railgun rounds, 5,700 of 12,300 rockets, 2,960 of 6,000 piercing magazines. Home's copper gave out at hour 109; since then every launch is made of what comes from Fulgora (`make_shuttle.py`), some sixteen an hour. 260 turrets lost in all.
- **Ram was lost at hour 130.47**, at 0.71 of the leg from Fulgora to Aquilo, with no railgun aboard; the cause is not known (`notes/ship.md`, last row). Railguns come from Aquilo, so a ship has to reach it without them, as Albatross does, and be armed there. `make_shuttle.py`'s route let her go past the plan's own gate, whose two railgun studies had not run either, Gleba's labs being gone. The play has ended there; the edge is not reached.
- **The hand plan (`sketch.py`, `SKETCH.md`) now counts land and copper** and says where either falls short: ports before blue science from hour 4.3, mines at 5.2, the seven wells at 5.6, a second port line at 6.1, the great copper field at 7.6. By hand, not played; `run.plan` is still the old order.
- **Next**: land taken ahead of need, and ships that make their own goods (`notes/lessons.md`, last two parts).
- **It is not yet one straight play.** It was sent back for mended faults some dozens of times, and the last hours' orders were added while it ran: the blocks of `make_shuttle.py` all wait for the same thing and would all fire at once in a play without a stop. Before the real run they have to become one block, and Fulgora's chests and the shuttle should start as soon as Fulgora's silo stands, not when home is empty.
- **The replay** (`.game/full2`) went some twenty-five hours ahead of it to find the faults first, and is stopped (no copper at home). Since hour 93.5 it no longer counts as unlent (stone, brick and concrete: its uncapped purple had used up home's stone before the cap was in the plan).

## Now (25 December)
- The replay from the kit by its plan alone, `.game/full2` (`run.plan`), reached hour 25 with the new guard and 140 turrets lost, but with all labs standing still from hour 14 on (a study without its packs at the queue's head, taken out since); it runs again from hour 11.6. `raid3` and `full` are stopped: Gleba fell in `full` after hour 68 and went dark for good in `raid3` at hour 97. Both causes have their cure in the plan (`make_gguard.py`), benched, not yet played in the chain.
- Cryogenic packs in a lab: seen once, in `raid3` at hour 127, with Gleba restarted, its bays and guard lent. Three faults had kept them away, all mended in the plan: Aquilo's towers burnt the silo's fuel, Gleba's pad was full, its lab chests full of spoilage.
- **Every study to the solar system's edge done**, for the first time in a chain: `raid3`, hour 134, sixteen labs on Gleba at work once a hand took the rotted packs out of them (2,200 blue and 1,500 purple packs lent for what the full pad had spilt).
- **Ram reached the solar system edge out of a chain** (`raid3`, hour 161, second voyage), by the plan's route and lists, on a worn-out home with iron, walls, packs and the parts for Aquilo's launches lent. The first voyage was lost at 0.95 for want of spare railguns.
- The replay from the kit (`full2`), nothing lent, is in Gleba's stage at hour 33. It has been sent back many times for mended faults: a whole run from the kit without a stop is still to come, and then the real one.
- Home is quiet since the rounds strike with as many builders as are free, or not at all: hour 16 to 18, three builders and no turret lost.

## What this evening's plays overturned
- **Home falls at hours 17 to 19 without a second ring.** Twice. Eight turrets a stand, piercing rounds and firing speed 5 from M8b on (`make_guard.py`): losses a tenth. Its rounds' makers must have their own two assemblers, and all six hands inside a pole's reach.
- **The grid was a tree.** One pole at 271,-37 carried the whole east. `make_loops.py` lays the chains that relieve the most: 18 poles in the north, 52 at home, 11 before M10c clears its ground. The second reactor's southern six turbines had never been joined at all.
- **A pasted piece the game refuses is no ghost**, so nothing waits for it. `lab/refused.py` lists them for a play; `lab/lit.py` says whether a district can light itself port by port; `lab/dark.py` what no pole reaches; `lab/limits.py` which waits ask for more than the stock's hands will ever lay in.
- **The research queue holds seven.** A study pushed off its end never comes back: `on harm` puts bullet damage 5 to its front every ten minutes until it is done.
- **White packs share a lane with the military ones**: from bullet damage 5 on those go into a chest and a hand clears the lane's end (`lane_clear`), later all of the planets' packs come to the labs by robot (`labs_more`).
- **One freighter goes a round of three planets**, not there and back to Gleba: 1,200 of each pack in half an hour are six slots a kind.
- **The three centrifuges' yard had a gap to the north-east**; three stands more.
- **Benches by hand stop paying at M10**: the parts shop (`make_shop.py`), 50 assemblers with a chest robots fill and a hand that stops at so many. It wants carriers: 80 were too few, 300 will do.
- **Platform floor is the great cost** (Albatross 2,000 tiles, Ram 4,020 and spares): the floor works cast 9 steel a second from ore, and plates and cable for Ram's presses after.
- **Aquilo wanted two more wells and speed modules**, no power plant; quantum processors five modules in their one plant.

## What the chain overturned (24 December, evening)
`notes/lessons.md` has the causes. In short:
- **Ground is held, not won back** (`make_front.py`). At hours 11 to 14 the nests round the mines, the pocket at 460,10 and the northern ground of M10 and M11 are few and weak: ports, one round of strikes in steps, guards. At evolution .66 the same strikes cost two hundred turrets an hour. The full run lost 23 turrets between hours 11 and 13.
- **Depots at the far ports** (`out/front.fkp`), builders topped up there, 300 carriers from M7 on, turrets and ports made out of the robots' store (`out/arms_more.fkp`).
- **The freighter**: finishes unloading when low on rounds; goes on to the next trip's list when one has landed (`base.py`, `ahead`); standing lists hold only what has a maker; the round goes Vulcanus, Gleba, Fulgora with plates for the press.
- **Home runs dry of more things**: stone for the robots (`out/stone_pit.fkp`), copper for the robot works by hour 33 (`make_robotcopper.py`).
- **Gleba and M10 share benches**: M10 waits.
- **The freighter's loads decide the end of the run**: the studies to the edge eat 12,000 agricultural packs and 9,000 of the other two planets' each; from purple on she brings two thousand of a kind a round.
- **Military packs without a limit took a hundred carriers** out of 400, and the silos waited for plates: `out/arms_cap.fkp`.
- `lab/chain_from.py STAGE` goes on from an older save with today's plan; `lua/unseen.lua` finds chests no robot reaches.

## What the benches of M11 to Ram overturned (24 December)
`notes/lessons.md` has each with its cause. In short: home's fields run dry one by one (iron 12 h, the coal for the mall's steel 17 h); the near iron field feeds everything at home while the far one stands idle; a silo sends nothing while the hold has no room for a whole rocket;
the yard's fuel hung on its gas; 350 carriers are too few for Ram; marks of the form `made X >= N` count from the kit on. New checks: `lab/made.py`, `lab/techcheck.py`, and two looks at a running game, `lua/starved.lua` and `lua/lacks.lua`.

## What to do next
1. See the chain (`.game/raid3`) through M10, M11 and on, and the run from the kit (`.game/full`) through M7 and all after it, by its plan alone.
2. The whole from the kit, in one play. Only then the real run.

## On another machine
`keystone/setup.sh`, then `export FK_FACTORIO=$HOME/factorio-2.1.28/factorio/bin/x64/factorio FK_CHECKPOINT_HOURS=0` (the second keeps every checkpoint: a play deletes old ones otherwise) in each shell. Saves live in `.game/`, not in git. To have them again, about 45 minutes of real time:
A new folder needs its kit first: `fk sim start --kickoff --folder .game/BENCH`, then `sim stop` (without it `from start` plays on a bare map, and the plan stands still at minute 5 without a word). `keystone/lab/chain.sh BENCH` (F1 to F6), then `fk sim play keystone/m1.plan --fresh --background --folder .game/BENCH` (to its save `m1`), then `make_run.py l1` or `r1` and its plan from there.
Order of the scripts after a change: the stage's own `make_*.py`, then `make_raid.py` (the round of refills in each stage), then `make_fulgora.py`, `make_gleba.py`, `make_m10.py`, `make_m11.py`, `make_aquilo.py`, `make_ramplan.py`, then `make_run.py`, then `fk sim play keystone/run.plan --check`.
Benches: `lab/m10bench.py` and `lab/m1011.py` (M10 and M11 from m6s, or M11 from m10b), `lab/landbench.py gleba|fulgora|aquilo`, `lab/ramfly.sh BENCH TAG from=nauvis to=fulgora,aquilo,solar-system-edge`.
