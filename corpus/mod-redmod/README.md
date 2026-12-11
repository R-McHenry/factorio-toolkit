# mod-redmod

A megabase mod from lab-session, copied as the lab built it: `lab-session/fk-run/lab/redmod/`. `design.fk` is that folder's `lab_feed.fk` (`redmod` alone at (4, 4)); the other `.fk` and Literal files are the ones it imports, as they were in the lab folder (the lab's copy, not `fk-run/game`'s, which may have moved on). `layout.fkp` is the lab's `lab_feed.fkp`: the design's own entities and poles; the lab's stand-ins (infinity chests, loaders, pipes, the energy interface) were written into the world by `standin.feed` and are not in it, so the oracle's own feed stands on free tiles.

## Rates

Product: advanced-circuit, 4.6328/s. **Lowered from the plan's 5.0402/s (Rory 12-08).** The plan's figure: one blue chain's advanced-circuit at its 4.1666 packs/s (chain-bluchain): fkcore.plan's row for advanced-circuit, 5.0402/s; bluchain.fk: 'Each module output feeds one stack', two identical pack stacks, so each output port half. This design's 10 last machines make 4.6328/s at full speed: each holds every module the source writes (productivity module 2 in every slot that takes it) and has 2..3 (mean 2.60) beacons of two speed module 2 in reach, where the plan's setup (mega_calc prod2b) counts 8 beacons a machine; at prod2b the plan's rate would take 6.2 of these machines. The oracle shows every module and beacon in place. So the ask is what the design makes at full speed, and the inputs follow from it.

Inputs from the toolkit's ratio calculator, not by hand: `fkcore.plan.plan('advanced-circuit', 4.6328/s)` with assembling machine 3, electric furnaces and productivity module 2 in every crafter that takes it (the kinds in `pucells.fk`), raw: petroleum-gas. Raw inputs:

- coal: 3.1662/s
- copper-ore: 11.8889/s
- iron-ore: 5.3804/s
- petroleum-gas: 63.3242/s

- plan note: oil: petroleum-gas is a raw input here, its refineries and crude oil not planned

| End | Role | Item | Ask /s | From |
|---|---|---|---|---|
| redmod/r_a | consumer | advanced-circuit | 2.52 | 4.6328 x 0.54395 |
| redmod/r_b | consumer | advanced-circuit | 2.083 | what its two RedB cells make at full speed (below) |
| redmod/cu_in | driver | copper-ore | 11.8889 | the plan's 11.8889/s |
| redmod/fe_in | driver | iron-ore | 5.3804 | the plan's 5.3804/s |
| redmod/gas_in | driver | petroleum-gas | 63.3242 | the plan's 63.3242/s |
| redmod/coal_in | driver | coal | 3.1662 | the plan's 3.1662/s |

Every figure is written in the source (SPEC A5, since main `9828793`): `rate=` on the port lines of `RedMod` in this entry's copy of `redmod.fk`, so `steps.asks` gives asks.json's figures (`tests/test_corpus.py` checks it):

```
port r_a     : out advanced-circuit        @(73, 40, e) rate=2.52/s
port r_b     : out advanced-circuit        @(73, 36, e) rate=2.083/s
port cu_in   : in  copper-ore | copper-ore @(3, 55, s) rate=11.8889/s
port fe_in   : in  iron-ore | iron-ore     @(13, 55, s) rate=5.3804/s
port gas_in  : in  petroleum-gas           @(29, 55, s) rate=63.3242/s
port coal_in : in  coal                    @(35, 55, s) rate=3.1662/s
```

The lab's force had hand size 4 and bulk hand size 12 (`out/force.json`, inserter capacity research); `build.json` records it, the offline judge uses it, and the oracle's force needs it too.

Driver ends are free supply in the oracle (O2); their figures are what the routes inside must carry, and only the consumer ends are admitted on (C2).

## Status

See `docs/notes-corpus.md` (the bay triage): elaboration on main, the offline judge's figure on this layout, and the route step's figure.

## What the design can make

Its 10 red-circuit assemblers make 5.282/s at full speed (the rate model). `RedPair` feeds `r_a`
from 3 RedB cells and `r_b` from 2. The ask table (`steps.asks`) has the two cells behind `r_b`
(the driver `redmod/rp/r_b`) supplying 2.083/s at full speed with their modules and beacons
(SPEC A2), so `r_b` asks 2.083/s: what its cells make. An ask of 2.1128/s (4.6328 x 0.45605)
stood here until 2026-12-11; no layout can meet it, since it is above what the machines behind
the port make, and the judge graded it design-bound ("the net's drivers supply 2.08/s and
redmod/r_b asks 2.11/s"). The oracle measured 2.078/s at `r_b` on the stored layout, in line with
2.083. `r_a` keeps 2.52/s, below the 3 cells' make. The outer asks now total 4.603/s.

The oracle's record (`admitted.json`) is measured against 2.083/s at `r_b`.

## The stored layout (2026-12-11)

`layout.fkp` is the router's own, round 2 of `corpus/ROUNDS.json` (`tools/corpus.py route mod-redmod --write`), judged complete and admitted by the oracle at Factorio 2.1.27. It replaces the layout stored before: the judge read interior nets of the layout stored before as short, with the outer consumers met.
