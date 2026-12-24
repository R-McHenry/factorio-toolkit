# Two ways to lay out a train network: the shared part of the brief

Two agents work side by side, one on **bricks** (`../bricks`), one on the **tree** (`../tree`). The question for both: how many trips a
minute does this kind of network carry, for how much track, without ever locking up, and how does that change as it gets
larger and less regular? The two answers get put in one table, so everything below is the same for both.

## What is here

`common/` holds a copy of our train bench. It is copied into your folder; change your copy as you like, never `common/`, never the other
agent's folder, never `/home/user/work/junction`, `guard`, `railkit` or `railport` (read them freely; their READMEs hold what is known).

- `kit.py`: modules with ports that kiss (`single`: one track both ways; `double`: a track each way, right-hand; `quad`: two each way), `Net.mate`,
  `finish()`. `junctions.py`: `signalled(module)` puts the fewest chain signals in that let the most routes run at once; `four`, `fourfour`, `laid` (raised).
- `game.py`: lays a `Track` in the real game and drives it. `draw.py`: pictures. `model.py`, `flight.py`: every state a few trains can reach, to find lock-ups.
- `bench.py`: **the yardstick.** `scene(n, rough, seed)`, `check(S, T)`, `best(make, S, trains, seeds)`, `run(rows)`, `cost(T)`. Read its docstring first. If you find a
  fault in it, fix it in your copy and say so plainly in your report, so the other side can be measured again the same way.
- For track between places that are not on a neat grid: `fk/rail/route.py` in `/home/user/work/railport/fk-rail` finds the shortest single or double track between two
  ports round walls. `workbench/modroute/railparts.py` there does it with a wider set of parts.

Known already, so no need to find again: trains are double-headed, 21 tiles long; a rail signal goes into track a train may wait in, a chain signal into any other;
the best flat junction with two tracks each way (42 tiles) passes 65 trains a minute, the best with one track each way about 40; ramps are 16 tiles, stand in the four main
directions only and nothing passes over or under them; raised track needs supports. Joints lie on odd coordinates.

## The scenes

Even: 6, 12, 24 and 48 stations. Rough: 12, 24 and 48, seeds 1 and 2 (random sites, uneven demand, lakes). Give for each, at its best number of trains:
trips a minute, tiles of track, signals, trips per 1000 tiles of track, seconds a trip, trains, stuck. With few free stations trains stand idle for want of one,
so try numbers from about a third to three quarters of the stations. Add larger scenes if the layout holds up.

Choose designs on seeds 1 to 3 and quote the final numbers on other traffic seeds (11 to 13), so that nothing is quoted from the run it was picked on.

## Rules

- **The game decides.** A model or an argument may guide, but a quoted number was measured in the game through `bench.py`. Say which is which.
- **Lock-ups:** give the reason why your layout cannot lock up, or what it needs so that it does not; check small ones with the state search and the final designs with
  long runs (30 game minutes or more at the busiest number of trains, and one with more trains than is good for it).
- Look at a picture of a network before you trust its numbers.
- The machine has 4 cores and is shared: one game and at most two busy processes for you. Make a command finish in about a minute; split longer work or run it in the background.
- Start your own game in your own folder (`. ./env.sh; python3.12 -m fk sim start --kickoff --folder ./gamefolder`), and stop it when you are done (`sim stop`). Stop nothing you did not start.
- Do not commit, push or stash, and post nothing anywhere: the caller does that. A web search to learn how a layout is usually built is fine.

## What to leave in your folder

- `README.md`: the answer first, then the table, what was tried and dropped with its numbers, limits, and which script gives which number. Plain short sentences.
- One picture `NAME.png` of the best networks (one even, one rough) on a white ground, and one of the building blocks, both readable on a page 1200 wide.
- `results.json`: rows as `bench.run` gives them, for the final numbers, with the design's name and `cost`.

Report back in at most 350 words: the answer, the final table, what surprised you, what is not known.

## Added later: factory blocks (`blocks.py`)

The real use is a base whose factories differ in size, with the roads fitted round them. `blocks(n, seed)` gives blocks with their sizes, and the network places both the
blocks and the rails; `fits` checks it and says how much ground the whole takes over that of the blocks alone (`spare`). Do 12, 24 and 48 blocks, seeds 1 and 2, with
`B.scene` in `bench.run`, and give `spare` next to the other numbers. If time is short this matters more than the rough scenes with lakes.
