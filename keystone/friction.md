# Friction (keystone)

Where the toolkit got in the way: the command, what it said, what I expected, what I did.

- `fk help power` advises the starter plant's water on the surface ("the kit holds no pipe-to-ground"), but the route with `ground=True` lays 8
  pipe-to-ground and the compile is clean. Only the running play shows it, as ghosts nobody can build. What I do: `ground=False` for that district.
- `fk sim play --background` gives no word when a paste is short of an item (the `short:` line is in the record, not in `sim read`). What works:
  `fk alerts --sim`, whose `no-material` line names the item and the cells.

- `route` calls it a "search defect" when a machine of mine stands right on the cell outside a module's port. Expected: the finding to name what stands there.

- A source with one consumer beside it and another by belt (`net k: a.take -> b.feed, c.feed`): `route` and `judge` pass, then `write_layout` raises
  `InvariantError: shared inserter names undeclared net c:p1`. Expected: a routed net, or a finding from the router. What works: a source of its own for each.

- `net p: reactor.plasma -> generator.plasma` between a fusion reactor and a generator that touch each other: "search defect ... nothing stands at 5,10". The game joins them
  by contact (68 MW flowed). Expected: joined by touching, as an engine on a boiler is. What I do: no net, and a comment.
- `fk help` and the library have no fusion machines; `fusion-reactor`'s boxes have four connections each, and `@m.fluid1` asks for an edge. `@cells box` works.

- `fk sim table --items` counts nauvis alone: a platform's factory reads 0 a minute while it works (`lua/made_on.lua` asks the platform). Expected: every surface, or a word for which.

- `place_poles(standing=...)` with big poles of my own as standing ones and the base's poles too: the compile is "clean", and the two groups were never joined (M3's mines had no power). Expected: `not-one-network`, as M4's compile said.
  What I do: a `wire` line in the plan.
- `poles()` from Spine's `trail.py` can put the last pole on the one before it (the end of a line within a cell of a port's pole). What I do: drop the second.
- `fk game` refuses Lua that registers an event, so what kills a piece on a bench cannot be logged as it happens. What works: a look every 20 seconds.
- `when built` never comes for a paste whose item nothing can make, and only `fk alerts` says which.
- `write_layout` raises `malformed ~s/pi/i1: shared inserter names undeclared net c:p1` when a hand serves a net of a module (`s/pi`) and one that comes in from outside (`c`, steel) off the same belt. `route` and `judge` said nothing.
  `Scoped(nets=((name, Effort(lanes=False)),))` for either net changed nothing. What works: that item handed over directly, machine to machine.
- `place_poles` joins a new group of poles to the standing grid by one wire, wherever it likes: M3's ran through a pole that only the roboport behind it could build, so neither ever came (45 minutes of play). Expected: a pole
  within a standing port's reach, or a word. What I do: look which wire makes the join, and add one in the plan. **The same check is due on M4's frame before it is built from ghosts.**
  Later: `plain_names()` in `base.py` rewrites the label (`d:p2` to `d`) before the file is written; the judge still calls the shared lane a leak of `d` into `d:p2`.
