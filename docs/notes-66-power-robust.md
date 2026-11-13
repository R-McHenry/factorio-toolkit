# 66-power-robust: PLAN-POWER P7, power robustness and the wire cap (2026-11-12)

The plan is `..\assessment-20261111\PLAN-POWER.md`, P7.

Rory 11-12 asked for "some level of robustness option". He offered tiers, a cut budget, and a
seed with growing boxes, and ruled: "Wires dont matter, use the distance to consider poles
connected", and "a pole cant have more then 6 wires attached ... worth a check and warning".

The first build lost one pole at a time; on real builds tier 2 "did exactly what you expected
and simply doubled up all the poles", and took 11 to 19 minutes. Rory then redefined a loss:
"change our definition of 'remove a pole' to include removing any other pole within reach of it
too", and "the area we block out might have to be quite large, like 30 to 50 tiles". Tier 2 is
withdrawn.

## What it does

- **`fkcore/robust.py` (new, pure).** `Net` is the reach graph: poles within wire reach are
  connected, and power domains stay apart. One root never goes; the world grid's poles hang off
  it, and so does every pole that powers a grid source.
  - **A loss (`area(v, width)`):** the pole and every pole in its wire reach, or with `--area N`
    every pole in the N-wide box round it.
  - **Stranded draw:** what goes dark, less the loads only the lost poles cover.
  - **The judge:** for each pole, a walk near the lost area first (the poles next to it joined
    to each other without it, within the area plus 3 reaches); the whole network only when
    that does not settle it. Tested against the whole-network judge on random layouts.
  - **No root:** a network with no root is taken as fed through its heaviest part.
  - **Never lost:** the world grid's poles.
  - **`faults(spec)`:**
    - tier 1: no loss strands anything;
    - budget x%: weighed by draw (kW), or by load count when nothing has a known draw.
  - **`seed_split(seed)`:** grows boxes by box (Chebyshev) distance under union-find. It gives
    the first radius whose poles are two networks.
- **`cover.cover_power(..., robust=Spec)`.** After the prune, `_hold` repairs:
  - the seed comes first, then the faults, every fault in a round that touches no pole an
    earlier repair of the round touched, then a new judge (one repair a round was the 11 to 19
    minutes);
  - it first builds DNP poles already laid out (`_wake`);
  - otherwise it lays a chain of new poles with the bridge search (`_chain`, the allowed kinds in
    order) on spots outside the lost area (`_Away`), inside the box for a seed split;
  - what no chain can fix is a `power-fragile` check.

  The report gets `robust_lines` and `robust_added`. `cover_power_units` passes the spec to
  its last pass, which judges the whole layout.
- **`flow`:**
  - `cover power --robust 1|x%`, `--area N` and `--seed X,Y`;
  - `--seed` alone takes the `power grid` pole, turned into the factory frame;
  - power domains say "not judged yet".
- **`cover.wire_cap`** runs on every cover power. `codec.pole_wires` (MST, at most
  `MAX_POLE_WIRES` = 5) is compared with the reach networks. Where the cap splits one, a
  `wire-cap` check names the pole at the cap. Otherwise it is silent, so the goldens hold.
  `codec.pole_reach_edges` is now cell-bucketed, giving the same pairs in the same order (tested
  against the all-pairs loop).
- **Docs:** TOOLKIT.md has the `cover power` paragraph and both codes.

## Numbers

The first definition (one pole at a time), on real builds' tier checkpoints:

| Build | plain | 5% | tier 1 | tier 2 |
|---|---|---|---|---|
| fk-s3 (784 loads) | 580 poles, 23 s | 620, 34 s | 741, 47 s | 936, 689 s |
| fk-start-def (1595 loads) | 672, 11 s | 745, 39 s | 938, 60 s | 1266, 1155 s |

Plain cover is a tree between modules: one pole strands 97 to 98% of the draw. The repair
poles stood beside the poles they backed up.

## Open

- **The wire cap.** Rory thinks 6; the code says 5, which is 1.1's number. One lab check
  settles it. In the same lab, check whether 2.0 re-wires a mined pole's neighbours (PLAN-POWER
  "Wiring").
- **Power domains:** not judged.
- **Repair placement:** it lays the fewest poles per cut, not the fewest overall.
- **fk-t6:** plain cover takes 56 minutes on 3.4.3 (main is the same on fk-start-def); not
  this branch's.
- **`test_cut_wires`** `test_lined_up_the_wire_comes_back` fails on main as well (circuit wires).
