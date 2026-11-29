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

In a game with the fk-spider mod (`fk spider`, `SPIDER.md`):

- **What the spider does with its own reach, cargo and robots is fair.** Its hands take from and
  put into what stands within its reach (10 tiles), it places items from its trunk by hand, its
  robots build ghosts and clear trees and rocks from its trunk, and robots fill and empty it
  through its requests. That is how a player's body acts, and the items it moves are real.
- **It is the only body. There is no player character.** Nothing else carries items by hand; the
  rule above on moving items by script holds everywhere the spider isn't doing it.
- Cliffs near it still go only with cliff explosives in its trunk.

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
