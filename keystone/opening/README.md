# HOME: the opening by the kit (stage 1)

Plays from the kickoff save `start`, enemies on, ghosts and the kit's stock only.

Third plan (`home.plan`, written by `make_plan.py`; layouts by `gen.py` into `home/`): **750 iron and 350 copper plates a
minute from minute 33** (5 iron cells of 5 drills and 8 furnaces, 2 copper cells of 6 and 10, one coal bus). Nothing takes
the plates yet, so the chests fill and the figures fall from about minute 60. No science blocks and no works for stage 2.

    python3.12 -m fk sim start --kickoff --folder .game/open3
    python3.12 keystone/opening/gen.py && python3.12 keystone/opening/make_plan.py 75m
    fk sim play keystone/opening/home.plan --folder .game/open3 --fresh      # about 2-4 minutes

Checked by a second play from a clean start (27 December): 740 and 373 a minute over minutes 30 to 35, then 750 and 360.
After it 245,000 iron ore, 173,000 copper, 339,000 coal and 258,000 stone lie in the small fields.

The plan as it stands now is the fourth: the third to minute 33, then three columns of steel (104 a minute, settling at 58), brick
and stock. `bill_share.py` reads a play and says how much of the bill of the first true piece (power plant and iron district in
yellow) lies in the chests: 81 % at minute 75, everything but 7,100 iron. Iron fell to 470..720 between minutes 40 and 60, most
likely because the plates' chests (`sinkA`, `sinkB2`) wait for the steel and the rows stand full. Red science is a trickle and
there is no green at all. Seven cells of six drills ordered from the start failed: all fifty robots busy, 1,300 ghosts waiting,
no cell ever whole. So more rows are ordered one by one, each when the last one runs.

The second round (single-recipe benches first) had 375 iron after 70 minutes: git has its files before this change.

Watch out
- Round 1's lesson stands for the yard at the start: a hand left holding an ingredient the new recipe lacks sticks for good: each recipe change takes the bench's in-hand out and pastes a new one (30 s apart).
- A paste of an assembler without a recipe clears its recipe: paste the hand alone.
- Put no row paste behind a count of goods the works may be short of: a row that waits for its last belt never runs.
- A request on a bench tops itself up for as long as it stands: a furnace bench left long eats all the stone.
- The reactor's fuel chest must hold a reserve (5 cells): one late cell darkens the grid and the robots never recover.
