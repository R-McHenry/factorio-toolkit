# 66-power-robust: PLAN-POWER P7, power robustness and the wire cap (2026-11-12)

The plan is `..\assessment-20261111\PLAN-POWER.md`, P7.

Rory 11-12 asked for "some level of robustness option". He offered tiers, a cut budget, and a
seed with growing boxes, and ruled: "Wires dont matter, use the distance to consider poles
connected", and "a pole cant have more then 6 wires attached ... worth a check and warning".

## What it does

- **`fkcore/robust.py` (new, pure).** `Net` is the reach graph: poles within wire reach are
  connected, and power domains stay apart. One root never goes; the world grid's poles hang off
  it, and so does every pole that powers a grid source.
  - **Stranded draw:** what goes dark when a pole goes, less the loads only its own supply area
    covers. Tarjan finds the cut poles; each one is then weighed by one walk.
  - **No root:** a network with no root is taken as fed through its heaviest part.
  - **Never lost:** the world grid's poles.
  - **`faults(spec)`:**
    - tier 1: no pole strands anything;
    - tier 2: tier 1 with any one pole gone too (n passes; checked only when tier 1 holds);
    - budget x%: weighed by draw (kW), or by load count when nothing has a known draw.
  - **`seed_split(seed)`:** grows boxes by box (Chebyshev) distance under union-find. It gives
    the first radius whose poles are two networks.
- **`cover.cover_power(..., robust=Spec)`.** After the prune, `_hold` repairs:
  - the seed comes first, then the worst fault;
  - it first builds DNP poles already laid out (`_wake`);
  - otherwise it lays a chain of new poles with the bridge search (`_chain`, the allowed kinds in
    order), inside the box for a seed split;
  - what no chain can fix is a `power-fragile` check.

  The report gets `robust_lines` and `robust_added`. `cover_power_units` passes the spec to
  its last pass, which judges the whole layout.
- **`flow`:**
  - `cover power --robust 1|2|x%` and `--seed X,Y`;
  - `--seed` alone takes the `power grid` pole, turned into the factory frame;
  - power domains say "not judged yet".
- **`cover.wire_cap`** runs on every cover power. `codec.pole_wires` (MST, at most
  `MAX_POLE_WIRES` = 5) is compared with the reach networks. Where the cap splits one, a
  `wire-cap` check names the pole at the cap. Otherwise it is silent, so the goldens hold.
  `codec.pole_reach_edges` is now cell-bucketed, giving the same pairs in the same order (tested
  against the all-pairs loop).
- **Docs:** TOOLKIT.md has the `cover power` paragraph and both codes.

## Numbers

A row of 6 assemblers on the grid:

| Option | Poles |
|---|---|
| plain | 6 |
| `--robust 1` | 11 |
| `--robust 2` | 16 |
| `--robust 90%` | 6 |

The repair poles stand beside the poles they back up: a chain one tile over.

## Open

- **The wire cap.** Rory thinks 6; the code says 5, which is 1.1's number. One lab check
  settles it. In the same lab, check whether 2.0 re-wires a mined pole's neighbours (PLAN-POWER
  "Wiring").
- **Power domains:** not judged.
- **Repair placement:** it lays the fewest poles per cut, not the fewest overall, and tier 2
  can be slow on megabase sizes (n x linear).
- **`test_cut_wires`** `test_lined_up_the_wire_comes_back` fails on main as well (circuit wires).
