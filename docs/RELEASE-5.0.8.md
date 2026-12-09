# 5.0.8: a recipe swap's stale hands, read after the write (2026-12-08)

## The race in 5.0.2's re-lay (exp10 finding 15)

When a paste changes a crafter's recipe in place, any input inserter still holding the old recipe's
item is re-laid: robots take it up, item and all, and build it again. The check used to read the
hands before the paste. The game ticks between that read and the paste, so a hand that picked the
old ingredient in the gap kept it, and the machine stood empty for good. exp10 made no circuits to
2:02, and 3 of 4 replays stalled.

What changed:
- **The hands are read once, after the paste has written the recipes.** No hand can pick an old
  ingredient after that.
- **Only crafters whose recipe now equals the design are checked.** Inserters already marked for
  deconstruction are skipped, and so is fuel going into a machine that burns it.
- **Where the write takes effect:** measured on a laptop server, it lands within the paste command on
  every path: settings moves, upgrade moves (written onto the machine still standing), the free path,
  and the sim's paste.
- **Fair play holds.** No script moves a hand's item. The inserter is ordered up and laid fresh, and
  robots carry the item to storage.

Measured:
- `tools/laptop_server.py stalehands` forces the race every run (test setup only). Before the fix the
  hands kept stone and iron and 0 circuits were made. After it, both inserters were re-laid and the
  maker made 6.
- `tests/test_stale_hands.py` has 7 tests, including the empty-before, holding-after case.

exp10's `plan\lua\unhand.lua` workaround moves the item by Lua. With this release it isn't needed.

## Also

- **The single-ghost report line:** rows ordered out after the paste (turned rows, stale hands) are
  reported as laid fresh, not as refused for uncharted ground.
- **EXAMPLES.md:** belt-switch's summary and red-chain's store keys are re-quoted for 5.0.7's router
  key.
