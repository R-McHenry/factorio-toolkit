# Fair play

The game's rules for this world, all in one place. The other docs are advice (`STRATEGY.md`,
`BUILDING.md`) and how-to (`TOOLKIT.md`, `LANGUAGE.md`, `EXAMPLES.md`).

## Changing the world

- **Everything you build goes in as ghosts, and robots build them.** That covers `fk build` and any
  paste of your own. Nothing is created, refilled or moved by script.
- **A process over time that the game can automate belongs in the game:** circuits, a mall,
  inserters, logistic requests. It doesn't belong in a script that runs it for you.
- **A script may do one specific multi-stage build action** (`fk fresh` is one). It must never
  manage the base or keep everything stocked through one-off crafters.
- **Pressing a button a player could press is fine**, such as launching a rocket from its silo
  with `fk lua`.
- **Changing the research queue by script is fine:** adding, removing or reordering research is
  the research screen's own buttons. Research that is not paid for with packs in labs is not.
- **Rotating and configuring a standing entity remotely is fine**, and a paste may do it on its
  own: a recipe, a filter, a limit, a circuit condition, a direction. It changes the entity where
  it stands instead of ordering it out and building it again.
- **Clearing the fluid out of a pipe by script is fine** as a one-off or occasional manual
  cleanup.
- **Removing cliffs by script is not fair play.** Cliffs go with cliff explosives, which in 2.1
  need metallurgic and space science, so on Nauvis they stand until then.
- **Moving items by script is never a player's button.** No `fk lua` that inserts, removes or
  transfers items: not to unjam a belt, not to fill a machine, not to empty a chest. Robots move
  them: ask with `fk request ENTITY ITEM N` (an item request, the game's own: robots bring the
  items from the network), or build the inserters, requests and belts that do it.
- **Big combinator signal tables may be filled by script after the paste.** That is an exception,
  for speed.
- **Wires may be added and cut by script.** The build does it itself, so the red, green and
  copper wires between the design's entities match the design.

## The spider

The body is a vanilla spidertron, with no mod (`fk spider`, `SPIDER.md`):

- **What its robots do from its trunk is fair.** Its personal roboports' robots build ghosts from
  its trunk, clear trees, rocks, fish and cliffs into it, and empty a landed pod into it. The
  base's robots fill and empty it through its logistic requests and trash. The items are real.
- **It has no hands.** Nothing is taken from or put into an entity by the spider itself, and
  nothing is placed by hand.
- **It is the only body. There is no player character.** The rule above on moving items by
  script holds everywhere.
- **A few named steps are Lua, because nothing in the game can do them.** They are:
  - the kit's free spider (`grant`), its grid filled, with robots taken out of the kit
    roboport's robot slots;
  - the ride: folding into a rocket beside it, the silo's launch button, and a pod from a
    platform's hub to the ground;
  - placing a spidertron out of a landed pod, with the construction robots in that pod (`deploy`).

  More spiders come from the vanilla recipe, and robots fill their grids (`equip`).
- Cliffs near it still go only with cliff explosives in its trunk.

## Robot attrition

The swarm's game runs the portal mod **Robot Attrition** (Earendel, 0.7.0), at its default
settings: crash factor 1, robot repair off. Rory chose it, on 2026-12-03, as "a hard but fair
consequence to balance the convenience of using logistic bots".

- **What a crash is:** in a logistic network with more than 50 robots on the move, now and then a
  logistic robot crashes. The more robots are busy, the faster and more loaded they are, the more
  often.
  - The robot is lost.
  - Its cargo drops into a "Dropped cargo" container, which construction robots pick up, so the
    items are not lost.
  - The crash is a small explosion (up to 40 damage close by) until the mod's **Swarm safety**
    technology is researched. Each level covers 500 busy robots in a network.
- **Measured on a copy of the swarm's base** (2026-12-03, about 17,700 logistic robots on Nauvis,
  about 1,600 busy): **about 111 crashes a game hour**, all on Nauvis. The dropped cargo was picked
  up within seconds. Networks with 50 or fewer busy robots (Vulcanus, Fulgora) had none.
- **It is part of the game.** Agents don't switch it off, remove it, or tune its settings down.
  Fewer crashes come from playing well: belts and trains for bulk, robots for what they are good
  at, and Swarm safety research.

## Seeing the world

- **Free to read any time:**
  - the alerts panel (new alerts come to you on their own, with reminders while one stays open);
  - production statistics (`fk stats`), with the production panel's graphs;
  - whole-base statistics: what the base holds (`fk stock`) and its working capital
    (`fk capital`);
  - the charted map (`fk chart`);
  - research (`fk research`).
- **Everything else you see where you look** (`fk look`, `fk sense`), like a player at the screen.
  Investigating with your own code and `fk lua` reads is fine. A script that watches the whole base
  and tells you what broke is not: to keep an eye on a far part of the base, build it in the game
  with circuits and a programmable speaker.

## The lab

On a surface whose file says `free` (the lab, `/lab`), none of this applies: materials are free,
building is direct, and watching and measuring are global. The rules above are for the real game.
`fk lab` builds and measures a design there (`docs\TOOLKIT.md`, "Building on the lab surface").
