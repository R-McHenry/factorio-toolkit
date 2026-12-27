# HOME: the opening by the kit (stage 1)

Plays from the kickoff save `start`, enemies on, ghosts and the kit's stock only. **It reaches part of the goal**: plates, not the works or the science.

Round 2: assembler benches with one recipe each (the Starter, `starter.py`, belt-fed from one requester) instead of
three benches changed by robots. Making no longer binds; iron does until the rows stand, then the research queue.

Measured, run of 90 minutes (plates and packs a minute, averaged over the ten minutes)

| min | benches | iron | copper | red | what bound |
|---|---|---|---|---|---|
| 0-10 | 3 | 25 | 10 | 0 | reactor warm-up |
| 10-20 | 3 then the Starter | 90 | 30 | 5 | pits (iron) |
| 20-30 | 14 | 75 | 30 | 0 | iron; drills and hands for the rows |
| 30-40 | 14 | 144 | 75 | 0 | first rows filling; no red bench |
| 40-50 | 22 | 225 | 134 | 3 | second rows and red strip building |
| 50-60 | 22 | 276 | 258 | 33 | construction, some units short of coal |
| 60-70 | 22 | 330 | 281 | 18 | labs (8) against long studies |
| 70-90 | 22 | 375 | 281 | 4-12 | ore land under the rows; queue empty from about 80 |

Not reached: 750/350 (direct insertion, 35 units), 60 packs (8 red benches), any green, steel, oil. The Starter is
hand-laid belts: the judge leaves it unchecked.

Rebuild (from a fresh `start`)
    python3.12 keystone/opening/make_home.py      # pits, yard, the Starter (starter.py): out/*.fkp
    python3.12 keystone/opening/make_rows.py      # the rows, against stands.json (a reading taken after save `lab`)
    python3.12 keystone/opening/make_plan.py      # home.plan
    fk sim play keystone/opening/home.plan --folder .game/open1
`ground.txt`, `kit.json` are readings of the start; `stands.json` must be re-read if anything before save `lab` moves:
    fk read -100,-100,100,100 --sim --folder .game/open1 -o keystone/opening/stands.json   (with the play stopped at that save)

Watch out
- Round 1's lesson stands for the yard at the start: a hand left holding an ingredient the new recipe lacks sticks for good: each recipe change takes the bench's in-hand out and pastes a new one (30 s apart).
- A paste of an assembler without a recipe clears its recipe: paste the hand alone.
- Put no row paste behind a count of goods the works may be short of: a row that waits for its last belt never runs.
- A request on a bench tops itself up for as long as it stands: a furnace bench left long eats all the stone.
- The reactor's fuel chest must hold a reserve (5 cells): one late cell darkens the grid and the robots never recover.
