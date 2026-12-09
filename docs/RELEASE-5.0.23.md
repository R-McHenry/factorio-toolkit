# 5.0.23: cover steps count against the stock; hand rungs that don't depend on a copied folder (2026-12-09)

These come from exp10's mall work on 5.0.22.

**A roboport laid past the stock, said nowhere.** `cover_robots`, `cover_power`, `robots.ports` and
`power.poles` never read the stock. The build's stock lines compared only what was new against the
committed layout, so a roboport the robots step added came out as `new[roboport=1/5]; short[]`.
- **What a build reports now:** after `cover robots` and `cover power`, an `over-stock` check names
  each item laid past the stock and, for roboports, the chest or `logistic=` gate each was added for:
  `over-stock world roboport: cover robots: 6 roboports laid, stock 5: 1 over the kit (robots/r0 added for the logistic= gate wpo/m0 at 1027.5,1068.5 ...)`.
  The stock lines repeat it as `short[item=N]`. With a tick-0 stock read (the kit), they also set the
  whole layout against the kit.
- **For scripts:** `stock.over(layout, cat, stock, laid=..., previous=...)` gives the same from the
  pure tools.
- **The build still runs.**
- **Known limit:** a build can't tell which rows already stand. Against the kit, a standing kit row
  (the kit's own roboport) is counted too, and the line says so.

**Hand rungs depended on files a copied folder lacks.** Without `out/avail.json`, every rung was
taken as buildable, so a copy of exp10 raised 5 hands to fast that the original kept plain.
- **The `research:` line:** the hands and tier steps always print one, naming the force and avail
  files they used and their tick, or that none was found and what was assumed.
- **With no avail read:** a hand in the committed layout keeps its exact rung. A hand the layout
  lacks takes the rung the flow asks for, with a `research-unknown` check.
- **With a real read:** a downgrade the read causes is still made and is counted.
- **Measured:** a copy of exp10 without force.json builds the original's world.fkp (72dfda7f).
  Without avail.json, the hands are the same and one fragment signature line differs.
- **`--fresh` is a separate case:** it reads no committed layout, so the tick-0 read sets every rung.

**Tests.** test_robots OverStockTest (4) and StockOverTest (2); test_hands ResearchReadTest (4);
contract surface regenerated. router_tests: 865 of 865 on the branch. test_power_tool, test_robots,
test_hands, test_steps_golden, test_rebuild_same, test_examples_docs and test_contract pass.
