# HOME: the opening by the kit (stage 1)

Plays from the kickoff save `start`, enemies on, ghosts and the kit's stock only.

**The goal of this stage: the bill of the first true piece (power plant and iron district) standing in chests, and every
study its pieces need. Both are done at minute 77** (bill at 77, last study at 73). Before, it was never: 81 % of the
bill at minute 75 and no green science.

    python3.12 -m fk sim start --kickoff --folder .game/open5
    python3.12 keystone/opening/gen.py && python3.12 keystone/opening/make_plan.py          # ends at 85m
    fk sim play keystone/opening/home.plan --folder .game/open5 --fresh                     # about 4 minutes
    python3.12 keystone/opening/report.py .game/open5/plays/home.jsonl                      # the table below

`FK_CHECKPOINT_HOURS=0` keeps every checkpoint (350 of them, 0.45 GB, after a dozen plays). Clear them with
`fk sim checkpoints --clear --older 1s --folder F`.

## The play

Made and drawn are a minute, averaged over the five minutes before; idle is what lies in chests (requesters apart),
unfolded to plates, steel, circuits and brick. The grid can give about 20 MW (the kit's plant, plus six panels) and
met what was asked in every row.

| min | iron | copper | steel | red | green | MW | idle iron | idle copper | idle steel | idle circuits | idle brick | bill | studies |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 5 | 0 | 0 | 0 | 0 | 0 | 0.5 | 2,779 | 1,530 | 876 | 247 | 0 | 22 % | |
| 10 | 150 | 90 | 0 | 1 | 0 | 2.9 | 2,568 | 1,751 | 717 | 256 | 0 | 19 % | |
| 15 | 80 | 14 | 0 | 6 | 0 | 1.9 | 2,281 | 1,827 | 641 | 150 | 0 | 17 % | automation, electric drill |
| 20 | 87 | 6 | 0 | 12 | 0 | 3.5 | 1,532 | 1,639 | 503 | 108 | 0 | 13 % | steel |
| 25 | 204 | 10 | 0 | 1 | 0 | 3.4 | 1,635 | 1,420 | 503 | 250 | 0 | 14 % | |
| 30 | 221 | 114 | 0 | 3 | 0 | 3.4 | 1,512 | 1,582 | 483 | 342 | 0 | 14 % | logistics |
| 35 | 407 | 349 | 0 | 0 | 0 | 5.5 | 1,731 | 2,083 | 467 | 435 | 0 | 15 % | |
| 40 | 846 | 253 | 0 | 10 | 0 | 6.9 | 4,337 | 2,496 | 375 | 469 | 0 | 21 % | |
| 45 | 861 | 158 | 43 | 11 | 0 | 6.1 | 6,306 | 2,930 | 568 | 669 | 0 | 31 % | green science |
| 50 | 822 | 100 | 112 | 1 | 0 | 5.8 | 6,969 | 3,327 | 1,106 | 827 | 406 | 43 % | fast inserter |
| 55 | 804 | 119 | 66 | 0 | 0 | 6.9 | 7,983 | 3,508 | 1,460 | 937 | 1,002 | 54 % | |
| 60 | 868 | 247 | 0 | 29 | 11 | 7.0 | 10,358 | 3,659 | 1,460 | 1,337 | 1,376 | 65 % | |
| 65 | 900 | 258 | 0 | 30 | 30 | 8.1 | 12,854 | 3,812 | 1,460 | 1,737 | 1,752 | 76 % | advanced material |
| 70 | 900 | 263 | 0 | 30 | 30 | 7.6 | 15,720 | 4,439 | 1,460 | 1,802 | 2,000 | 85 % | electric energy distribution |
| 75 | 898 | 225 | 0 | 30 | 30 | 7.2 | 19,490 | 5,079 | 1,430 | 1,874 | 2,047 | 95 % | logistics 2 |
| 80 | 870 | 219 | 0 | 14 | 19 | 6.2 | 23,436 | 5,713 | 1,430 | 1,942 | 2,208 | 100 % | |

What bound each stretch:
- **0 to 5:** robots and the first stock. **5 to 30:** making (benches that change recipe) and iron.
- **30 to 40:** the rows going up. **40 to 55:** plates were plenty; what waited was the chain to the science (benches
  make their machines and labs, research `fast-inserter`, benches make splitters, hands and small poles), and the
  science's iron stood behind the steel columns until minute 51.
- **55 to 77:** iron, for the bill. Science was never the last thing from there on (73 against 77).

**Studies the two layouts need** (every entity and what it is made of, less what is known at `start`):
automation 10, electric mining drill 25, steel processing 50, logistics 20, logistic science pack 75, fast inserter 30
(red only, 210 packs); advanced material processing 75, electric energy distribution 1 120, logistics 2 200
(395 red and 395 green). Also `automation-science-pack`, which the first lab triggers. In all 605 red and 395 green.

**Smoke** (`smoke.lua`, read every five minutes): none at the nest at 83,-249 or at -239,-150 up to minute 85. The
farthest smoked chunk was 136 tiles out at minute 10, 232 at 40, 296 at 60 and 328 at 80, on the larger of x and y.
Evolution was 0.05. So on this play the arm east is not forced by smoke before minute 85; after that it is not shown.

## What it is, and the sums

- **The rows** as before, and a **sixth iron cell** on the field's thin east edge (small poles; a hand lifts its coal,
  for no splitter is left): about 300 plates and 5 drills, +120 to 150 plates a minute, paid back in under 3 minutes.
  No seventh fits on the field. No other iron is in the reach of a roboport.
