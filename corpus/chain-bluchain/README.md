# chain-bluchain

A megabase chain from lab-session, copied as the lab built it: `lab-session/fk-run/lab/bluchain/`. `design.fk` is that folder's `lab_feed.fk` (`bluchain` alone at (4, 4)); the other `.fk` and Literal files are the ones it imports, as they were in the lab folder (the lab's copy, not `fk-run/game`'s, which may have moved on). `layout.fkp` is the lab's `lab_feed.fkp`: the design's own entities and poles; the lab's stand-ins (infinity chests, loaders, pipes, the energy interface) were written into the world by `standin.feed` and are not in it, so the oracle's own feed stands on free tiles.

## Rates

Product: chemical-science-pack, 4.175/s. half of bay-blubay's 8.35/s: MEGABASE-PLAN.md: 1000 SPM of each colour, 16.7/s, over 2 BLUE bay(s): 8.35/s a bay, 4.175/s on each of its two chain belts (out_a, out_b); section 3 writes the chain's target as 4.2 (4.175 rounded).

Inputs from the toolkit's ratio calculator, not by hand: `fkcore.plan.plan('chemical-science-pack', 4.175/s)` with assembling machine 3, electric furnaces and productivity module 2 in every crafter that takes it (the kinds in `pucells.fk`), raw: sulfur, petroleum-gas. Raw inputs:

- coal: 3.4516/s
- copper-ore: 12.9606/s
- iron-ore: 25.4473/s
- petroleum-gas: 69.0323/s
- sulfur: 1.6835/s

- plan note: pipe: takes no productivity, so its assembling-machine-3s get no productivity-module-2
- plan note: oil: petroleum-gas is a raw input here, its refineries and crude oil not planned

| End | Role | Item | Ask /s | From |
|---|---|---|---|---|
| bluchain/blu | consumer | chemical-science-pack | 4.175 | 4.175 |
| bluchain/fe_in | driver | iron-ore | 25.4473 | the plan's 25.4473/s |
| bluchain/cu_in | driver | copper-ore | 12.9606 | the plan's 12.9606/s |
| bluchain/coal_in | driver | coal | 3.4516 | the plan's 3.4516/s |
| bluchain/gas_in | driver | petroleum-gas | 69.0323 | the plan's 69.0323/s |
| bluchain/sulfur_in | driver | sulfur | 1.6835 | the plan's 1.6835/s |

Ports take no `rate=` in `.fk` today (SPEC A5, widened 12-07 by Rory to any end), so `asks.json` is the record. Written the way the source will carry them:

```
port blu       : out chemical-science-pack rate=4.175/s @s78
port fe_in     : in  iron-ore | iron-ore rate=25.4473/s @s13
port cu_in     : in  copper-ore | copper-ore rate=12.9606/s @s3
port coal_in   : in  coal rate=3.4516/s @s35
port gas_in    : in  petroleum-gas rate=69.0323/s @s29
port sulfur_in : in  sulfur | sulfur rate=1.6835/s @s100
```

Driver ends are free supply in the oracle (O2); their figures are what the routes inside must carry, and only the consumer ends are admitted on (C2).

## Status

See `docs/notes-corpus.md` (the bay triage): elaboration on main, the offline judge's figure on this layout, and the route step's figure.
