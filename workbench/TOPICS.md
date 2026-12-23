# Factorio Toolkit: topics

## Under way: auto-routed, finely signalled intersections

**Goal:** given the sides an intersection joins and the turns it must allow, lay the track and place the signals so
that as many trains as possible can cross at once.

**What makes one good:** chain signals inside it cut the track into small blocks, so routes that do not cross or merge
share no block and can be driven at the same time. Trains still never wait inside: chain in, rail out.

**Where to start:** the four-way and T junctions in `railkit` are one block each, so one train at a time. Keep their
track and add only the inside signals, then let the router move the track too.

**How to score it:** for each pair of routes, can both run at once? Compare that with the most the track allows (pairs
that do not physically cross or merge). Then size, and trains per minute measured in the game.

**What limits it:** signals fit only at the joints between rail pieces, and rails that overlap always share a block, so
smaller intersections allow fewer routes at once.

**To check:** more blocks inside must not add a deadlock. The graph model can test that, since no inside block may be
waited in.

## Built, waiting to be merged

All of it is on the branch `claude/mating-and-keystone`; the test benches and documents are in its `workbench/` folder.

- **Interfaces and mating in the `.fk` language** (`mating.patch`, made on a copy of 0.4.0): `interface`, `plug`, `socket`,
  standing a module by its faces, and `length=fit`. Examples in `examples/mating`. Three fixes come with it:
  belt-only modules are no longer treated as solid ground; loops with belts missing are no longer called complete, and the
  router now lays them; an open output is no longer assumed to be connected.
- **Two sushi intersections, one port:** with splitters (a small ring of its own), and without (four belts, one giant loop). Without
  splitters, a closed block of roads makes a second loop that never mixes; one splitter intersection on the block joins them.

## Running

- **Keystone, a run planned from both ends** (brief in `KICKOFF.md`): its own cloud session, with its work on the branch `claude/keystone-run`.
  The goal is the whole plan: one half forward from the kit, the other backward from the win, meeting in the middle, then played once.
  It decides by itself when the plan is ready. Restarted on December 23 with a new brief; the branch `claude/keystone` holds the few minutes
  of the first start and can go.

## Open

- **Deadlock guard in the game** (under way): built from circuit signals, it blocks only the move that would cause a
  lock-up. It works in the model; the in-game version is being built and tested now.
- **Double track, retest:** the earlier result assumed a station's slot stays taken until its train has left.
- **Stackers and single-headed trains** as `railkit` modules.
- **Router faults still there:** ports one row off are joined by a long detour and called complete; a wrong item, or a
  port that is not on its box's edge, is reported, but the design is still called complete.
- **Next for interfaces:** one straight and one pair of bends that work for any interface (today each interface needs its
  own), and rail interfaces in the language.
- **Universal belt router:** a core that knows only sources, destinations, obstacles and belt physics.

## For Rory

- Push the newest toolkit, with the Linux update, and Tern's folder. The mating patch then gets moved onto it.
- Decide whether to save this setup for future sessions.
- Voice bot and local MCP servers: at the computer, update the Claude app and check its Remote Control settings
  (Settings, Claude Code, Remote Control). Its four folders are listed, but not offered to cloud sessions yet.
