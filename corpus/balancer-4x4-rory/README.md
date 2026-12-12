# balancer-4x4-rory

A hand-laid 4-to-4 balancer: the 52 ghosts in `games/v2-bench/balancer-4x4-ghosts.json` (42 belts,
6 splitters, 4 underground ends; 4 tiles wide, 15 tall, flowing north), the one
`tools/measure_lanes.py` `t_balancer` benchmarks in a game. Converted to the Literal file
`rory-4x4.txt` (entity lines, positions moved so the top-left tile is 0,0; the south row's belts
named `i0..i3`, the north row's `o0..o3`, west to east) and placed in a sealed module `Rory4`
(4x17) with its eight both-lane ports one tile beyond the balancer at each end. The router lays one
belt per port.

## Ends and asks

| End | Role | Item | Ask | Why |
|---|---|---|---|---|
| b/i0 .. b/i3 | driver | iron-plate, both lanes | 15/s each | the benchmark's "4 in, 4 out": a loader puts a full yellow belt on each input |
| b/o0 .. b/o3 | consumer | iron-plate, both lanes | 15/s each | 60/s in, a quarter of each input on each output |

Net total 60/s, written as `rate=15/s` on each port in `design.fk` (SPEC A5, main `9828793`).

## What "balanced" asks

Each input's items reach every output in one share, 1/4 (`balance belt`). On the stored layout
`fkcore.balance.split_matrix` gives 0.25 from each input lane to each output belt, and
`balance.unlimited` says throughput-unlimited. The oracle measures the rate side (every output
15/s with every input full); the other six setups of `measure_lanes.py` (one input to four
outputs, and so on) are not asks of this entry.

## Layout

`layout.fkp`, laid by `tools/corpus.py route balancer-4x4-rory --write` on main
(`layout.meta.json`): the Literal's 52 entities and 8 port belts. The offline judge gives 15.00/s
at every output.
