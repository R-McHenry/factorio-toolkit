# mod-redmod

A megabase mod from lab-session, copied as the lab built it: `lab-session/fk-run/lab/redmod/`. `design.fk` is that folder's `lab_feed.fk` (`redmod` alone at (4, 4)); the other `.fk` and Literal files are the ones it imports, as they were in the lab folder (the lab's copy, not `fk-run/game`'s, which may have moved on). `layout.fkp` is the lab's `lab_feed.fkp`: the design's own entities and poles; the lab's stand-ins (infinity chests, loaders, pipes, the energy interface) were written into the world by `standin.feed` and are not in it, so the oracle's own feed stands on free tiles.

## Rates

Product: advanced-circuit, 5.0402/s. one blue chain's advanced-circuit at its 4.1666 packs/s (chain-bluchain): fkcore.plan's row for advanced-circuit, 5.0402/s; bluchain.fk: 'Each module output feeds one stack', two identical pack stacks, so each output port half.

Inputs from the toolkit's ratio calculator, not by hand: `fkcore.plan.plan('advanced-circuit', 5.0402/s)` with assembling machine 3, electric furnaces and productivity module 2 in every crafter that takes it (the kinds in `pucells.fk`), raw: petroleum-gas. Raw inputs:

- coal: 3.4446/s
- copper-ore: 12.9344/s
- iron-ore: 5.8535/s
- petroleum-gas: 68.8928/s

- plan note: oil: petroleum-gas is a raw input here, its refineries and crude oil not planned

| End | Role | Item | Ask /s | From |
|---|---|---|---|---|
| redmod/r_a | consumer | advanced-circuit | 2.5201 | 5.0402 x 0.5 |
| redmod/r_b | consumer | advanced-circuit | 2.5201 | 5.0402 x 0.5 |
| redmod/cu_in | driver | copper-ore | 12.9344 | the plan's 12.9344/s |
| redmod/fe_in | driver | iron-ore | 5.8535 | the plan's 5.8535/s |
| redmod/gas_in | driver | petroleum-gas | 68.8928 | the plan's 68.8928/s |
| redmod/coal_in | driver | coal | 3.4446 | the plan's 3.4446/s |

Ports take no `rate=` in `.fk` today (SPEC A5, widened 12-07 by Rory to any end), so `asks.json` is the record. Written the way the source will carry them:

```
port r_a     : out advanced-circuit rate=2.5201/s @e40
port r_b     : out advanced-circuit rate=2.5201/s @e36
port cu_in   : in  copper-ore | copper-ore rate=12.9344/s @s3
port fe_in   : in  iron-ore | iron-ore rate=5.8535/s @s13
port gas_in  : in  petroleum-gas rate=68.8928/s @s29
port coal_in : in  coal rate=3.4446/s @s35
```

The lab's force had hand size 4 and bulk hand size 12 (`out/force.json`, inserter capacity research); `build.json` records it, the offline judge uses it, and the oracle's force needs it too.

Driver ends are free supply in the oracle (O2); their figures are what the routes inside must carry, and only the consumer ends are admitted on (C2).

## Status

See `docs/notes-corpus.md` (the bay triage): elaboration on main, the offline judge's figure on this layout, and the route step's figure.

## What the design can make

Its 10 red-circuit assemblers make 5.282/s at full speed (the rate model), above the 5.04/s the two
ports ask together. But `RedPair` feeds `r_a` from 3 RedB cells and `r_b` from 2, so the split is
about 3.17 : 2.11, and `r_b`'s ask of 2.52 is design-bound at about 2.11 (oracle 2.07). The asks
stay as written (C4); an even split was my reading of bluchain's "each module output feeds one
stack". Rory's call whether to rewrite them 3:2.
