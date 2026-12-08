# 5.0.2: one toolkit for the exp10 player, and a build in Python (2026-12-08)

5.0.2 is 5.0.1 plus the exp10 branch, the asks on exp10's friction list, a build in Python for
players, and the router without its ladder.

## The exp10 branch is on main

The branch's 30 commits, which main never had, are now on main:
- `fk inspect`;
- `fk sim read --until / --table / --grep`;
- fluids on 2.1;
- `research --packs`;
- `look` on the planner;
- the lab's stand-in feeding no in-port its own cell drives.

exp10's own fixes to the old router's paired belts were not taken. 5.0's lane search does their work:
- A paired pair with makers is searched as two ids: the left net's tree starts at the paired port
  holding both nets, and the right net's makers drop onto it only where its right lane holds that
  net (`520e6d3`).
- On `tests/test_paired_drivers.py`'s two layouts no lane carries a foreign item.
- exp10's bus cell `dbus` builds with no lane checks.

Known: when no two-id layout is found, the paired job still falls back to a mixed one-id belt and
says "LANES MIXED". Taking that fallback out is under way. Rory: "the problem was a violation of
the core concept of the router, put nets where they go basically".

## exp10's friction list (`C:\fk-exp\exp10\plan\P5-NOTES.md`)

- **A recipe change by paste.** The paste now re-lays any input inserter still holding the old
  recipe's ingredient. Robots take it up, item and all, and build it again, so no script moves
  items (`4ba1188`).
- **Coordinates that start with a minus** are values on the command line (`fk inspect -19,4,-3,14`)
  (`0cf9448`).
- **Stock on a sim folder.** `fk sim ... start` reads the planner's stock into the game folder's
  `out/avail.json` and `out/stock.json` where none is there, so `--hand any` picks from what the
  kit holds (`3694a57`).
- Still open: a tight frame fails with a router-sounding reason instead of design-bound.

## A build in Python, for players

- `fk script` writes `game\<surface>.build.py` from the run's `.fkb`. Its `GAME` lines (diff, live
  stock, apply) and `STOP_ON` are the `.fkb`'s.
- From then on `fk build` runs the `.py`: `build(b)` on the laptop, then its `GAME` lines in the game.
  - It runs whole: no `--from`, `--to` or `--with`.
  - `fk build --no-game` stops before the game.
  - `fk apply` takes the `.py` too.
- In `fkcore` (`1be0e75`):
  - A `.py` build script may name its game lines as `GAME` (`togame.DEFAULT_GAME` is the default
    build's three), and `fkcore build`, `apply --script` and `diff --script` run them. A script
    without `GAME` has none, as before.
  - `fkcore to-python X.fkb` writes the file.
- `tools/rehearse_v1.py` with `FK_REHEARSE_PY=1` passes on a laptop server: the gears plot built
  35 of 35, and the first gears came out after 65 s.

## The router has no ladder

This is the side session's work, on Rory's decision of 12-08 (`7ff8243`):
- `ladder.py` is now `routesettings.py`, and `rungs.py` is now `settingwords.py`.
- `route_layout(ladders=)` is now `net_settings=`.
- Nothing climbs, and `climb_unit`, `climb.py` and the climb step are gone.
- A shortfall behind a setting that is off reads "limited by setting".
- `ladder` lines and `--ladder` read as `settings`. The words that only climbed (lanes, branch,
  width auto, tier, effort, would) are refused.
- Widening a net past one belt went with the climb. `width N` stands.

## Measured

- `tools/router_tests.py --full`: 846 of 846. The ladder's tests went with it.
- `tools/spec_status.py`: 80 promises, 75 tested, 0 red.
- test_stale_hands, test_togame, test_sim, test_judge, test_contract, test_examples_docs,
  test_kickoff_kernel, test_cli_coords and test_workers pass.
- `test_apply` and `test_paste` stop at the same test on 5.0.1 as on 5.0.2, so the hang is not new
  in this release. It is unexplained: the machine had about 40 Python processes and a game
  running, and that load may be the cause.

## Known: the judge and the router are not independent

`assessment-20261208\AUDIT-JUDGE-ROUTER.md` explains why. In short:
- The leak check reads the router's `net=` labels.
- Nets that share a belt are graded apart.
- The repair loop and the hands and tier sizing use the judge's code.
- On `f5656f8`'s mixed layouts the verdict read "complete" while 46 lane tiles carried another
  net's items.
