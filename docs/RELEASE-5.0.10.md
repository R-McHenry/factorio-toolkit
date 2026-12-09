# 5.0.10: a recipe swap's hands are the player's to manage (2026-12-08)

The re-lay of a swapped crafter's input inserters (5.0.2, 5.0.8, 5.0.9) is now off by default, by
Rory's decision. Keeping a crafter's hands right through a recipe swap is an in-game job: change its
requests first, and swap the recipe once the old ingredients are used. exp10 does this in two steps.

- **By default** a paste that swaps a recipe in place reads no hands and re-lays none. Its report
  names the swap: `recipe swapped in place on 1 crafters (b/m/m0 (stone-furnace ->
  electronic-circuit)): their input hands are left as they stand, ...`.
- **`apply --relay-hands`** (in the build script's apply line, or `relay_hands=True` to
  `apply.apply` and `apply.paste_at`) turns the 5.0.9 re-lay back on. It is not encouraged, and
  TOOLKIT.md says so.

Tests: test_stale_hands (11), including the default-off case, and test_apply, test_paste,
test_togame and test_sim. `tools/laptop_server.py stalehands` runs with the re-lay on.
