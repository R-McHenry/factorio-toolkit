# 5.5.3: what a planned run's player ran into (2026-12-12)

From the exp11 player's FRICTION.md, entries 1 to 8.

- **A play at speed 1 says so.** The line before a play acts adds, when the planner runs at speed
  1 (a fresh planner, no `speed` line yet): "speed 1: the game runs at about real time (a
  10-minute play takes 10 minutes); a `speed 100` line in the plan runs it as fast as the machine
  allows". FACTS.md's play times are at `speed 100`, and TOOLKIT.md says a planner starts at 1.
- **A game command's line in a play's log is whole.** It was cut at 200 characters, so which
  techs `game research` refused was lost.
- **`fk cut LAYOUT KEY[,KEY] --to FILE`**: the rows under those instances (and the wires between
  them), at their places and keys, as a file of their own: a settings-only paste's switch file in
  a .fkb run (`stage.settings_of` was for .py builds only). A switch file that is the whole design
  with one maker changed writes every maker back to the file's settings; TOOLKIT.md says so.
- **A paste's line names the instances whose rows it ordered out**, most first: `69 ordered out
  (plant 28, labs 18, power 8, ...)`. A stage pasted after a later one says whose rows it takes up.
- **`cover robots` says when keeping the committed roboports costs more** than laying them fresh:
  `6 roboports with the committed ones kept where they stand, 5 laid fresh: fk build --with 'cover
  robots --fresh' lays them anew` (a check line, `more-roboports`). A committed roboport still
  stays while it reaches any chest.
- **`fk inspect` on an empty area far out** hints that a design's cells are offset by where it was
  pasted, with the map's cells: `did you mean 2,33,7,40?`.
- **`fk layout FILE MODULE`** names a child whose hint covers a port's tile (`on-port`), and with
  `--all` places it afresh. Before, it stayed there and the next build had the net "nowhere to
  start from".

Tests: `test_exp11_friction`, `test_cover_stale`, `test_layout_ports`.
