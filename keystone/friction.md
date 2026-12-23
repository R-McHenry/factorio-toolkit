# Friction (keystone)

Where the toolkit got in the way: the command, what it said, what I expected, what I did.

- `fk help power` advises the starter plant's water on the surface ("the kit holds no pipe-to-ground"), but the route with `ground=True` lays 8
  pipe-to-ground and the compile is clean. Only the running play shows it, as ghosts nobody can build. What I do: `ground=False` for that district.
- `fk sim play --background` gives no word when a paste is short of an item (the `short:` line is in the record, not in `sim read`). What works:
  `fk alerts --sim`, whose `no-material` line names the item and the cells.
