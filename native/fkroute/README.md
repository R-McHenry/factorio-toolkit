# fkroute: native router kernels

Rust (PyO3) versions of fkcore's hot loops. fkcore stays pure Python: when `fkroute` is not
installed (or is older than 0.4), or `FK_NATIVE=0` is set, every kernel runs its Python original.
`FK_NATIVE=check` runs every kernel both ways and raises on any difference.

What the kernel covers (0.5.8; router 5.0, the finish's W16 took out `astar`, `grow`, `hubs` and
`hub_search`, the tile-state tree and hub, with their Python originals):

- `physics(table)`: the lane physics as data. `fkcore.steiner` hands it `lanephys.table()` once at
  import; the kernel keeps it in a OnceLock and states no lane rule of its own. `physics_lookup`
  reads it back (the parity test compares every lookup to `lanephys`).
- `lane_astar` (`lane.rs`): one leg of the lane search, `fkcore.lanesearch._leg_py` step for
  step with Python's tie-break (heap order `(f, -g, state)`), so it returns the same path:
  from every start row of a tree to the nearest goal over lane states, hosts and soft ground.
  A tap goal's price is still called back into Python (`Tap.pick`).
- `walk`: `fkcore.route._walk`, belt distances over a bounded grid (the same dict, in the same
  order), used by the join and ribbon searches.
- `field` / `place` (`place.rs`, PLAN-4.0 part P): routability-driven layout, see
  `fkcore.layout`.

Still Python: the tree bookkeeping round a leg (starts, attach, propagate, reroute), the lane
job builder, the negotiation, the ladder, the judges, ribbons.

Build it as this tree's own kernel (`<tree>/fkroute.pyd`, gitignored; found before any installed
one when Python runs from the tree):

    python tools/native_build.py          # cargo build --release, then the copy
    python tools/native_build.py --check  # which fkroute `import fkroute` finds from here

or install into the current Python (from this folder): `python -m maturin develop --release`.

Parity: `python -m unittest tests.test_native tests.test_lane_state` (v5) compares the walk, the
physics table and the lane leg both ways; `FK_NATIVE=check python tools/route_bench.py` does the
same on the bench's routes.
