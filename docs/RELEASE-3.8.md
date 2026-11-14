# 3.8.1: every inserter filters (2026-11-14)

Rory: "2.x inserters filter ... that rule is really wrong and needs to come out ... inserters can
filter period."

The toolkit carried a rule that only fast, bulk and stack inserters take a filter. The catalog,
read from the game, gives every inserter 5 filter slots (burner, plain, long-handed, fast, bulk,
stack). The rule left plain and long-handed loaders off a chest of several items unfiltered (they
loaded everything the chest held), forced every filtered hand up to fast, and failed a `guard`
on plain hands with `cannot-filter`.

- **`Catalog.filter_slots(name)`** is the one rule: an inserter's `filter_count` from the
  catalog, the game's 5 where a row doesn't say, 0 for anything that is no inserter.
- **`route._filter_loads`** filters any hand off a chest of several items to its net's items; it
  says `unfiltered` only where the net has more items than the hand has slots (`route._FILTERS`
  gone).
- **`route._grow_attempts`** no longer holds long-handed inserters back from a driver of several
  items (`route._FILTERED` gone): the passes are fast first, then long-handed, for every driver.
- **`hands`** lowers a filtered hand like any other and keeps its filter (`hands.FILTERING`
  gone); it raises one only to a rung with as many slots as its filter names.
- **`guard`** sets `filter=circuit` on any input inserter (`circuits.FILTER_HANDS` gone);
  `cannot-filter` is left for a catalog row with no slots.

Tests: `test_split_lanes` (a plain and a burner loader take the filter, the catalog's 5 slots on
all six, more items than slots says `unfiltered`, `hands minimize --allow inserter` keeps the
filter on plain hands), `test_circuits` (a guard on plain hands, a hand with no slots). Docs:
LANGUAGE.md's `guard` row, CHECK-VOICE.md, SEABLOCK.md. The study behind it:
`..\assessment-20261114\INSERTERS.md`. No ROUTER bump: `_filter_loads` runs over every route
inserter after each route step, kept routes included, so a stored route's plain loader takes its
filter on the next build.

# 3.8.0: one driver for a plan: `fk sim play` (2026-11-14)

The timeline project played its plans with a private driver (`timeline\tools\tl.py`). 3.8 moves
the two things it had that `fk sim play` lacked into `fkcore.sim`, so a plan needs nothing but a
play script. Rory's principle holds: "the input is built, the output of the sim is what happens in
the game, not build checks." The sim adds nothing to a file and judges nothing. tl.py's paste-time
power poles (`poles_for`), its `NO MAKER` / `OUT OF REACH` judging, its `until=` gates and its
layout cutting are not ported.

## A checkpoint at every `at` and `run` line

- A script that starts `from SAVE` leaves a save state at every `at` and `run` line. Each one is
  named `play-` plus 12 hex of a sha1 (`sim.play_keys`). The hash covers the script up to and
  including that line, without comments or extra spacing, and the content of every file a line up
  to it reads: a `paste`/`place` file, or a `game ... --file F`.
- A rerun loads the newest checkpoint whose key still matches and prints the lines that run
  printed up to it (kept beside the save as `NAME.play.json`). It sets the script's last `speed`
  again, then plays on from the next line. Edit a line and play resumes from the checkpoint
  before it. Edit a stage file and it resumes from the checkpoint before that file's paste.
- `fk sim play SCRIPT --fresh` ignores checkpoints and plays from the top. It still writes them.
- A script with no `from` line plays on the game as it stands, so it gets no checkpoints. It
  says so.
- **The paste records go with the save.** Since 3.7.1 a sim paste diffs against the paste
  engine's own record and placements record (`sim\out\own`, `sim\out\placements`). `Sim.save(name,
  records=True)` keeps both beside the save as `NAME.records.json`, byte for byte. `Sim.start`
  (and `load`) put them back when that file is there, and remove any record it doesn't list. Play
  checkpoints, play `save` lines and `fk sim save` keep them. A checkpoint missing its records is
  never resumed. A save that has no records file beside it (any older one) leaves the records as
  they are, which is how 3.7.1 behaved.

## A line a game minute

- While time runs (`at`, `run`), the game runs to each minute's end and the probe reads it (Lua
  ported from tl.py). The probe takes each item made that minute from the force's production
  statistics, ghosts by kind, construction and logistic robots busy/total, the current research
  and its %, and techs researched. An item or entity the game has no prototype of is skipped, so a
  pack without one still reads.
- The line format is tl.py's: `8:37 made[fe=452 cu=138 ...] ghosts=1(passive-provider-chest=1)
  cbots=0/50 lbots=0/50 research=low-density-structure 51% techs=51`. The clock is game time
  (`tick // 3600` minutes) at the minute's end.
- `fk sim play SCRIPT` prints each line as it comes. It also appends every line to `<script>.log`
  beside the script, and each minute's raw probe to `<script>.jsonl`. A resumed run's jsonl holds
  only the minutes it played.
- An action line now shows the game time too: `[  5]   8:45 tick  1890000  sim: paste t72: ...`.

## `at` in game time

`at 8:42` means the tick at 8:42 of game time (1879200). `at +3m` means 3 game minutes on, and
`at +1.5m` works too. `run 3m` runs 3 game minutes. Ticks still work (`at 3600`, `at +600`, `run
600`).

## Checked

- **Offline:** `tests/test_sim.py` has 20 tests, 13 of them new. They cover the time forms and
  game time, the minute line from a canned probe, that the probe Lua is safe, the keys
  (comments and spacing ignored, an edited line keeps the keys before it, and a pasted or `--file`
  file's content is in the key), and the resume, run on a fake planner. The resume tests check that
  the newest good checkpoint is taken, the same lines are printed, an edited stage file replays from
  its paste with the checkpoint's records put back, `--fresh` and no-`from` behave as described, a
  checkpoint without records is skipped, and the records round-trip.
- **Live**, on the timeline's sim from save `tl-7d38b4b77746` (8:42), with `from`, `speed 1000`,
  `at +3m`, `paste t72.json @0,0 as t72` (a roboport, two big poles) and `at +2m`. Run 1 printed
  5 minute lines (8:43 to 8:47) and 2 checkpoints, and took 26 s. Run 2 resumed from line 6's
  checkpoint and printed the same 5 lines, and took 5 s. Run 3, with the file cut to one row,
  resumed from line 4: 1 row, 1 new ghost, 2 minutes played, 14 s. Run 4 (`--fresh`, the
  original file) printed minute lines byte-identical to run 1's. The timeline's save folder,
  records and lineage were put back afterwards.
