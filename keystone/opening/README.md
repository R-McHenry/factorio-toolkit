# HOME: the opening by the kit (stage 1)

Plays from the kickoff save `start`, enemies on, ghosts and the kit's stock only. **It reaches part of the goal**: plates, not the works or the science.

Reckoning (what bounds each stretch)
- 0-6 min: power. The reactor is warm at about 5 min; nothing electric of size before that. Burner pits (8 drills into furnaces) give 90 iron, 30 copper a minute from then.
- 6-12 min: the kit's three assemblers, moved from recipe to recipe by the plan. Labs at 7:30, electric drills researched at 12:10, automation soon after.
- 12-36 min: the same three assemblers make the rows' parts; circuits (cable) are the narrow one. Direct-insertion rows: a drill into a furnace, one belt for coal and plates.
- from 36 min: ore land under the rows. One drill to one furnace is 18.75 plates a minute a unit: 375 iron and 281 copper are all 35 units on the two small fields.

To reach 750/350: drills on a belt feeding two furnace columns each (30 a minute a drill, not 18.75), not direct insertion. The works and science are not designed.

Rebuild (from a fresh `start`)
    python3.12 keystone/opening/make_home.py      # burner phase: out/*.fkp
    python3.12 keystone/opening/make_rows.py      # the rows, against stands.json (a reading taken after save `lab`)
    python3.12 keystone/opening/make_plan.py      # home.plan
    fk sim play keystone/opening/home.plan --folder .game/open1
`ground.txt`, `kit.json` are readings of the start; `stands.json` must be re-read if anything before save `lab` moves:
    fk read -100,-100,100,100 --sim --folder .game/open1 -o keystone/opening/stands.json   (with the play stopped at that save)

Watch out
- A hand left holding an ingredient the new recipe lacks sticks for good: each recipe change takes the bench's in-hand out and pastes a new one (30 s apart).
- A paste of an assembler without a recipe clears its recipe: paste the hand alone.
- A request on a bench tops itself up for as long as it stands: a furnace bench left long eats all the stone.
- The reactor's fuel chest must hold a reserve (5 cells): one late cell darkens the grid and the robots never recover.
