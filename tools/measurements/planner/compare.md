# The rate planner against Lua mode (planner pass 34)

Offline, no game started. For each of the 33 corpus designs (`C:\fk\corpus\*\design.fk`, elaborated as each `entry.txt` states, its force's research included), the rate planner (`fk.api.rate_plan`, `fk rates SOURCE`) is run on the design and its ask table, and compared with the Lua-mode figures stored by the last measured pass (corpus pass 22, `scratchpad\corp22\runs\*.json`). Difference = (planner - Lua mode) / Lua mode.

## What the stored runs hold

Each run stored, of Lua mode's measurement, two things only: `lua`, the figure at each end of the design's top level (its supplies and its output sinks, and the top-level machine ports of sushi-red), and `lua_lines`, the first six lines of its report: the force line, the settling line and the first four recipe lines (`RECIPE: N of N machines made ITEM r/s`, recipes in name order). So the comparison is at the ends and at those recipes. Lua mode stored no figure at any machine connection: the per-connection rows its measurement holds (`Measurement.rows`) were not kept by the driver (`corp22\drive.py` keeps `figures(lua)` at the top ends and `lua.lines[:6]`).

**521 figures compared, 438 within 2%, 83 not.**

Machine connections: the planner gives 3583 machine-connection rows over the corpus. Lua mode stored a figure at four of them, sushi-red's top-level ports on its two pack makers (`a1.feed`, `a1.take`, `a2.feed`, `a2.take`); all four match exactly. For the other 3579 Lua mode stored no figure (see the last sections).

## Summary of the differences

- 59 from research (Lua mode right): every design measured under research all whose chain holds steel, plastic, low density structure or processing units. Level 1 of each recipe-productivity technology (+10%) is in the game; the nominal rate (A2) the planner, the asks and the judge all use counts modules and beacons only. Checked against the machines' own productivity: a chemical plant on plastic at +18% predicts the planner 8.5% above Lua mode on gas and coal (seen 7.8-8.7%); an assembler 3 on processing units at +24% predicts 8.1% (seen 8.2-8.5% on copper and iron ore); electric furnaces on steel at +12% predict 8.9% wherever steel is the whole input. Where the planner calls the output short by design (bay-purbay, chain-purchain, bay-pubay) the game makes more for the same reason.
- 13 from Lua mode's reading (planner right): a recipe line counts fewer machines than the design holds; furnaces waiting between crafts at the window's reads drop out. Fixed in `fk/oracle/lua_mode.py` (the layout's stated recipe stands in), unrun.
- 4 in smelter-stack: the split of three like supplies (first come in Lua mode, alike in the planner) and coal still filling fuel slots.
- 2 where Lua mode served a pair of like supply ends unequally; the pair's sum is compared in the account.
- 5 just over 2% (2.0-2.7%) where Lua mode runs a stretch of a chain above what its outputs use (still filling, within its noise).

## Loose ends

Designs whose output Lua mode makes less of than its ask (under A7's 99%). Compared like the rest above; listed here as the corpus's loose ends. `planner at the ask` is the most the planner says the design makes; `planner at the made rate` plans the design with `outputs={port: what Lua mode made}` and gives the ends there.

| design | output | ask | Lua mode makes | share | planner at the ask | planner at the made rate (ends) |
|---|---|---|---|---|---|---|
| bay-blubay | .out_a | 3.1984 | 3.1556 | 98.7% | 3.1490 (short) | .f_gas_in 104.134, .h_sulfur 2.539, .out_a 3.149, .out_b 3.149, .s0n 2.603, .s0s 2.603, .s1n 9.775, .s1s 9.775, .s2n 19.193, .s2s 19.193 |
| bay-blubay | .out_b | 3.1984 | 3.1556 | 98.7% | 3.1490 (short) | .f_gas_in 104.134, .h_sulfur 2.539, .out_a 3.149, .out_b 3.149, .s0n 2.603, .s0s 2.603, .s1n 9.775, .s1s 9.775, .s2n 19.193, .s2s 19.193 |
| bay-efbay | .out | 0.9500 | 0.7333 | 77.2% | 0.7280 (short) | .f_gas_in 49.754, .out 0.728, .s0n 1.244, .s0s 1.244, .s1n 4.671, .s1s 4.671, .s2n 16.623, .s2s 16.623, .s3n 6.500, .s3s 6.500 |
| bay-grnbay | .out_a | 7.5122 | 7.3500 | 97.8% | 7.3427 (short) | .out_a 7.343, .out_b 7.343, .s0n 5.158, .s0s 5.158, .s1n 24.986, .s1s 24.986 |
| bay-grnbay | .out_b | 7.5122 | 7.3500 | 97.8% | 7.3427 (short) | .out_a 7.343, .out_b 7.343, .s0n 5.158, .s0s 5.158, .s1n 24.986, .s1s 24.986 |
| bay-pmbay | .out | 1.5100 | 1.4944 | 99.0% | 1.5100 | .f_gas_in 102.135, .out 1.494, .s0n 2.553, .s0s 2.553, .s1n 12.842, .s1s 12.842, .s2n 7.029, .s2s 7.029 |
| bay-pubay | .out | 4.5000 | 4.3778 | 97.3% | 4.0657 (short) | .f_acid_in 16.394, .f_gas_in 89.634, .out 4.066, .s0n 2.241, .s0s 2.241, .s1n 28.559, .s1s 28.559, .s2n 8.414, .s2s 8.414, .s3n 27.417, .s3s 27.417 |
| bay-purbay | .out_a | 1.7854 | 1.7667 | 98.9% | 1.6516 (short) | .h_electric_furnace 0.888, .h_productivity_module 0.888, .out_a 1.652, .out_b 1.652, .s0n 28.943, .s0s 28.943, .s1n 6.660, .s1s 6.660 |
| bay-purbay | .out_b | 1.7854 | 1.7667 | 98.9% | 1.6516 (short) | .h_electric_furnace 0.888, .h_productivity_module 0.888, .out_a 1.652, .out_b 1.652, .s0n 28.943, .s0s 28.943, .s1n 6.660, .s1s 6.660 |
| chain-pmchain | .pm | 0.7500 | 0.7389 | 98.5% | 0.7500 | .coal_in 2.525, .cu_in 12.699, .fe_in 6.951, .gas_in 50.498, .pm 0.739 |

bay-efbay and bay-grnbay: the planner agrees with Lua mode (0.7% and 0.1%): the designs cannot make their asks. bay-blubay: both short by 1.3-1.5%. bay-pubay and bay-purbay: the planner is lower than Lua mode by the research gap above. bay-pmbay and chain-pmchain: the planner makes the ask, Lua mode 1.0-1.5% under it (within its noise).

## Every difference over 2%

| design | figure | planner | Lua mode | difference | account |
|---|---|---|---|---|---|
| bay-blubay | end .f_gas_in | 104.1344 | 97.4444 | +6.87% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on plastic-bar, steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| bay-blubay | end .s0n | 2.6034 | 2.4333 | +6.99% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on plastic-bar, steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| bay-blubay | end .s0s | 2.6034 | 2.4389 | +6.74% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on plastic-bar, steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| bay-blubay | end .s2n | 19.1935 | 18.6944 | +2.67% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on plastic-bar, steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| bay-blubay | end .s2s | 19.1935 | 18.6944 | +2.67% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on plastic-bar, steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| bay-blubay | recipe copper-plate -> copper-plate (16 machines in Lua mode's line, 22 in the design) | 21.8969 | 20.5560 | +6.52% | Lua-mode reading: the line counts 16 machines where the design has 22; a furnace waiting between crafts at a window's reads has no recipe (get_recipe() is nil) and was dropped from its recipe's line (fixed in fk/oracle/lua_mode.py this pass, unrun). The planner is right. Research also: research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on plastic-bar, steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| bay-efbay | end .f_gas_in | 49.7540 | 45.7778 | +8.69% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on plastic-bar, steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| bay-efbay | end .s0n | 1.2438 | 1.1444 | +8.69% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on plastic-bar, steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| bay-efbay | end .s0s | 1.2438 | 1.1444 | +8.69% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on plastic-bar, steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| bay-efbay | end .s2n | 16.6226 | 15.4500 | +7.59% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on plastic-bar, steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| bay-efbay | end .s2s | 16.6226 | 15.4500 | +7.59% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on plastic-bar, steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| bay-grnbay | end .s0n | 5.1578 | 5.2778 | -2.27% | Lua mode runs this part of the chain 2.0-2.7% above what the design's outputs use, while the outputs themselves agree within 0.6%: the surplus is items still filling machine buffers in the stored windows, inside Lua mode's settling (1% a window, O4) and the corpus's 2% noise (C7). In steady state the planner's figure (what the outputs consume) is the likelier; a longer run would say. |
| bay-grnbay | end .s0s | 5.1578 | 5.2778 | -2.27% | Lua mode runs this part of the chain 2.0-2.7% above what the design's outputs use, while the outputs themselves agree within 0.6%: the surplus is items still filling machine buffers in the stored windows, inside Lua mode's settling (1% a window, O4) and the corpus's 2% noise (C7). In steady state the planner's figure (what the outputs consume) is the likelier; a longer run would say. |
| bay-grnbay | recipe copper-plate -> copper-plate (6 machines in Lua mode's line, 10 in the design) | 11.5535 | 11.2440 | +2.75% | Lua-mode reading: the line counts 6 machines where the design has 10; a furnace waiting between crafts at a window's reads has no recipe (get_recipe() is nil) and was dropped from its recipe's line (fixed in fk/oracle/lua_mode.py this pass, unrun). The planner is right. |
| bay-ldsbay | end .f_gas_in | 116.1837 | 100.1111 | +16.05% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on low-density-structure, plastic-bar, steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| bay-ldsbay | end .s0n | 2.9046 | 2.5333 | +14.65% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on low-density-structure, plastic-bar, steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| bay-ldsbay | end .s0s | 2.9046 | 2.4722 | +17.49% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on low-density-structure, plastic-bar, steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| bay-ldsbay | end .s1n | 16.4746 | 15.7389 | +4.67% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on low-density-structure, plastic-bar, steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| bay-ldsbay | end .s1s | 16.4746 | 15.4000 | +6.98% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on low-density-structure, plastic-bar, steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| bay-ldsbay | end .s3n | 10.9293 | 9.4667 | +15.45% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on low-density-structure, plastic-bar, steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| bay-ldsbay | end .s3s | 10.9293 | 9.1833 | +19.01% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on low-density-structure, plastic-bar, steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| bay-ldsbay | recipe copper-plate -> copper-plate (45 machines in Lua mode's line, 54 in the design) | 54.8387 | 50.8500 | +7.84% | Lua-mode reading: the line counts 45 machines where the design has 54; a furnace waiting between crafts at a window's reads has no recipe (get_recipe() is nil) and was dropped from its recipe's line (fixed in fk/oracle/lua_mode.py this pass, unrun). The planner is right. Research also: research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on low-density-structure, plastic-bar, steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| bay-ldsbay | recipe iron-plate -> iron-plate (26 machines in Lua mode's line, 26 in the design) | 24.4816 | 20.8720 | +17.29% | Lua-mode reading: the line counts all 26 furnaces in its last window, but a furnace with no recipe at a window's reads (get_recipe() is nil while it waits) drops out of that window, and the line is the mean of three windows, so it reads low. Fixed in fk/oracle/lua_mode.py this pass, unrun. The planner is right. Research also: research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on low-density-structure, plastic-bar, steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| bay-ldsbay | recipe plastic-bar -> plastic-bar (16 machines in Lua mode's line, 16 in the design) | 13.7097 | 12.8220 | +6.92% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on low-density-structure, plastic-bar, steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| bay-pmbay | end .f_gas_in | 103.1980 | 94.5556 | +9.14% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on plastic-bar); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| bay-pmbay | end .s0n | 2.5800 | 2.3556 | +9.53% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on plastic-bar); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| bay-pmbay | end .s0s | 2.5800 | 2.3722 | +8.76% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on plastic-bar); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| bay-pubay | end .f_gas_in | 89.6336 | 82.8889 | +8.14% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on plastic-bar, processing-unit); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| bay-pubay | end .out | 4.0657 | 4.3778 | -7.13% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on plastic-bar, processing-unit); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| bay-pubay | end .s0n | 2.2408 | 1.9278 | +16.24% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on plastic-bar, processing-unit); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| bay-pubay | end .s2n | 8.4142 | 7.8444 | +7.26% | split: Lua mode served this end and .s2s unequally (first come); the two together, planner 16.828 against Lua mode 16.850, agree within 0.1%. Neither side is wrong. |
| bay-pubay | end .s2s | 8.4142 | 9.0056 | -6.57% | split: Lua mode served this end and .s2n unequally (first come); the two together, planner 16.828 against Lua mode 16.850, agree within 0.1%. Neither side is wrong. |
| bay-purbay | end .h_electric_furnace | 0.8880 | 0.9556 | -7.07% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| bay-purbay | end .h_productivity_module | 0.8880 | 0.9556 | -7.07% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| bay-purbay | end .out_a | 1.6516 | 1.7667 | -6.51% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| bay-purbay | end .out_b | 1.6516 | 1.7667 | -6.51% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| bay-purbay | end .s1n | 6.6597 | 7.2611 | -8.28% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| bay-purbay | end .s1s | 6.6597 | 7.2611 | -8.28% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| bay-purbay | recipe iron-stick -> iron-stick (2 machines in Lua mode's line, 2 in the design) | 13.3194 | 14.4890 | -8.07% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| bay-purbay | recipe production-science-pack -> production-science-pack (8 machines in Lua mode's line, 8 in the design) | 3.3032 | 3.5330 | -6.50% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| bay-purbay | recipe rail -> rail (4 machines in Lua mode's line, 4 in the design) | 26.6389 | 29.0220 | -8.21% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| bay-redbay | recipe copper-plate -> copper-plate (12 machines in Lua mode's line, 12 in the design) | 13.4408 | 12.4220 | +8.20% | Lua-mode reading: the line counts all 12 furnaces in its last window, but a furnace with no recipe at a window's reads (get_recipe() is nil while it waits) drops out of that window, and the line is the mean of three windows, so it reads low. Fixed in fk/oracle/lua_mode.py this pass, unrun. The planner is right. |
| bay-redbay | recipe iron-plate -> iron-plate (12 machines in Lua mode's line, 20 in the design) | 21.6787 | 20.0220 | +8.27% | Lua-mode reading: the line counts 12 machines where the design has 20; a furnace waiting between crafts at a window's reads has no recipe (get_recipe() is nil) and was dropped from its recipe's line (fixed in fk/oracle/lua_mode.py this pass, unrun). The planner is right. |
| bay-rfbay | end .s1n | 9.4795 | 9.1778 | +3.29% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| bay-rfbay | end .s1s | 9.4795 | 9.1889 | +3.16% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| bay-rfbay | recipe electric-engine-unit -> electric-engine-unit (6 machines in Lua mode's line, 6 in the design) | 1.4032 | 1.4330 | -2.08% | Lua mode runs this part of the chain 2.0-2.7% above what the design's outputs use, while the outputs themselves agree within 0.6%: the surplus is items still filling machine buffers in the stored windows, inside Lua mode's settling (1% a window, O4) and the corpus's 2% noise (C7). In steady state the planner's figure (what the outputs consume) is the likelier; a longer run would say. |
| chain-bluchain | end .coal_in | 2.4718 | 2.2889 | +7.99% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on plastic-bar, steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| chain-bluchain | end .fe_in | 18.2238 | 17.5389 | +3.91% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on plastic-bar, steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| chain-bluchain | end .gas_in | 49.4369 | 45.7778 | +7.99% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on plastic-bar, steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| chain-bluchain | recipe copper-plate -> copper-plate (7 machines in Lua mode's line, 11 in the design) | 10.3954 | 9.8170 | +5.89% | Lua-mode reading: the line counts 7 machines where the design has 11; a furnace waiting between crafts at a window's reads has no recipe (get_recipe() is nil) and was dropped from its recipe's line (fixed in fk/oracle/lua_mode.py this pass, unrun). The planner is right. Research also: research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on plastic-bar, steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| chain-grnchain | end .cu_in | 5.1418 | 5.2778 | -2.58% | Lua mode runs this part of the chain 2.0-2.7% above what the design's outputs use, while the outputs themselves agree within 0.6%: the surplus is items still filling machine buffers in the stored windows, inside Lua mode's settling (1% a window, O4) and the corpus's 2% noise (C7). In steady state the planner's figure (what the outputs consume) is the likelier; a longer run would say. |
| chain-grnchain | recipe copper-cable -> copper-cable (2 machines in Lua mode's line, 2 in the design) | 14.2820 | 14.5780 | -2.03% | Lua mode runs this part of the chain 2.0-2.7% above what the design's outputs use, while the outputs themselves agree within 0.6%: the surplus is items still filling machine buffers in the stored windows, inside Lua mode's settling (1% a window, O4) and the corpus's 2% noise (C7). In steady state the planner's figure (what the outputs consume) is the likelier; a longer run would say. |
| chain-grnchain | recipe copper-plate -> copper-plate (3 machines in Lua mode's line, 5 in the design) | 5.7589 | 5.6220 | +2.43% | Lua-mode reading: the line counts 3 machines where the design has 5; a furnace waiting between crafts at a window's reads has no recipe (get_recipe() is nil) and was dropped from its recipe's line (fixed in fk/oracle/lua_mode.py this pass, unrun). The planner is right. |
| chain-pmchain | end .coal_in | 2.5629 | 2.3778 | +7.78% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on plastic-bar); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| chain-pmchain | end .gas_in | 51.2573 | 47.5556 | +7.78% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on plastic-bar); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| chain-pmchain | recipe copper-plate -> copper-plate (8 machines in Lua mode's line, 8 in the design) | 14.4365 | 13.9940 | +3.16% | Lua-mode reading: the line counts all 8 furnaces in its last window, but a furnace with no recipe at a window's reads (get_recipe() is nil while it waits) drops out of that window, and the line is the mean of three windows, so it reads low. Fixed in fk/oracle/lua_mode.py this pass, unrun. The planner is right. Research also: research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on plastic-bar); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| chain-puchain | end .acid_in | 9.0726 | 8.4444 | +7.44% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on plastic-bar, processing-unit); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| chain-puchain | end .coal_in | 2.4802 | 2.1167 | +17.17% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on plastic-bar, processing-unit); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| chain-puchain | end .cu_in | 40.9226 | 37.8056 | +8.25% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on plastic-bar, processing-unit); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| chain-puchain | end .fe_in | 30.3453 | 27.9778 | +8.46% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on plastic-bar, processing-unit); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| chain-puchain | end .gas_in | 49.6040 | 42.3333 | +17.17% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on plastic-bar, processing-unit); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| chain-puchain | recipe advanced-circuit -> advanced-circuit (10 machines in Lua mode's line, 10 in the design) | 3.6290 | 3.3720 | +7.62% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on plastic-bar, processing-unit); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| chain-puchain | recipe copper-cable -> copper-cable (15 machines in Lua mode's line, 15 in the design) | 113.6668 | 104.9780 | +8.28% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on plastic-bar, processing-unit); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| chain-puchain | recipe copper-plate -> copper-plate (30 machines in Lua mode's line, 30 in the design) | 45.8334 | 42.3440 | +8.24% | Lua-mode reading: the line counts all 30 furnaces in its last window, but a furnace with no recipe at a window's reads (get_recipe() is nil while it waits) drops out of that window, and the line is the mean of three windows, so it reads low. Fixed in fk/oracle/lua_mode.py this pass, unrun. The planner is right. Research also: research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on plastic-bar, processing-unit); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| chain-puchain | recipe electronic-circuit -> electronic-circuit (10 machines in Lua mode's line, 10 in the design) | 42.1436 | 39.1330 | +7.69% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on plastic-bar, processing-unit); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| chain-purchain | end .electric_furnace_in | 0.4440 | 0.4778 | -7.07% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| chain-purchain | end .productivity_module_in | 0.4440 | 0.4778 | -7.07% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| chain-purchain | end .pur | 1.6516 | 1.7722 | -6.81% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| chain-purchain | end .stone_in | 6.6597 | 7.2611 | -8.28% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| chain-purchain | recipe iron-stick -> iron-stick (1 machines in Lua mode's line, 1 in the design) | 6.6597 | 7.2560 | -8.22% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| chain-purchain | recipe production-science-pack -> production-science-pack (4 machines in Lua mode's line, 4 in the design) | 1.6516 | 1.7670 | -6.53% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| chain-purchain | recipe rail -> rail (2 machines in Lua mode's line, 2 in the design) | 13.3194 | 14.5220 | -8.28% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| chain-redchain | recipe iron-plate -> iron-plate (6 machines in Lua mode's line, 10 in the design) | 10.8394 | 10.2560 | +5.69% | Lua-mode reading: the line counts 6 machines where the design has 10; a furnace waiting between crafts at a window's reads has no recipe (get_recipe() is nil) and was dropped from its recipe's line (fixed in fk/oracle/lua_mode.py this pass, unrun). The planner is right. |
| chain-rfchain | end .fe_in | 9.2616 | 9.0333 | +2.53% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| mod-engmod | end .fe_in | 14.3061 | 13.8444 | +3.33% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| mod-engmod | recipe iron-plate -> iron-plate (13 machines in Lua mode's line, 13 in the design) | 16.0228 | 15.4110 | +3.97% | Lua-mode reading: the line counts all 13 furnaces in its last window, but a furnace with no recipe at a window's reads (get_recipe() is nil while it waits) drops out of that window, and the line is the mean of three windows, so it reads low. Fixed in fk/oracle/lua_mode.py this pass, unrun. The planner is right. Research also: research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on steel-plate); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| mod-redmod | end .coal_in | 3.1458 | 2.9000 | +8.48% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on plastic-bar); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| mod-redmod | end .gas_in | 62.9169 | 58.0000 | +8.48% | research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on plastic-bar); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| mod-redmod | recipe copper-plate -> copper-plate (8 machines in Lua mode's line, 11 in the design) | 13.2299 | 12.8440 | +3.00% | Lua-mode reading: the line counts 8 machines where the design has 11; a furnace waiting between crafts at a window's reads has no recipe (get_recipe() is nil) and was dropped from its recipe's line (fixed in fk/oracle/lua_mode.py this pass, unrun). The planner is right. Research also: research: the stored run's force is research all, which holds level 1 of each recipe-productivity technology (+10% on plastic-bar); the game, and so Lua mode, counts it, and the nominal rate (A2, fk/asks/nominal.py) the planner reuses does not. Lua mode is right. |
| smelter-stack | end coal1.take | 0.5184 | 0.5389 | -3.80% | split and settling: Lua mode serves its three ore chests first come (2.49, 2.49, 2.30) where the planner shares alike (2.40 each); their total, 7.28 against 7.20, is 1.1% apart. Coal 0.539 against 0.518 (+4%): the 24 stone furnaces burn 0.540/s at full speed and run at 96% here; the stored figure is what the chest gave, which still holds the fuel slots filling (5 coal a burner). Neither side is shown wrong beyond the split. |
| smelter-stack | end ore1.take | 2.4000 | 2.4944 | -3.79% | split and settling: Lua mode serves its three ore chests first come (2.49, 2.49, 2.30) where the planner shares alike (2.40 each); their total, 7.28 against 7.20, is 1.1% apart. Coal 0.539 against 0.518 (+4%): the 24 stone furnaces burn 0.540/s at full speed and run at 96% here; the stored figure is what the chest gave, which still holds the fuel slots filling (5 coal a burner). Neither side is shown wrong beyond the split. |
| smelter-stack | end ore2.take | 2.4000 | 2.4889 | -3.57% | split and settling: Lua mode serves its three ore chests first come (2.49, 2.49, 2.30) where the planner shares alike (2.40 each); their total, 7.28 against 7.20, is 1.1% apart. Coal 0.539 against 0.518 (+4%): the 24 stone furnaces burn 0.540/s at full speed and run at 96% here; the stored figure is what the chest gave, which still holds the fuel slots filling (5 coal a burner). Neither side is shown wrong beyond the split. |
| smelter-stack | end ore3.take | 2.4000 | 2.3000 | +4.35% | split and settling: Lua mode serves its three ore chests first come (2.49, 2.49, 2.30) where the planner shares alike (2.40 each); their total, 7.28 against 7.20, is 1.1% apart. Coal 0.539 against 0.518 (+4%): the 24 stone furnaces burn 0.540/s at full speed and run at 96% here; the stored figure is what the chest gave, which still holds the fuel slots filling (5 coal a burner). Neither side is shown wrong beyond the split. |

## What Lua mode would report for a full comparison

Per machine connection, what it moved: Lua mode already counts it. `lua_mode.result_rows` gives each ask-table row on a machine its `got` (a consumer: the machine's crafting cycles times the recipe's amount of the row's items; a driver: its finished sets times the products' amounts, over the counted seconds), in `Measurement.rows` as `JudgeRow(net, port, role, asked, ..., got, ...)`. A full comparison needs only that a measured pass keep those rows (net, port, role, got) and every recipe line, not the first six; the planner's `RatePlan.rows` have the same (net, port, role) keys. One fault in what Lua mode counts was found and fixed (unrun): a furnace that read no recipe at both reads of a window dropped out of its recipe's line and its rows came back with no figure; the layout's stated recipe now stands in.

## Lua mode caps each output end at its ask

Read in `fk/oracle/lua_mode.py`, no game: every sink of every group (an end of the world, or a chest no net empties) is metered by `Bank` at `sink_cap(row)`: the ask-table figure, 0 for a row with no figure or an intermittent one. In the move script a source's items go to a sink only `while allow[ix] >= 0` and up to `allow[ix]`; allowances are never negative (`sink_cap` is never below 0), so every sink is capped; the bank lets up to max(2 items, 5 s of the rate) wait, which allows bursts, not a higher mean. The kinds of output end the corpus uses: a top-level edge port (the 21 bays, chains and mods, the balancers' `.o*`, sushi-red's `.red`), a chest's fill port (hourglass `c*.fill`, smelter-stack `box1.fill`) and a buffer's chest (sushi-red `end.fill`, figure 0, takes nothing). All are capped. One branch counts a sink without moving anything: a group with supplies and machine consumers but no machine source (`#g.supply > 0 and #g.src == 0`, nd > 0) adds each sink's whole allowance to what it took each move. In the corpus only sushi-red's copper and gear groups have that shape, and their sink, `end.fill`, has figure 0, so it reads 0; a sink with a figure there would read its ask with no items behind it. No end is taken uncapped. Lua mode does read above an ask by a hair where a burst lands in the counted windows (chain-grnchain `.grn` 7.344 of 7.32).

## Machine connections the planner planned that Lua mode stored nothing for

| design | machine connection rows | duty from | duty to | not planned |
|---|---|---|---|---|
| balancer-4x4 | 0 | - | - | 0 |
| balancer-4x4-rory | 0 | - | - | 0 |
| bay-blubay | 406 | 0.1518 | 1.0000 | 4 |
| bay-efbay | 192 | 0.1428 | 1.0000 | 2 |
| bay-grnbay | 198 | 0.3656 | 1.0000 | 0 |
| bay-ldsbay | 352 | 0.1840 | 0.6630 | 8 |
| bay-pmbay | 202 | 0.1794 | 0.9975 | 4 |
| bay-pubay | 432 | 0.1558 | 0.8949 | 34 |
| bay-purbay | 192 | 0.7010 | 1.0000 | 0 |
| bay-redbay | 160 | 0.1417 | 0.9466 | 0 |
| bay-rfbay | 194 | 0.0341 | 0.9984 | 28 |
| bay-yelbay | 84 | 1.0000 | 1.0000 | 0 |
| chain-bluchain | 203 | 0.1419 | 0.9646 | 2 |
| chain-grnchain | 99 | 0.3645 | 0.9969 | 0 |
| chain-pmchain | 101 | 0.1782 | 0.9909 | 2 |
| chain-puchain | 234 | 0.1725 | 0.9067 | 17 |
| chain-purchain | 96 | 0.7010 | 1.0000 | 0 |
| chain-redchain | 80 | 0.1417 | 0.9466 | 0 |
| chain-rfchain | 97 | 0.0333 | 0.9755 | 14 |
| chain-yelchain | 42 | 1.0000 | 1.0000 | 0 |
| hourglass-16to16 | 0 | - | - | 0 |
| hourglass-16to4 | 0 | - | - | 0 |
| hourglass-24to24 | 0 | - | - | 0 |
| hourglass-32to16 | 0 | - | - | 0 |
| hourglass-32to32 | 0 | - | - | 0 |
| hourglass-4to16 | 0 | - | - | 0 |
| hourglass-8to8 | 0 | - | - | 0 |
| hourglass-uneven | 0 | - | - | 0 |
| hourglass-wall | 0 | - | - | 0 |
| mod-engmod | 75 | 0.4266 | 1.0000 | 0 |
| mod-redmod | 92 | 0.1978 | 1.0000 | 2 |
| smelter-stack | 48 | 0.9600 | 0.9600 | 0 |
| sushi-red | 4 | 1.0000 | 1.0000 | 0 |

Not planned, by reason: 
- the script moves no items for a pipe (pipe): 117 (bay-blubay c1/rm/pl/p1.gas_in, bay-blubay c1/rm/pl/p2.gas_in, bay-blubay c2/rm/pl/p1.gas_in, bay-blubay c2/rm/pl/p2.gas_in, bay-efbay c1/p1.gas_in, bay-efbay c2/p1.gas_in, ...)

## Every compared figure

| design | figure | planner | Lua mode | difference |
|---|---|---|---|---|
| balancer-4x4 | end .i0 | 15.0000 | 15.0000 | +0.00% |
| balancer-4x4 | end .i1 | 15.0000 | 15.0000 | +0.00% |
| balancer-4x4 | end .i2 | 15.0000 | 15.0000 | +0.00% |
| balancer-4x4 | end .i3 | 15.0000 | 15.0000 | +0.00% |
| balancer-4x4 | end .o0 | 15.0000 | 15.0000 | +0.00% |
| balancer-4x4 | end .o1 | 15.0000 | 15.0000 | +0.00% |
| balancer-4x4 | end .o2 | 15.0000 | 15.0000 | +0.00% |
| balancer-4x4 | end .o3 | 15.0000 | 15.0000 | +0.00% |
| balancer-4x4-rory | end .i0 | 15.0000 | 15.0000 | +0.00% |
| balancer-4x4-rory | end .i1 | 15.0000 | 15.0000 | +0.00% |
| balancer-4x4-rory | end .i2 | 15.0000 | 15.0000 | +0.00% |
| balancer-4x4-rory | end .i3 | 15.0000 | 15.0000 | +0.00% |
| balancer-4x4-rory | end .o0 | 15.0000 | 15.0000 | +0.00% |
| balancer-4x4-rory | end .o1 | 15.0000 | 15.0000 | +0.00% |
| balancer-4x4-rory | end .o2 | 15.0000 | 15.0000 | +0.00% |
| balancer-4x4-rory | end .o3 | 15.0000 | 15.0000 | +0.00% |
| bay-blubay | end .f_gas_in | 104.1344 | 97.4444 | +6.87% * |
| bay-blubay | end .h_sulfur | 2.5395 | 2.5444 | -0.19% |
| bay-blubay | end .out_a | 3.1490 | 3.1556 | -0.21% |
| bay-blubay | end .out_b | 3.1490 | 3.1556 | -0.21% |
| bay-blubay | end .s0n | 2.6034 | 2.4333 | +6.99% * |
| bay-blubay | end .s0s | 2.6034 | 2.4389 | +6.74% * |
| bay-blubay | end .s1n | 9.7754 | 9.9278 | -1.53% |
| bay-blubay | end .s1s | 9.7754 | 9.9278 | -1.53% |
| bay-blubay | end .s2n | 19.1935 | 18.6944 | +2.67% * |
| bay-blubay | end .s2s | 19.1935 | 18.6944 | +2.67% * |
| bay-blubay | recipe advanced-circuit -> advanced-circuit (20 machines in Lua mode's line, 20 in the design) | 7.6185 | 7.7330 | -1.48% |
| bay-blubay | recipe chemical-science-pack -> chemical-science-pack (24 machines in Lua mode's line, 24 in the design) | 6.2979 | 6.3110 | -0.21% |
| bay-blubay | recipe copper-cable -> copper-cable (14 machines in Lua mode's line, 14 in the design) | 54.3044 | 55.3560 | -1.90% |
| bay-blubay | recipe copper-plate -> copper-plate (16 machines in Lua mode's line, 22 in the design) | 21.8969 | 20.5560 | +6.52% * |
| bay-efbay | end .f_gas_in | 49.7540 | 45.7778 | +8.69% * |
| bay-efbay | end .out | 0.7280 | 0.7333 | -0.73% |
| bay-efbay | end .s0n | 1.2438 | 1.1444 | +8.69% * |
| bay-efbay | end .s0s | 1.2438 | 1.1444 | +8.69% * |
| bay-efbay | end .s1n | 4.6706 | 4.6833 | -0.27% |
| bay-efbay | end .s1s | 4.6706 | 4.6833 | -0.27% |
| bay-efbay | end .s2n | 16.6226 | 15.4500 | +7.59% * |
| bay-efbay | end .s2s | 16.6226 | 15.4500 | +7.59% * |
| bay-efbay | end .s3n | 6.5000 | 6.5111 | -0.17% |
| bay-efbay | end .s3s | 6.5000 | 6.5111 | -0.17% |
| bay-efbay | recipe advanced-circuit -> advanced-circuit (12 machines in Lua mode's line, 12 in the design) | 3.6400 | 3.6220 | +0.50% |
| bay-efbay | recipe copper-cable -> copper-cable (8 machines in Lua mode's line, 8 in the design) | 25.9459 | 25.8440 | +0.39% |
| bay-efbay | recipe copper-plate -> copper-plate (8 machines in Lua mode's line, 8 in the design) | 10.4621 | 10.4780 | -0.15% |
| bay-efbay | recipe electric-furnace -> electric-furnace (2 machines in Lua mode's line, 2 in the design) | 0.7280 | 0.7330 | -0.68% |
| bay-grnbay | end .out_a | 7.3427 | 7.3500 | -0.10% |
| bay-grnbay | end .out_b | 7.3427 | 7.3500 | -0.10% |
| bay-grnbay | end .s0n | 5.1578 | 5.2778 | -2.27% * |
| bay-grnbay | end .s0s | 5.1578 | 5.2778 | -2.27% * |
| bay-grnbay | end .s1n | 24.9857 | 25.0111 | -0.10% |
| bay-grnbay | end .s1s | 24.9857 | 25.0111 | -0.10% |
| bay-grnbay | recipe copper-cable -> copper-cable (4 machines in Lua mode's line, 4 in the design) | 28.6526 | 29.0890 | -1.50% |
| bay-grnbay | recipe copper-plate -> copper-plate (6 machines in Lua mode's line, 10 in the design) | 11.5535 | 11.2440 | +2.75% * |
| bay-grnbay | recipe electronic-circuit -> electronic-circuit (4 machines in Lua mode's line, 4 in the design) | 11.8431 | 11.9000 | -0.48% |
| bay-grnbay | recipe inserter -> inserter (4 machines in Lua mode's line, 4 in the design) | 11.8431 | 11.8330 | +0.09% |
| bay-ldsbay | end .f_gas_in | 116.1837 | 100.1111 | +16.05% * |
| bay-ldsbay | end .out | 3.4000 | 3.4000 | +0.00% |
| bay-ldsbay | end .s0n | 2.9046 | 2.5333 | +14.65% * |
| bay-ldsbay | end .s0s | 2.9046 | 2.4722 | +17.49% * |
| bay-ldsbay | end .s1n | 16.4746 | 15.7389 | +4.67% * |
| bay-ldsbay | end .s1s | 16.4746 | 15.4000 | +6.98% * |
| bay-ldsbay | end .s2n | 8.0070 | 8.0056 | +0.02% |
| bay-ldsbay | end .s2s | 8.0070 | 8.0056 | +0.02% |
| bay-ldsbay | end .s3n | 10.9293 | 9.4667 | +15.45% * |
| bay-ldsbay | end .s3s | 10.9293 | 9.1833 | +19.01% * |
| bay-ldsbay | recipe copper-plate -> copper-plate (45 machines in Lua mode's line, 54 in the design) | 54.8387 | 50.8500 | +7.84% * |
| bay-ldsbay | recipe iron-plate -> iron-plate (26 machines in Lua mode's line, 26 in the design) | 24.4816 | 20.8720 | +17.29% * |
| bay-ldsbay | recipe low-density-structure -> low-density-structure (28 machines in Lua mode's line, 28 in the design) | 3.4000 | 3.4110 | -0.32% |
| bay-ldsbay | recipe plastic-bar -> plastic-bar (16 machines in Lua mode's line, 16 in the design) | 13.7097 | 12.8220 | +6.92% * |
| bay-pmbay | end .f_gas_in | 103.1980 | 94.5556 | +9.14% * |
| bay-pmbay | end .out | 1.5100 | 1.4944 | +1.04% |
| bay-pmbay | end .s0n | 2.5800 | 2.3556 | +9.53% * |
| bay-pmbay | end .s0s | 2.5800 | 2.3722 | +8.76% * |
| bay-pmbay | end .s1n | 12.9756 | 12.9722 | +0.03% |
| bay-pmbay | end .s1s | 12.9756 | 12.9722 | +0.03% |
| bay-pmbay | end .s2n | 7.1023 | 7.0722 | +0.43% |
| bay-pmbay | end .s2s | 7.1023 | 7.0611 | +0.58% |
| bay-pmbay | recipe advanced-circuit -> advanced-circuit (20 machines in Lua mode's line, 20 in the design) | 7.5500 | 7.4890 | +0.81% |
| bay-pmbay | recipe copper-cable -> copper-cable (16 machines in Lua mode's line, 16 in the design) | 72.0821 | 71.7890 | +0.41% |
| bay-pmbay | recipe copper-plate -> copper-plate (16 machines in Lua mode's line, 16 in the design) | 29.0654 | 28.6440 | +1.47% |
| bay-pmbay | recipe electronic-circuit -> electronic-circuit (6 machines in Lua mode's line, 6 in the design) | 19.7273 | 19.5940 | +0.68% |
| bay-pubay | end .f_acid_in | 16.3940 | 16.4444 | -0.31% |
| bay-pubay | end .f_gas_in | 89.6336 | 82.8889 | +8.14% * |
| bay-pubay | end .out | 4.0657 | 4.3778 | -7.13% * |
| bay-pubay | end .s0n | 2.2408 | 1.9278 | +16.24% * |
| bay-pubay | end .s0s | 2.2408 | 2.2167 | +1.09% |
| bay-pubay | end .s1n | 28.5591 | 28.5611 | -0.01% |
| bay-pubay | end .s1s | 28.5591 | 28.5611 | -0.01% |
| bay-pubay | end .s2n | 8.4142 | 7.8444 | +7.26% * |
| bay-pubay | end .s2s | 8.4142 | 9.0056 | -6.57% * |
| bay-pubay | end .s3n | 27.4167 | 27.1833 | +0.86% |
| bay-pubay | end .s3s | 27.4167 | 27.7000 | -1.02% |
| bay-pubay | recipe advanced-circuit -> advanced-circuit (20 machines in Lua mode's line, 20 in the design) | 6.5576 | 6.5780 | -0.31% |
| bay-pubay | recipe copper-cable -> copper-cable (26 machines in Lua mode's line, 26 in the design) | 205.3940 | 205.6110 | -0.11% |
| bay-pubay | recipe copper-plate -> copper-plate (54 machines in Lua mode's line, 56 in the design) | 82.8202 | 81.2000 | +2.00% |
| bay-pubay | recipe electronic-circuit -> electronic-circuit (16 machines in Lua mode's line, 16 in the design) | 76.1527 | 76.2330 | -0.11% |
| bay-purbay | end .h_electric_furnace | 0.8880 | 0.9556 | -7.07% * |
| bay-purbay | end .h_productivity_module | 0.8880 | 0.9556 | -7.07% * |
| bay-purbay | end .out_a | 1.6516 | 1.7667 | -6.51% * |
| bay-purbay | end .out_b | 1.6516 | 1.7667 | -6.51% * |
| bay-purbay | end .s0n | 28.9431 | 29.1500 | -0.71% |
| bay-purbay | end .s0s | 28.9431 | 29.1500 | -0.71% |
| bay-purbay | end .s1n | 6.6597 | 7.2611 | -8.28% * |
| bay-purbay | end .s1s | 6.6597 | 7.2611 | -8.28% * |
| bay-purbay | recipe iron-plate -> iron-plate (36 machines in Lua mode's line, 36 in the design) | 64.8325 | 65.3110 | -0.73% |
| bay-purbay | recipe iron-stick -> iron-stick (2 machines in Lua mode's line, 2 in the design) | 13.3194 | 14.4890 | -8.07% * |
| bay-purbay | recipe production-science-pack -> production-science-pack (8 machines in Lua mode's line, 8 in the design) | 3.3032 | 3.5330 | -6.50% * |
| bay-purbay | recipe rail -> rail (4 machines in Lua mode's line, 4 in the design) | 26.6389 | 29.0220 | -8.21% * |
| bay-redbay | end .out_a | 8.3333 | 8.3222 | +0.13% |
| bay-redbay | end .out_b | 8.3333 | 8.3222 | +0.13% |
| bay-redbay | end .s0n | 6.0004 | 6.0000 | +0.01% |
| bay-redbay | end .s0s | 6.0004 | 6.0000 | +0.01% |
| bay-redbay | end .s1n | 9.6780 | 9.6778 | +0.00% |
| bay-redbay | end .s1s | 9.6780 | 9.6778 | +0.00% |
| bay-redbay | recipe automation-science-pack -> automation-science-pack (24 machines in Lua mode's line, 24 in the design) | 16.6666 | 16.6440 | +0.14% |
| bay-redbay | recipe copper-plate -> copper-plate (12 machines in Lua mode's line, 12 in the design) | 13.4408 | 12.4220 | +8.20% * |
| bay-redbay | recipe iron-gear-wheel -> iron-gear-wheel (12 machines in Lua mode's line, 12 in the design) | 13.4408 | 13.4560 | -0.11% |
| bay-redbay | recipe iron-plate -> iron-plate (12 machines in Lua mode's line, 20 in the design) | 21.6787 | 20.0220 | +8.27% * |
| bay-rfbay | end .f_acid_in | 47.5668 | 47.5778 | -0.02% |
| bay-rfbay | end .f_lube_in | 16.9744 | 17.2111 | -1.38% |
| bay-rfbay | end .out_a | 0.8700 | 0.8722 | -0.26% |
| bay-rfbay | end .out_b | 0.8700 | 0.8667 | +0.38% |
| bay-rfbay | end .s0n | 3.8808 | 3.8889 | -0.21% |
| bay-rfbay | end .s0s | 3.8808 | 3.9389 | -1.48% |
| bay-rfbay | end .s1n | 9.4795 | 9.1778 | +3.29% * |
| bay-rfbay | end .s1s | 9.4795 | 9.1889 | +3.16% * |
| bay-rfbay | recipe battery -> battery (8 machines in Lua mode's line, 8 in the design) | 2.8064 | 2.8280 | -0.76% |
| bay-rfbay | recipe copper-cable -> copper-cable (4 machines in Lua mode's line, 4 in the design) | 15.6603 | 15.9780 | -1.99% |
| bay-rfbay | recipe copper-plate -> copper-plate (8 machines in Lua mode's line, 8 in the design) | 8.6930 | 8.7780 | -0.97% |
| bay-rfbay | recipe electric-engine-unit -> electric-engine-unit (6 machines in Lua mode's line, 6 in the design) | 1.4032 | 1.4330 | -2.08% * |
| bay-yelbay | end .b_rf_in | 3.4619 | 3.4611 | +0.02% |
| bay-yelbay | end .h_lds | 10.3856 | 10.3833 | +0.02% |
| bay-yelbay | end .h_pu | 6.9237 | 6.9278 | -0.06% |
| bay-yelbay | end .out_a | 6.4391 | 6.4667 | -0.43% |
| bay-yelbay | end .out_b | 6.4391 | 6.4333 | +0.09% |
| bay-yelbay | recipe utility-science-pack -> utility-science-pack (28 machines in Lua mode's line, 28 in the design) | 12.8781 | 12.9000 | -0.17% |
| chain-bluchain | end .blu | 2.9899 | 3.0000 | -0.34% |
| chain-bluchain | end .coal_in | 2.4718 | 2.2889 | +7.99% * |
| chain-bluchain | end .cu_in | 9.2816 | 9.2833 | -0.02% |
| chain-bluchain | end .fe_in | 18.2238 | 17.5389 | +3.91% * |
| chain-bluchain | end .gas_in | 49.4369 | 45.7778 | +7.99% * |
| chain-bluchain | end .sulfur_in | 1.2056 | 1.1944 | +0.93% |
| chain-bluchain | recipe advanced-circuit -> advanced-circuit (10 machines in Lua mode's line, 10 in the design) | 3.6168 | 3.6330 | -0.45% |
| chain-bluchain | recipe chemical-science-pack -> chemical-science-pack (12 machines in Lua mode's line, 12 in the design) | 2.9899 | 3.0000 | -0.34% |
| chain-bluchain | recipe copper-cable -> copper-cable (7 machines in Lua mode's line, 7 in the design) | 25.7805 | 25.7890 | -0.03% |
| chain-bluchain | recipe copper-plate -> copper-plate (7 machines in Lua mode's line, 11 in the design) | 10.3954 | 9.8170 | +5.89% * |
| chain-grnchain | end .cu_in | 5.1418 | 5.2778 | -2.58% * |
| chain-grnchain | end .fe_in | 24.9085 | 25.0000 | -0.37% |
| chain-grnchain | end .grn | 7.3200 | 7.3444 | -0.33% |
| chain-grnchain | recipe copper-cable -> copper-cable (2 machines in Lua mode's line, 2 in the design) | 14.2820 | 14.5780 | -2.03% * |
| chain-grnchain | recipe copper-plate -> copper-plate (3 machines in Lua mode's line, 5 in the design) | 5.7589 | 5.6220 | +2.43% * |
| chain-grnchain | recipe electronic-circuit -> electronic-circuit (2 machines in Lua mode's line, 2 in the design) | 5.9032 | 5.9390 | -0.60% |
| chain-grnchain | recipe inserter -> inserter (2 machines in Lua mode's line, 2 in the design) | 5.9032 | 5.9170 | -0.23% |
| chain-pmchain | end .coal_in | 2.5629 | 2.3778 | +7.78% * |
| chain-pmchain | end .cu_in | 12.8897 | 12.8889 | +0.01% |
| chain-pmchain | end .fe_in | 7.0553 | 7.0389 | +0.23% |
| chain-pmchain | end .gas_in | 51.2573 | 47.5556 | +7.78% * |
| chain-pmchain | end .pm | 0.7500 | 0.7389 | +1.50% |
| chain-pmchain | recipe advanced-circuit -> advanced-circuit (10 machines in Lua mode's line, 10 in the design) | 3.7500 | 3.7720 | -0.58% |
| chain-pmchain | recipe copper-cable -> copper-cable (8 machines in Lua mode's line, 8 in the design) | 35.8024 | 35.8560 | -0.15% |
| chain-pmchain | recipe copper-plate -> copper-plate (8 machines in Lua mode's line, 8 in the design) | 14.4365 | 13.9940 | +3.16% * |
| chain-pmchain | recipe electronic-circuit -> electronic-circuit (3 machines in Lua mode's line, 3 in the design) | 9.7984 | 9.8000 | -0.02% |
| chain-puchain | end .acid_in | 9.0726 | 8.4444 | +7.44% * |
| chain-puchain | end .chips | 2.2500 | 2.2500 | -0.00% |
| chain-puchain | end .coal_in | 2.4802 | 2.1167 | +17.17% * |
| chain-puchain | end .cu_in | 40.9226 | 37.8056 | +8.25% * |
| chain-puchain | end .fe_in | 30.3453 | 27.9778 | +8.46% * |
| chain-puchain | end .gas_in | 49.6040 | 42.3333 | +17.17% * |
| chain-puchain | recipe advanced-circuit -> advanced-circuit (10 machines in Lua mode's line, 10 in the design) | 3.6290 | 3.3720 | +7.62% * |
| chain-puchain | recipe copper-cable -> copper-cable (15 machines in Lua mode's line, 15 in the design) | 113.6668 | 104.9780 | +8.28% * |
| chain-puchain | recipe copper-plate -> copper-plate (30 machines in Lua mode's line, 30 in the design) | 45.8334 | 42.3440 | +8.24% * |
| chain-puchain | recipe electronic-circuit -> electronic-circuit (10 machines in Lua mode's line, 10 in the design) | 42.1436 | 39.1330 | +7.69% * |
| chain-purchain | end .electric_furnace_in | 0.4440 | 0.4778 | -7.07% * |
| chain-purchain | end .fe_in | 28.9431 | 29.1444 | -0.69% |
| chain-purchain | end .productivity_module_in | 0.4440 | 0.4778 | -7.07% * |
| chain-purchain | end .pur | 1.6516 | 1.7722 | -6.81% * |
| chain-purchain | end .stone_in | 6.6597 | 7.2611 | -8.28% * |
| chain-purchain | recipe iron-plate -> iron-plate (18 machines in Lua mode's line, 18 in the design) | 32.4163 | 32.6500 | -0.72% |
| chain-purchain | recipe iron-stick -> iron-stick (1 machines in Lua mode's line, 1 in the design) | 6.6597 | 7.2560 | -8.22% * |
| chain-purchain | recipe production-science-pack -> production-science-pack (4 machines in Lua mode's line, 4 in the design) | 1.6516 | 1.7670 | -6.53% * |
| chain-purchain | recipe rail -> rail (2 machines in Lua mode's line, 2 in the design) | 13.3194 | 14.5220 | -8.28% * |
| chain-redchain | end .cu_in | 6.0004 | 6.0000 | +0.01% |
| chain-redchain | end .fe_in | 9.6780 | 9.6778 | +0.00% |
| chain-redchain | end .red | 8.3333 | 8.3278 | +0.07% |
| chain-redchain | recipe automation-science-pack -> automation-science-pack (12 machines in Lua mode's line, 12 in the design) | 8.3333 | 8.3280 | +0.06% |
| chain-redchain | recipe copper-plate -> copper-plate (6 machines in Lua mode's line, 6 in the design) | 6.7204 | 6.7330 | -0.19% |
| chain-redchain | recipe iron-gear-wheel -> iron-gear-wheel (6 machines in Lua mode's line, 6 in the design) | 6.7204 | 6.7220 | -0.02% |
| chain-redchain | recipe iron-plate -> iron-plate (6 machines in Lua mode's line, 10 in the design) | 10.8394 | 10.2560 | +5.69% * |
| chain-rfchain | end .acid_in | 23.2366 | 23.2389 | -0.01% |
| chain-rfchain | end .cu_in | 3.7916 | 3.7889 | +0.07% |
| chain-rfchain | end .fe_in | 9.2616 | 9.0333 | +2.53% * |
| chain-rfchain | end .frames | 0.8500 | 0.8500 | -0.00% |
| chain-rfchain | end .lube_in | 8.2921 | 8.2944 | -0.03% |
| chain-rfchain | recipe battery -> battery (4 machines in Lua mode's line, 4 in the design) | 1.3710 | 1.3830 | -0.87% |
| chain-rfchain | recipe copper-cable -> copper-cable (2 machines in Lua mode's line, 2 in the design) | 7.6501 | 7.7440 | -1.21% |
| chain-rfchain | recipe copper-plate -> copper-plate (4 machines in Lua mode's line, 4 in the design) | 4.2466 | 4.2560 | -0.22% |
| chain-rfchain | recipe electric-engine-unit -> electric-engine-unit (3 machines in Lua mode's line, 3 in the design) | 0.6855 | 0.6890 | -0.51% |
| chain-yelchain | end .lds_in | 5.1927 | 5.1944 | -0.03% |
| chain-yelchain | end .pu_in | 3.4618 | 3.4611 | +0.02% |
| chain-yelchain | end .rf_in | 1.7309 | 1.7333 | -0.14% |
| chain-yelchain | end .yel | 6.4389 | 6.4833 | -0.68% |
| chain-yelchain | recipe utility-science-pack -> utility-science-pack (14 machines in Lua mode's line, 14 in the design) | 6.4389 | 6.4830 | -0.68% |
| hourglass-16to16 | end c0.fill | 1.4000 | 1.4000 | +0.00% |
| hourglass-16to16 | end c1.fill | 1.4000 | 1.4000 | +0.00% |
| hourglass-16to16 | end c10.fill | 1.4000 | 1.4000 | +0.00% |
| hourglass-16to16 | end c11.fill | 1.4000 | 1.4000 | +0.00% |
| hourglass-16to16 | end c12.fill | 1.4000 | 1.4000 | +0.00% |
| hourglass-16to16 | end c13.fill | 1.4000 | 1.4000 | +0.00% |
| hourglass-16to16 | end c14.fill | 1.4000 | 1.4000 | +0.00% |
| hourglass-16to16 | end c15.fill | 1.4000 | 1.4000 | +0.00% |
| hourglass-16to16 | end c2.fill | 1.4000 | 1.4000 | +0.00% |
| hourglass-16to16 | end c3.fill | 1.4000 | 1.4000 | +0.00% |
| hourglass-16to16 | end c4.fill | 1.4000 | 1.4000 | +0.00% |
| hourglass-16to16 | end c5.fill | 1.4000 | 1.4000 | +0.00% |
| hourglass-16to16 | end c6.fill | 1.4000 | 1.4000 | +0.00% |
| hourglass-16to16 | end c7.fill | 1.4000 | 1.4000 | +0.00% |
| hourglass-16to16 | end c8.fill | 1.4000 | 1.4000 | +0.00% |
| hourglass-16to16 | end c9.fill | 1.4000 | 1.4000 | +0.00% |
| hourglass-16to16 | end p0.take | 1.4000 | 1.4000 | +0.00% |
| hourglass-16to16 | end p1.take | 1.4000 | 1.4000 | +0.00% |
| hourglass-16to16 | end p10.take | 1.4000 | 1.4000 | +0.00% |
| hourglass-16to16 | end p11.take | 1.4000 | 1.4000 | +0.00% |
| hourglass-16to16 | end p12.take | 1.4000 | 1.4000 | +0.00% |
| hourglass-16to16 | end p13.take | 1.4000 | 1.4000 | +0.00% |
| hourglass-16to16 | end p14.take | 1.4000 | 1.4000 | +0.00% |
| hourglass-16to16 | end p15.take | 1.4000 | 1.4000 | +0.00% |
| hourglass-16to16 | end p2.take | 1.4000 | 1.4000 | +0.00% |
| hourglass-16to16 | end p3.take | 1.4000 | 1.4000 | +0.00% |
| hourglass-16to16 | end p4.take | 1.4000 | 1.4000 | +0.00% |
| hourglass-16to16 | end p5.take | 1.4000 | 1.4000 | +0.00% |
| hourglass-16to16 | end p6.take | 1.4000 | 1.4000 | +0.00% |
| hourglass-16to16 | end p7.take | 1.4000 | 1.4000 | +0.00% |
| hourglass-16to16 | end p8.take | 1.4000 | 1.4000 | +0.00% |
| hourglass-16to16 | end p9.take | 1.4000 | 1.4000 | +0.00% |
| hourglass-16to4 | end c0.fill | 2.2000 | 2.2000 | +0.00% |
| hourglass-16to4 | end c1.fill | 2.2000 | 2.2000 | +0.00% |
| hourglass-16to4 | end c2.fill | 2.2000 | 2.2000 | +0.00% |
| hourglass-16to4 | end c3.fill | 2.2000 | 2.2000 | +0.00% |
| hourglass-16to4 | end p0.take | 0.5500 | 0.5500 | +0.00% |
| hourglass-16to4 | end p1.take | 0.5500 | 0.5500 | +0.00% |
| hourglass-16to4 | end p10.take | 0.5500 | 0.5500 | +0.00% |
| hourglass-16to4 | end p11.take | 0.5500 | 0.5500 | +0.00% |
| hourglass-16to4 | end p12.take | 0.5500 | 0.5500 | +0.00% |
| hourglass-16to4 | end p13.take | 0.5500 | 0.5500 | +0.00% |
| hourglass-16to4 | end p14.take | 0.5500 | 0.5500 | +0.00% |
| hourglass-16to4 | end p15.take | 0.5500 | 0.5500 | +0.00% |
| hourglass-16to4 | end p2.take | 0.5500 | 0.5500 | +0.00% |
| hourglass-16to4 | end p3.take | 0.5500 | 0.5500 | +0.00% |
| hourglass-16to4 | end p4.take | 0.5500 | 0.5500 | +0.00% |
| hourglass-16to4 | end p5.take | 0.5500 | 0.5500 | +0.00% |
| hourglass-16to4 | end p6.take | 0.5500 | 0.5500 | +0.00% |
| hourglass-16to4 | end p7.take | 0.5500 | 0.5500 | +0.00% |
| hourglass-16to4 | end p8.take | 0.5500 | 0.5500 | +0.00% |
| hourglass-16to4 | end p9.take | 0.5500 | 0.5500 | +0.00% |
| hourglass-24to24 | end c0.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end c1.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end c10.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end c11.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end c12.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end c13.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end c14.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end c15.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end c16.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end c17.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end c18.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end c19.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end c2.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end c20.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end c21.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end c22.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end c23.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end c3.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end c4.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end c5.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end c6.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end c7.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end c8.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end c9.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end p0.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end p1.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end p10.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end p11.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end p12.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end p13.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end p14.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end p15.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end p16.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end p17.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end p18.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end p19.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end p2.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end p20.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end p21.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end p22.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end p23.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end p3.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end p4.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end p5.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end p6.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end p7.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end p8.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-24to24 | end p9.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to16 | end c0.fill | 4.0000 | 4.0000 | +0.00% |
| hourglass-32to16 | end c1.fill | 4.0000 | 4.0000 | +0.00% |
| hourglass-32to16 | end c10.fill | 4.0000 | 4.0000 | +0.00% |
| hourglass-32to16 | end c11.fill | 4.0000 | 4.0000 | +0.00% |
| hourglass-32to16 | end c12.fill | 4.0000 | 4.0000 | +0.00% |
| hourglass-32to16 | end c13.fill | 4.0000 | 4.0000 | +0.00% |
| hourglass-32to16 | end c14.fill | 4.0000 | 4.0000 | +0.00% |
| hourglass-32to16 | end c15.fill | 4.0000 | 4.0000 | +0.00% |
| hourglass-32to16 | end c2.fill | 4.0000 | 4.0000 | +0.00% |
| hourglass-32to16 | end c3.fill | 4.0000 | 4.0000 | +0.00% |
| hourglass-32to16 | end c4.fill | 4.0000 | 4.0000 | +0.00% |
| hourglass-32to16 | end c5.fill | 4.0000 | 4.0000 | +0.00% |
| hourglass-32to16 | end c6.fill | 4.0000 | 4.0000 | +0.00% |
| hourglass-32to16 | end c7.fill | 4.0000 | 4.0000 | +0.00% |
| hourglass-32to16 | end c8.fill | 4.0000 | 4.0000 | +0.00% |
| hourglass-32to16 | end c9.fill | 4.0000 | 4.0000 | +0.00% |
| hourglass-32to16 | end p0.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to16 | end p1.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to16 | end p10.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to16 | end p11.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to16 | end p12.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to16 | end p13.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to16 | end p14.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to16 | end p15.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to16 | end p16.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to16 | end p17.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to16 | end p18.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to16 | end p19.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to16 | end p2.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to16 | end p20.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to16 | end p21.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to16 | end p22.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to16 | end p23.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to16 | end p24.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to16 | end p25.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to16 | end p26.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to16 | end p27.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to16 | end p28.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to16 | end p29.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to16 | end p3.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to16 | end p30.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to16 | end p31.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to16 | end p4.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to16 | end p5.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to16 | end p6.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to16 | end p7.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to16 | end p8.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to16 | end p9.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end c0.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end c1.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end c10.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end c11.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end c12.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end c13.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end c14.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end c15.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end c16.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end c17.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end c18.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end c19.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end c2.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end c20.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end c21.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end c22.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end c23.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end c24.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end c25.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end c26.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end c27.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end c28.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end c29.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end c3.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end c30.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end c31.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end c4.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end c5.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end c6.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end c7.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end c8.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end c9.fill | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end p0.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end p1.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end p10.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end p11.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end p12.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end p13.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end p14.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end p15.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end p16.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end p17.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end p18.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end p19.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end p2.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end p20.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end p21.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end p22.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end p23.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end p24.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end p25.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end p26.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end p27.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end p28.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end p29.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end p3.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end p30.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end p31.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end p4.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end p5.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end p6.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end p7.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end p8.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-32to32 | end p9.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-4to16 | end c0.fill | 0.5500 | 0.5500 | +0.00% |
| hourglass-4to16 | end c1.fill | 0.5500 | 0.5500 | +0.00% |
| hourglass-4to16 | end c10.fill | 0.5500 | 0.5500 | +0.00% |
| hourglass-4to16 | end c11.fill | 0.5500 | 0.5500 | +0.00% |
| hourglass-4to16 | end c12.fill | 0.5500 | 0.5500 | +0.00% |
| hourglass-4to16 | end c13.fill | 0.5500 | 0.5500 | +0.00% |
| hourglass-4to16 | end c14.fill | 0.5500 | 0.5500 | +0.00% |
| hourglass-4to16 | end c15.fill | 0.5500 | 0.5500 | +0.00% |
| hourglass-4to16 | end c2.fill | 0.5500 | 0.5500 | +0.00% |
| hourglass-4to16 | end c3.fill | 0.5500 | 0.5500 | +0.00% |
| hourglass-4to16 | end c4.fill | 0.5500 | 0.5500 | +0.00% |
| hourglass-4to16 | end c5.fill | 0.5500 | 0.5500 | +0.00% |
| hourglass-4to16 | end c6.fill | 0.5500 | 0.5500 | +0.00% |
| hourglass-4to16 | end c7.fill | 0.5500 | 0.5500 | +0.00% |
| hourglass-4to16 | end c8.fill | 0.5500 | 0.5500 | +0.00% |
| hourglass-4to16 | end c9.fill | 0.5500 | 0.5500 | +0.00% |
| hourglass-4to16 | end p0.take | 2.2000 | 2.2000 | +0.00% |
| hourglass-4to16 | end p1.take | 2.2000 | 2.2000 | +0.00% |
| hourglass-4to16 | end p2.take | 2.2000 | 2.2000 | +0.00% |
| hourglass-4to16 | end p3.take | 2.2000 | 2.2000 | +0.00% |
| hourglass-8to8 | end c0.fill | 0.8000 | 0.8000 | -0.00% |
| hourglass-8to8 | end c1.fill | 0.8000 | 0.8000 | -0.00% |
| hourglass-8to8 | end c2.fill | 0.8000 | 0.8000 | -0.00% |
| hourglass-8to8 | end c3.fill | 0.8000 | 0.8000 | -0.00% |
| hourglass-8to8 | end c4.fill | 0.8000 | 0.8000 | -0.00% |
| hourglass-8to8 | end c5.fill | 0.8000 | 0.8000 | -0.00% |
| hourglass-8to8 | end c6.fill | 0.8000 | 0.8000 | -0.00% |
| hourglass-8to8 | end c7.fill | 0.8000 | 0.8000 | -0.00% |
| hourglass-8to8 | end p0.take | 0.8000 | 0.8000 | -0.00% |
| hourglass-8to8 | end p1.take | 0.8000 | 0.8000 | -0.00% |
| hourglass-8to8 | end p2.take | 0.8000 | 0.8000 | -0.00% |
| hourglass-8to8 | end p3.take | 0.8000 | 0.8000 | -0.00% |
| hourglass-8to8 | end p4.take | 0.8000 | 0.8000 | -0.00% |
| hourglass-8to8 | end p5.take | 0.8000 | 0.8000 | -0.00% |
| hourglass-8to8 | end p6.take | 0.8000 | 0.8000 | -0.00% |
| hourglass-8to8 | end p7.take | 0.8000 | 0.8000 | -0.00% |
| hourglass-uneven | end c0.fill | 1.1500 | 1.1500 | +0.00% |
| hourglass-uneven | end c1.fill | 1.1500 | 1.1500 | +0.00% |
| hourglass-uneven | end c2.fill | 1.1500 | 1.1500 | +0.00% |
| hourglass-uneven | end c3.fill | 1.1500 | 1.1500 | +0.00% |
| hourglass-uneven | end c4.fill | 1.1500 | 1.1500 | +0.00% |
| hourglass-uneven | end c5.fill | 1.1500 | 1.1500 | +0.00% |
| hourglass-uneven | end c6.fill | 1.1500 | 1.1500 | +0.00% |
| hourglass-uneven | end c7.fill | 1.1500 | 1.1500 | +0.00% |
| hourglass-uneven | end p0.take | 2.4000 | 2.4000 | +0.00% |
| hourglass-uneven | end p1.take | 2.0000 | 2.0000 | +0.00% |
| hourglass-uneven | end p2.take | 1.6000 | 1.6000 | -0.00% |
| hourglass-uneven | end p3.take | 1.2000 | 1.2000 | +0.00% |
| hourglass-uneven | end p4.take | 0.8000 | 0.8000 | -0.00% |
| hourglass-uneven | end p5.take | 0.4000 | 0.4000 | -0.00% |
| hourglass-uneven | end p6.take | 0.4000 | 0.4000 | -0.00% |
| hourglass-uneven | end p7.take | 0.4000 | 0.4000 | -0.00% |
| hourglass-wall | end c0.fill | 1.0000 | 1.0000 | +0.00% |
| hourglass-wall | end c1.fill | 1.0000 | 1.0000 | +0.00% |
| hourglass-wall | end c10.fill | 1.0000 | 1.0000 | +0.00% |
| hourglass-wall | end c11.fill | 1.0000 | 1.0000 | +0.00% |
| hourglass-wall | end c2.fill | 1.0000 | 1.0000 | +0.00% |
| hourglass-wall | end c3.fill | 1.0000 | 1.0000 | +0.00% |
| hourglass-wall | end c4.fill | 1.0000 | 1.0000 | +0.00% |
| hourglass-wall | end c5.fill | 1.0000 | 1.0000 | +0.00% |
| hourglass-wall | end c6.fill | 1.0000 | 1.0000 | +0.00% |
| hourglass-wall | end c7.fill | 1.0000 | 1.0000 | +0.00% |
| hourglass-wall | end c8.fill | 1.0000 | 1.0000 | +0.00% |
| hourglass-wall | end c9.fill | 1.0000 | 1.0000 | +0.00% |
| hourglass-wall | end p0.take | 1.0000 | 1.0000 | +0.00% |
| hourglass-wall | end p1.take | 1.0000 | 1.0000 | +0.00% |
| hourglass-wall | end p10.take | 1.0000 | 1.0000 | +0.00% |
| hourglass-wall | end p11.take | 1.0000 | 1.0000 | +0.00% |
| hourglass-wall | end p2.take | 1.0000 | 1.0000 | +0.00% |
| hourglass-wall | end p3.take | 1.0000 | 1.0000 | +0.00% |
| hourglass-wall | end p4.take | 1.0000 | 1.0000 | +0.00% |
| hourglass-wall | end p5.take | 1.0000 | 1.0000 | +0.00% |
| hourglass-wall | end p6.take | 1.0000 | 1.0000 | +0.00% |
| hourglass-wall | end p7.take | 1.0000 | 1.0000 | +0.00% |
| hourglass-wall | end p8.take | 1.0000 | 1.0000 | +0.00% |
| hourglass-wall | end p9.take | 1.0000 | 1.0000 | +0.00% |
| mod-engmod | end .eng_a | 1.2100 | 1.2111 | -0.09% |
| mod-engmod | end .eng_b | 1.2498 | 1.2611 | -0.90% |
| mod-engmod | end .fe_in | 14.3061 | 13.8444 | +3.33% * |
| mod-engmod | recipe engine-unit -> engine-unit (9 machines in Lua mode's line, 9 in the design) | 2.4598 | 2.4560 | +0.16% |
| mod-engmod | recipe iron-gear-wheel -> iron-gear-wheel (1 machines in Lua mode's line, 1 in the design) | 1.9837 | 1.9720 | +0.59% |
| mod-engmod | recipe iron-plate -> iron-plate (13 machines in Lua mode's line, 13 in the design) | 16.0228 | 15.4110 | +3.97% * |
| mod-engmod | recipe pipe -> pipe (1 machines in Lua mode's line, 1 in the design) | 3.9674 | 3.9610 | +0.16% |
| mod-redmod | end .coal_in | 3.1458 | 2.9000 | +8.48% * |
| mod-redmod | end .cu_in | 11.8124 | 11.8889 | -0.64% |
| mod-redmod | end .fe_in | 5.3458 | 5.3778 | -0.60% |
| mod-redmod | end .gas_in | 62.9169 | 58.0000 | +8.48% * |
| mod-redmod | end .r_a | 2.5200 | 2.5222 | -0.09% |
| mod-redmod | end .r_b | 2.0830 | 2.0889 | -0.28% |
| mod-redmod | recipe advanced-circuit -> advanced-circuit (10 machines in Lua mode's line, 10 in the design) | 4.6030 | 4.6060 | -0.07% |
| mod-redmod | recipe copper-cable -> copper-cable (7 machines in Lua mode's line, 7 in the design) | 32.8101 | 32.9670 | -0.48% |
| mod-redmod | recipe copper-plate -> copper-plate (8 machines in Lua mode's line, 11 in the design) | 13.2299 | 12.8440 | +3.00% * |
| mod-redmod | recipe electronic-circuit -> electronic-circuit (2 machines in Lua mode's line, 2 in the design) | 7.4242 | 7.4330 | -0.12% |
| smelter-stack | end box1.fill | 7.2000 | 7.2722 | -0.99% |
| smelter-stack | end coal1.take | 0.5184 | 0.5389 | -3.80% * |
| smelter-stack | end ore1.take | 2.4000 | 2.4944 | -3.79% * |
| smelter-stack | end ore2.take | 2.4000 | 2.4889 | -3.57% * |
| smelter-stack | end ore3.take | 2.4000 | 2.3000 | +4.35% * |
| smelter-stack | recipe iron-plate -> iron-plate (24 machines in Lua mode's line, 24 in the design) | 7.2000 | 7.2830 | -1.14% |
| sushi-red | end .red | 0.3000 | 0.3000 | +0.00% |
| sushi-red | machine port a1.feed | 0.3000 | 0.3000 | +0.00% |
| sushi-red | machine port a1.take | 0.1500 | 0.1500 | +0.00% |
| sushi-red | machine port a2.feed | 0.3000 | 0.3000 | +0.00% |
| sushi-red | machine port a2.take | 0.1500 | 0.1500 | +0.00% |
| sushi-red | end cu.take | 0.3000 | 0.3000 | +0.00% |
| sushi-red | end end.fill | 0.0000 | 0.0000 | +0.00% |
| sushi-red | end gear.take | 0.3000 | 0.3000 | +0.00% |
| sushi-red | recipe automation-science-pack -> automation-science-pack (2 machines in Lua mode's line, 2 in the design) | 0.3000 | 0.3000 | +0.00% |

`*`: over 2%, listed with its account above.
