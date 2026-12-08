# 5.0.1: usable by agents (2026-12-08)

Fixes after reviewing 5.0.0 against a player's run. `compiled.ROUTER` stays `5.0`, so stored units
are not routed again for this release.

## A run routes on its kernel

A run's `.toolkit` is a `git archive`, and `fkroute` is built rather than tracked, so a run made
from 5.0.0 had no kernel. Its first route found pip's fkroute 0.2.0 and stopped on
`KernelMismatch`.

- `kickoff/new_run.py` and `kickoff/upgrade_run.py` now read `KERNEL` from the toolkit at SHA. They
  check that the kernel built at the tree's root is that version, in a child Python that cannot
  see site-packages, and copy it into `.toolkit`.
- A missing or stale build stops the kickoff before anything is written, naming
  `tools/native_build.py`. `--no-kernel` makes the run without a kernel.
- `kickoff/join.py` keeps the kernel optional, since building it needs cargo, but no longer
  copies a stale one. (`f757ccc`)

## `fk apply`

The player's `fk apply` said "unknown command". It now runs the build script's game lines alone
(diff, live stock, apply and the script's `stop_on`) on the layout the last build wrote. It runs
under the build lock, so it never pastes a layout that a running build is still writing.
TOOLKIT.md has its row. (`d94568d`)

## The fuzz set's failed nets and wrong lanes

All of these are on the 190 designs of `tools/fuzz_bench.py`:

- **z1_26 (WRONG-LANE).**
  - **Bug:** a tile ridden on another net's belt and also side-loaded by this net's own belt
    kept one way in, so the search missed that the side feed hits an underground's closed side.
  - **Fix:** each side entry keeps its own move, and such tiles are checked once lanes settle.
- **z3_5 n5 (not routed).** Its re-route was a lone drop belt whose end pointed into another
  net's belt. A belt of one plain net that nothing of its own feeds may now face any clear way,
  back included.
  - The SPILL that started it is a lost share mark on n2's belts after negotiation, which the
    repair now recovers. It is not yet traced.
- **z3_43 n2, n6.** Machine m6 is boxed in by its placement: the frame's corner, with m1 and m3
  against its other two sides.
  - The judge now classes both nets as design-bound, "boxed in by its placement", not as
    "not routed".
  - SPEC J3's list of design bounds does not name placement yet.

Fuzz set, 5.0.0 → 5.0.1:

| Measure | 5.0.0 | 5.0.1 |
|---|---|---|
| Nets failed | 3 | 2, both z3_43's, design-bound |
| WRONG-LANE checks | 1 | 0 |
| Asked rate delivered | 86.7% | 87.2% |
| Nets at zero | 136 | 134 |
| Seconds | 97.9 | 102.4 |

`tests/test_fuzz_cases.py` covers the three cases (J1, J2, J3). The new tree fields are not
mirrored by `fkroute.NativeTree` (M1) yet: the Rust port's parity work needs them.

## The rehearsal

`tools/rehearse_v1.py` (and `rehearse_perception.py`) now build with `--wait` and import the gears
plot into `world.fk` as START.md says. On a laptop server, from a fresh run made by `new_run`:
- the plant: 34 of 35 entities built (the iron chest and reactor are not in the kit);
- gears.fk: 35 of 35 built, first gears after 65 s.

## Measured

- `tools/router_tests.py --full`: 893 of 893.
- `tools/spec_status.py`: 80 promises, 75 tested, 0 red.
- `tests/golden/steps.json`: unchanged.
