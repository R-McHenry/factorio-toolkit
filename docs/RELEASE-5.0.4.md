# 5.0.4: power and roboports as tools a build script calls (2026-12-08)

## Plain tools

Power poles and roboports become functions that a Python build script calls and composes. Before,
the `cover power` and `cover robots` steps changed the design on every build without saying so:
they kept, moved, re-kinded and trimmed poles, picked the pole kind from stock without counting it,
and changed earlier stage files.

Each tool takes a layout and a few plain options and returns data:
- the new entities;
- what it could not do, with reasons;
- a bill.

They read no game, stock or settings file, write nothing, and never change the layout they are
given. The same input gives the same output.

- **`power.poles(layout, cat, *, kinds, roots, keep, frame, owner, keep_out, units)`**
  - Returns `.poles`, `.unpowered` [(key, reason)], `.networks`, `.bill`, `.set_aside` and `.cover`.
  - Poles already in the layout stay where they are and keep their kind.
  - `kinds` in order: the later ones only where the first can't reach.
  - `roots`: the poles or tiles the network must join.
- **`power.check(layout, cat, roots)`** returns `.unpowered`, `.networks` and `.splits`, and lays
  nothing.
- **`robots.ports(layout, cat, *, kinds, chests, keep, network, owner, keep_out)`** returns `.ports`,
  `.uncovered` and `.bill`.
- **`robots.reach(layout, cat, roboports)`** returns what no roboport's construction square reaches.
  The old function of that name is now `robots.paste_reach`.
- **Stock and layouts:**
  - `stock.bill(layout, cat)`, `stock.read(game_folder)` and `stock.short(bill, stock)`, in
    `fkcore/stock.py`.
  - `Layout.with_(entities or a result, without=())`.
- **In a build script:** `b.layouts`, `b.take(layouts=...)`, `b.say(line)` and `b.stop(msg)`.
- **Shared code:** placement ground and the result type are in `fkcore/spots.py`, so later tools
  (`beacons.place`, `heat.route`, `heat.cover`) take the same shape.

`agent/docs/examples/build-power.py` is the default build with the two cover steps replaced by
explicit calls:
- roboports for the chests;
- medium poles rooted at the plant, stopping if anything is unpowered;
- then the bill against `stock.read`, with small poles laid instead when medium ones are short.

The steps it takes over:
- **The stock policy** is the script's own, in plain sight.
- **Poles taken in once** are kept on the next build, and only what is missing is added.

The old steps are unchanged, and the `.fkb` template still uses them. See TOOLKIT.md, "Power and
roboports as tools".

What the tools leave to the caller:
- the kind choice from stock;
- dnp and trimming;
- robustness;
- reading the world grid;
- power domains;
- the per-step report files.

## The rate model and a split requester

A requester asking for two items on a `split` net (`item="iron-ore,coal"`) supplies each item on
its own. The rate model let the little-taken coal hold the ore at 0, so the furnaces read 0 while
the judge passed the net (exp10's KitSmelter). They now run at full speed. The chest's own row still
shows one level, set by its smallest output.

## Measured

- **router_tests:** 848 of 848.
- **spec_status:** 75 of 80 tested, 0 red.
- **Passing:** test_power_tool (11), test_cover, test_stage_cover, test_power_domains,
  test_power_grid, test_robots, test_robots_reach, test_script, test_contract, test_examples_docs,
  test_rates, test_togame.
- **Steps golden:** identical.

## Next

`assessment-20261208\PLAIN-TOOLS-SURVEY.md` ranks what else should take this shape, in order:
- `stage.cut`;
- layout `diff` and `overlay`;
- `hands.size` and `tiers.size`;
- `buildable`;
- the setting writers;
- then `beacons.place`, `heat.cover` for Aquilo, and `heat.route` for nuclear.
