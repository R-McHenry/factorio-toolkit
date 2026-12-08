# mod-engmod

A megabase mod from lab-session, copied as the lab built it: `lab-session/fk-run/lab/engmod/`. `design.fk` is that folder's `lab_feed.fk` (`engmod` alone at (4, 4)); the other `.fk` and Literal files are the ones it imports, as they were in the lab folder (the lab's copy, not `fk-run/game`'s, which may have moved on). `layout.fkp` is the lab's `lab_feed.fkp`: the design's own entities and poles; the lab's stand-ins (infinity chests, loaders, pipes, the energy interface) were written into the world by `standin.feed` and are not in it, so the oracle's own feed stands on free tiles.

## Rates

Product: engine-unit, 3.3602/s. one blue chain's engine-unit at its 4.1666 packs/s (chain-bluchain): fkcore.plan's row for engine-unit, 3.3602/s; bluchain.fk: 'Each module output feeds one stack', two identical pack stacks, so each output port half.

Inputs from the toolkit's ratio calculator, not by hand: `fkcore.plan.plan('engine-unit', 3.3602/s)` with assembling machine 3, electric furnaces and productivity module 2 in every crafter that takes it (the kinds in `pucells.fk`), raw: ores only. Raw inputs:

- iron-ore: 19.5427/s

- plan note: pipe: takes no productivity, so its assembling-machine-3s get no productivity-module-2

| End | Role | Item | Ask /s | From |
|---|---|---|---|---|
| engmod/eng_a | consumer | engine-unit | 1.6801 | 3.3602 x 0.5 |
| engmod/eng_b | consumer | engine-unit | 1.6801 | 3.3602 x 0.5 |
| engmod/fe_in | driver | iron-ore | 19.5427 | the plan's 19.5427/s |

Ports take no `rate=` in `.fk` today (SPEC A5, widened 12-07 by Rory to any end), so `asks.json` is the record. Written the way the source will carry them:

```
port eng_a : out engine-unit rate=1.6801/s @s21
port eng_b : out engine-unit rate=1.6801/s @s10
port fe_in : in  iron-ore | iron-ore rate=19.5427/s @s57
```

The lab's force had hand size 4 and bulk hand size 12 (`out/force.json`, inserter capacity research); `build.json` records it, the offline judge uses it, and the oracle's force needs it too.

Driver ends are free supply in the oracle (O2); their figures are what the routes inside must carry, and only the consumer ends are admitted on (C2).

## Status

See `docs/notes-corpus.md` (the bay triage): elaboration on main, the offline judge's figure on this layout, and the route step's figure.
