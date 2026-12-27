# The plan

The goal is in `GOAL.md`, facts and fair play in `REFERENCE.md`. This page is the plan at its highest level; `SUPPLIES.md` has its sizes. `reference/` holds the first attempt, to look things up in and not to build on.

## What we are making

A factory that grows from the starting kit to a ship at the solar system edge. What we make is the plan and a set of blocks good enough that the last run is nearly a formality.

A few shared supplies carry everything: **land, ore, power, oil, steel, plastic, circuits**. Each is one supply for every use, built ahead of what is known to be needed, and can be made larger where it stands. Everything else is a small user hung on them. When something runs short, a supply is too small, and that is what grows. A supply of one's own is right only where sharing cannot be: on another planet, on a ship, or a part handed straight from one machine to the next.

One supply does not mean one place. Steel takes five iron, so it is smelted where the ore lies and only steel travels; there may be as many smelters as there are patches. It is still one steel supply: they all feed the same lanes, every user draws from those, and none of it belongs to anybody. The same holds for anything made in more than one place: green circuits too are made beside the smelting, for their copper and iron fill five blue belts where the circuits fill two.

Land is the first of them. Within five hundred tiles of the kit stand 29 spawners and 21 small worms from the start, just outside the ground first seen; they are weak, and robots with mines clear them cheaply for the first hours. Later they are many and strong. Everything we will want to build on or dig up lies in that ground, so it is taken early.

## The order

1. **Opening.** From the kit to steel, oil and the first red circuits.
2. **Land.** Ports and mines before the ground is settled, out to fields that will last the whole run. The supplies are laid out here at their full width, on ground with room beside them.
3. **Supplies.** Iron, copper, steel, plastic and circuits grown to the second phase of `SUPPLIES.md`. Science runs on them at sixty a minute.
4. **Planets.** Launches, then Vulcanus, Fulgora and Gleba, and what each gives back: foundries, Fulgora's scrap circuits, biolabs. Then Aquilo.
5. **The ship.** Large, making its own ammunition and fuel out of asteroids. It reaches Aquilo on what can be made before Aquilo, and takes its railguns there.

## Where it stands

From `GROUND.md`. The kit lies in the cleanest large ground there is (-336..336, -320..304: water 0.8 %, cliffs 0.3 %), with room on to y 528, and the fields for the whole run are on either side of it:

| supply | field | amount | way to the middle |
|---|---|---|---|
| iron and steel | 542,-68 and 484,-205, east | 16.0M | 400 |
| copper | -405,217, west | 8.7M | 500 |
| more copper | 541,-143, beside the iron | 3.1M | 400 |
| coal | 393,-148, on the way to the iron | 4.9M | 260 |
| oil | 180,239, seven wells, 98 a second at first; then -191,-607, 153 | | 200 |
| stone | 391,328, and 162,588 | 2.1M, 4.6M | 300 |

Iron comes in from the east and copper from the west, smelted at the fields, steel too. **They meet at x 60..220, y 20, and the bus runs south from there**, open at its end: three hundred tiles in the clean ground, five hundred in all. Green circuits stand at its head, where both metals arrive; that is "beside the smelting" as nearly as this map allows, for no iron and copper large enough lie together near the kit but the 3.1M in the east. Users hang on both sides.

So the ground to take first is a band from the western copper to the eastern iron, -450..580 by -230..320, some half a million cells; at generation about eight groups of nests lie in it or lean on it. Then south along the bus.

Set aside: the east (528..1008, -272..288) has more ore, but fifty nests, no oil near, and the kit is not there.

## How we work

The plan and what a block has to do are written here, by me. Building the blocks and running the tests goes to helpers, who bring back numbers and whatever surprised them, and mend nothing on the way. The game answers one question at a time, on whatever ground suits the question, and the answer changes this plan; then the save is done with. Whole bases now and then, on free items, to see if the plan holds together. The full run comes last.

## What I do not know yet

- **How the lanes lie**: how many of each at first, how many places kept free beside them, and where each supply joins.
- **How one supply grows in place**: circuits from 300 red a minute to 1,000 without tearing anything down.
- **Where the oil comes from.** Phase two asks for some 630 crude a second as built, half of it known need; a well starts near ten and sinks to two. Wells carry phase one. After that: coal made into oil (it wants Vulcanus's packs), modules that make more plastic of the same gas, or both.
- **How many chunks a ship catches**, parked and flying. The size of the ship and its yard hang on it.
