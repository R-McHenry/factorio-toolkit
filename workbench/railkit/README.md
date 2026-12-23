# railkit: rail modules that kiss, a graph model of them, and the same network in the game

A test bed, separate from the toolkit. It uses the toolkit's `fk sim` planner to reach a private game.

| File | What it holds |
|---|---|
| `kit.py` | modules, ports, mating, and the signals that follow from them |
| `nets.py`, `t_blocks.py` | networks built only by mating: tree, hybrid, crossroads, ring |
| `model.py` | blocks and signals as a graph; every state the trains can reach; which are dead |
| `game.py` | the same track laid in Factorio; its blocks, paths and trains read back |
| `draw.py` | a picture of a network |
| `geom.txt`, `extract.lua` | rail steps and signal places measured in Factorio 2.1.28 |

## The rules

- A port is `single` (one track, both ways) or `double` (a track each way, right-hand running).
- `mate("a.E", "b", module, "W")` turns and places a module against a port. Other ports that end up facing each
  other join by themselves. Ports that touch but do not match, and track that overlaps, are refused.
- A module says only whether a train may wait inside it. Where two modules kiss, the signal into a module that may
  be waited in is a rail signal; into one that may not, a chain signal.

## Limits

- Trains are double-headed, 21 tiles long, all on one A-then-B schedule. No stations for single-headed trains yet.
- The model takes the shortest path and does not let a train choose another way round. The game may.
- The model says which states can be reached in some order of events, not how often the game gets there.
- Every state is listed, so it suits small networks (thousands of states), not a whole base.

## Running the checks

Set `FK_FACTORIO` to a 2.1.28 executable and `PYTHONPATH` to the toolkit, then start a game in a sibling folder:
`python -m fk sim start --kickoff --folder ../trains`. `t_kiss.py` and `t_model.py` need no game; `t_blocks.py`,
`t_match.py` and `t_run.py` do.
