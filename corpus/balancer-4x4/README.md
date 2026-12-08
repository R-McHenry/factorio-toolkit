# balancer-4x4

The toolkit's 4-belt balancer piece, `Balancer<belts=4>` (template `fkcore/data/balancers/b4.txt`,
written by `tools/make_balancers.py`: 3 splitter columns, 17x6 tiles), alone in a sealed module
`Bal4` (31x14) whose eight both-lane ports are the design's ends. The router lays only the short
straight belts from each port to the piece (8 nets of 9 belts on main, `971f768`).

The companion entry `balancer-4x4-rory` is Rory's own balancer from his ghosts; this one is the
toolkit's template, which `tests/test_balance.py` checks for balance and throughput.

## Ends and asks

| End | Role | Item | Ask | Why |
|---|---|---|---|---|
| b/i0 .. b/i3 | driver | iron-plate, both lanes | 15/s each | one full yellow belt per input: the benchmark's "4 in, 4 out" (`tools/measure_lanes.py` `BALANCER`, a loader putting a full belt on each input) |
| b/o0 .. b/o3 | consumer | iron-plate, both lanes | 15/s each | 60/s in, a balanced 4-to-4 puts a quarter of every input on every output: 60 / 4 |

Net total 60/s. The ends are sealed ports, which take no `rate=` in `.fk` today (SPEC A5 lists
chests, labs and pumps), so `asks.json` is the record of every figure; the comment at the top of
`design.fk` repeats them.

## What "balanced" asks

SPEC N3 / `lang.py`'s `balance belt`: each driver's items reach every consumer's belt in the same
share. Here that is each input reaching each output with 1/4 of its items. It is a property of the
laid carriers, not of a rate: `fkcore.balance.split_matrix` on the stored `layout.fkp` gives
exactly 0.25 from every input lane to every output belt, and `balance.unlimited` says
throughput-unlimited (any k inputs can fill any k outputs). The asks above are the rate side
only: with every input full, every output 15/s. Admission (C2) measures the rate side; the
balance itself is not an oracle reading today (the oracle could measure it by feeding one input
at a time, as `measure_lanes.py`'s other six setups do; not asked of it yet).

The design does not write `net ... balance` because the language's chain form
(`net plates width 8 balance: i0, i1, i2, i3 -> bal -> o0, o1, o2, o3`) fails on main when the
chain's drivers and consumers are ports: elaboration counts "1 driver" and "1 consumer" and the
ribbon fails `UNREACHED consumer0` (with chests at both ends the same chain routes, as
`tests/test_balance.py` shows). So the ports are joined to the piece by eight plain nets and the
balance is the piece's. See `docs/notes-corpus.md`.

## Layout

`layout.fkp`, laid by `tools/corpus.py route balancer-4x4 --write` on main (`layout.meta.json`).
The offline judge (`corpus.py route`/`judge`: free supply inside every in port, a sink inside every
out port, `fkcore.throughput` on the lane graph) gives 15.00/s at every output.