- **Chests on overflow only** (`sinkA` behind a priority splitter, `sinkF` at the belt's far end). Sum: ten furnaces
  stood full for fifteen minutes, 2,800 plates. The kit has ten storage chests and no more can be made.
- **Steel columns are cut off** (three `decon` of belt) once 850 plates are in store. A column left running hoards
  2,400 steel in its furnaces' outputs, 12,000 iron plates, sixteen minutes of the rows.
- **Science** (`sci*` parts, north of the kit): 6 green and 5 red assemblers with their gears, cable, circuits, hands
  and belts, 16 labs. Sum: 395 green at 30 a minute is 13 minutes; it draws 225 iron and 75 copper a minute, 3,400
  plates in all, and about 1,700 to build. Its belt is cut when the last study is in.
- **Two more circuit pairs** on benches that are done, to 1,680 in store.
- **Pieces:** after the studies a bench makes steel furnaces (36 by minute 85), and the belt and hand limits rise.
  In the bill's sum this is nothing lost and nothing gained: it counts pieces by what went into them.

## Not done, and not shown
- The bench step is mostly missing: no medium poles, pipes, undergrounds, splitters, boilers, engines or drills are
  made toward the plant. Roboports cannot be made yet (red circuits). Robots have not been tried building the piece.
- Some changes reach back before minute 33 (the sixth cell at 31, more drills and furnaces made for it, the chests'
  splitter at 25). Minute 30 to 35 makes 407 plates a minute where it made 625; minute 40 has 21 % of the bill where
  it had 17 %. What each of them costs alone was not measured.
- One seed only. Four plays gave 77 and 73, but a play repeats itself, so that is one result.
- The reactor shows `no-fuel` at the end; the grid met all that was asked in every row.
- `reckon.py` is the old paper model and was not used.
- `home/` still holds `sinkB*` and `lim_u5_am*` from earlier plans; nothing pastes them.

Watch out
- A hand left holding an ingredient the new recipe lacks sticks for good: take the bench's hands out, then paste.
- A paste of an assembler without a recipe clears its recipe: paste the hand alone.
- Put no row paste behind a count of goods the works may be short of: a row that waits for its last belt never runs.
- A request on a bench tops itself up for as long as it stands. A requester chest with a `bar` can fill with one item
  and never get the next: the labs were never made with a bar of 3.
- **The kit's medium poles, splitters, storage and requester chests run out.** A ghost that cannot be built says so only
  in the paste's line, and what it starves is far away. Fifty-nine hands were once missing for one splitter.
- A pole cover must not see poles that are pasted later (`gen.py` adds the science's parts after the covers).
- The plan's `game LUA` takes commas and brackets apart; use `game --file`.
