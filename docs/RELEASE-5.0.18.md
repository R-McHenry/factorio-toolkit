# 5.0.18: free:ITEM, stock that ghosts haven't claimed (2026-12-09)

**The problem.** A chain-free play gates each piece on its bill being in the network. A plain
`ITEM>=N` counts items that ghosts pasted earlier are about to take. In exp10, two pieces fired at
tick 0 on the 3 assemblers and 10 requesters the boot still needed. 5 assemblers and 3 requesters
stood as ghosts for the hour, and 9 of 87 triggers fired.

**The condition.** `free:ITEM` with `>=`, `>`, `<=` or `<` N, in `on` and `when` lines and in
and/or/not.
- **What it counts:** the logistic stock, counted exactly as plain `ITEM>=N` counts it (every
  network of force player on nauvis, normal quality), minus what is still owed on the surface, from
  any placement. It can go below 0.
- **What is owed:**
  - each entity ghost and tile ghost owes its placing item;
  - each ghost's insert plan and each item-request proxy owes its items (modules, fuel, requests).
- **The read:** the same one Lua read per look. The owed scan runs only when some test asks for
  `free:`.
- **Claims at one look:** triggers due at the same look are tried in script order. After one fires,
  the game is read again before the next trigger with a `free:` test, so the ghosts it just pasted
  count as owed. Script order is only the tie-break.
- **Unchanged:** plain `ITEM>=N`.
- **The log:** a firing shows `free:assembling-machine-1 3 (stock 3, owed 0)`. A trigger held only
  by `free:` prints one line: `sim: on two waits on free stock: ...; fired before it at this tick:
  made, one`.

**Live check** (a scratch `fk sim` from exp10's start.zip), with two pieces each wanting the boot's 3
assemblers:
- **With `free:`:** both wait at tick 0. When the boot is built, one fires and the other waits until
  more stock arrives. 4 of 4 triggers fired.
- **With plain `>=`:** both fire at tick 0 and the boot is never built, which is exp10's failure.

**Tests.** test_sim's FreeStockTest (6). test_sim_posix, test_settings_only, test_keep_settings,
test_examples_docs and test_contract pass. router_tests: 861 of 861 on the branch.
