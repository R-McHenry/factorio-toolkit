# Kilnway • 2h15

Resume the private planner at **kilnway_o_135**. Reload verified at tick 486000. Fresh fork of steady50_ninety, stages kilnway_a.plan through kilnway_o.plan, each three minutes. [Map](KILNWAY.html) · [Export](kilnway135.json) · [Sizing](FOUNDRY-SIZING.md) · [Direction](EMBER-DIRECTION.md)

The latest request puts basic equipment in a small starter mall. This supersedes the assumption that all early work belongs in the new district. Retain working builds. The old and new districts currently overlap on belts, inserters, drills and AM1. Let the old line handle routine Tier 1 supply. Give the new district priority for upgrades, lab and oil orders. Both use network stock limits, so the starter can run without returning products from the new bus.

## Verified at the checkpoint

* The two bottom green science machines now make splitters at (22,53) and underground belts at (22,56). The other four remain available for research. They reuse the original belt line, plus iron and green circuits on a shared feeder. The two converted machines delivered four splitters and 70 underground belts to their chests. Both were waiting for iron at the checkpoint. Reprice iron for continuing demand.
* The eastern iron field and northern copper field supply 24 iron and 12 copper furnaces. One short four-belt bank carries two belts for each metal. Each pair splits one source. The four lanes do not imply four saturated belts.
* The grouped shop has a cable and circuit line, two gear makers and one assembler per finished product. At 135 minutes it had completed 495 belt cycles, 29 drills, 56 inserters, 23 AM1s and four labs. Earlier gear and circuit starvation was addressed with smaller caps. The lab consumes local belts, gears and circuits. Finished buildings go to chests.
* The next block has eight steel furnaces, 248 steel completed, and local circuits, gears and pipes. It made 234 pipes, ten underground pipe endpoints, two pumpjacks, ten chemical plants and seven tanks. Chest stock differs from cumulative production because some items are in machines or already consumed.
* 159 construction bots, five busy on the final sample, no construction ghosts. Main network demand was met at each minute sample. The only reload alert was reactor fuel. Its existing feed is wired to insert below 650 degrees and 82 cells remain in network stock. Check temperature and actual refueling at the next interval. Logistics robotics is around 18%. The research queue still includes explosives and mines. No nest sweep or new perimeter in this branch.

## What to fund next

1. The starter has machine time for AM2, steel furnaces, ports, poles, long arms and storage chests but several still use batches. The port and upgrade shops were short a combined 44 gears and eight advanced circuits on the final sample. Give these lines steady feeds and protect research consumption. Inspect the four remaining green machines and the blue inputs. Release useful jobs before advancing again.
2. Provision refinery assembly, offshore pumps and connections to the seven southeastern wells. Add explosives, landmines and the nest sweep before major pollution growth. The oil equipment block makes the listed five products. The oil field itself is still undeveloped. More copper drills and additional iron and smelting will be needed for sustained throughput.
3. Resume the other sized tracks in parallel. The advanced packs, uranium fuel cycle and orbital objectives remain open. Use the previous survey for terrain and resources, and verify throughput over time.

## Reuse

From C:/fk/ember with PYTHONPATH=C:/fk run python -B make_kilnway.py. [Native build](make_kilnway.py) · [Twin furnace cell](kilnway_cells.fk) · [Grouped mall](kilnway_plus.fk) · [Bus](kilnway_bus.fk) · [Fluid equipment](kilnway_oil.fk) · [Starter retrofit](kilnway_starter.fk). The lab patch selects 22 added entities from the extended module and checks the 123-minute export. Reuse the same approach for changes to standing blocks.

The early stages reuse existing opening layouts and mining routes. No JS generator is required to build the new modules. FK judges the declared internal nets at their stated duties. Literal feed geometry and the starter retrofit rely on in-game validation. Endpoint samples are evidence of delivered items, not a long-run rate test. The map is a schematic of the two construction areas taken from the actual export. Distant mines and most of the starter are outside its crop.
