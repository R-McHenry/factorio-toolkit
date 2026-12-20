# Kilnway • continuous planning

Edit [kilnway.plan](kilnway.plan) for the next experiment. It starts once from **steady50_ninety**. All work runs on one game clock. Keep changes in the local C:/fk Git repository. The historical plans kilnway_a.plan through kilnway_o.plan and their build inputs are preserved at a2cd3d6.

## How to iterate

* Edit the relevant track wherever its decision belongs, even before the last successful observation. Put a wait on the track that needs it. A construction order can be issued while an earlier build is still being supplied. Use `done` for issuance and `built` for an actual physical dependency.
* Change only the last `end` line to inspect a short window. Leave future actions in place. A short play can report unexecuted future lines. Check the actual last tick, findings and pending work before judging the result. Restore the intended horizon before committing.
* In C:/fk/ember with PYTHONPATH=C:/fk, run `python -m fk sim play kilnway.plan --check`. Run a bounded experiment using the private game folder and a new record name. FK automatically checks a checkpoint against the plan statements already started and the files already read. Use `--fresh` to force replay from the original 90-minute baseline when verifying. Keep the plan's `from` line fixed. Never introduce a new stage just to continue a short test.
* Inspect `git diff -- kilnway.plan` and `git log --oneline -- kilnway.plan`. Commit a coherent change together with the layouts or scripts it depends on. Keep the game folder, log files and unrelated experiments outside these commits.

Construction releases can now overlap. Shared workshop batches still have timed reservations, which can be changed as measurements improve. The old retry of the same storage chest conversion was removed because its wait can now continue. The temporary copper delivery to a chest later removed was dropped. The research queue refills as earlier technologies finish.

## Historical reference at 2h15

The save **kilnway_o_135** is a verified comparison point for the old sequence. The map and measurements below describe that earlier run. The revised schedule still needs its own full validation. [Map](KILNWAY.html) · [Sizing](FOUNDRY-SIZING.md) · [Direction](EMBER-DIRECTION.md)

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

