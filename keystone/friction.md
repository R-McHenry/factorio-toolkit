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
