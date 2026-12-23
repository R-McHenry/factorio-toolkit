# Kilnway · The three-hour save

**Resume from `kilnway_inlet326a` at 5h25m55s.** [Open the coverage map](Kilnway-mines.html). The saved survey found 3,326 armed mines, 58 powered roboports, all 18 labs researching, all six centrifuges operating and 20 drills mining uranium. The 5h26 observation had four mine replacements and 11 gun turrets pending. The last attack between the oil and uranium fields cost one construction robot and no production equipment during the final eight minutes.

The live branch starts at **kilnway_three** in `../.game/ember-parallel/planner/write/saves`. It is the same three-hour game as the final save from `kw_shopflight180` in the original Ember planner. Keep the ZIP and its matching record together. Each plan names its starting save. Editing a plan and replaying it from that point is supported.

## Field record

The time column shows the end of the recorded observation. Each named save is five game seconds earlier. Fixed structures exclude land mines, robots, the spider and item requests. Open jobs include mine replacements.

| Time | Plan | Record | Named save | Fixed | Ports | Builders | Placed mines | Open jobs |
|---|---|---|---|---:|---:|---:|---:|---:|
| 3h00 | Starting survey | kw_shopflight180 | kilnway_three | 13,821 | 26 | 269 | 0 | 1,831 |
| 3h20 | [Foundry and west screen](three-frontier.plan) | kw_guard200c | kilnway_guard200c | 15,514 | 32 | 330 | 157 | 152 |
| 3h35 | [Ridge, relay ports and oil](three-mines.plan) | kw_bridge215c | kilnway_bridge215c | 15,811 | 45 | 361 | 670 | 53 |
| 3h50 | [Clear the worms](three-clear.plan) | kw_clear230a | kilnway_clearing230a | 15,832 | 46 | 428 | 1,166 | 17 |
| 3h58 | [Eastern approach](three-east.plan) | kw_seal238a | kilnway_seal238a | 15,836 | 46 | 456 | 1,304 | 249 |
| 4h13 | [Southern oil and uranium](three-ore.plan) | kw_ore253b | kilnway_ore253b | 16,478 | 50 | 495 | 1,884 | 17 |
| 4h28 | [Cable supply](three-isotopes.plan) | kw_isotopes268a | kilnway_isotopes268a | 16,475 | 50 | 517 | 1,884 | 20 |
| 4h43 | [Centrifuges and northeast](three-bank.plan) | kw_bank283a | kilnway_bank283a | 16,511 | 53 | 517 | 2,196 | 11 |
| 4h58 | [Eastern cliffs](three-shore.plan) | kw_shore298a | kilnway_shore298a | 16,539 | 56 | 514 | 2,586 | 21 |
| 5h18 | [Lab supply and fuel cells](three-cells.plan) | kw_cells318a | kilnway_cells318a | 16,545 | 56 | 514 | 2,964 | 11 |
| 5h26 | [Oil and uranium approach](three-inlet.plan) | kw_inlet326a | kilnway_inlet326a | 16,557 | 58 | 513 | 3,326 | 15 |

## Operating position

The final survey found no spawners or worms in the rectangle from (−380, −311) to (467, 275). The line is still open in places. The enemy colonies nearest the eastern edge of the survey were around (480, −260), (600, 55), (540, 250) and (438, 294). Keep the eastern belt of defenses replenished and check new expansion groups before extending the bus. The map shows all placed mines in the read area. Six requested positions south of the ore patch intersected cliffs. The compiled screen now omits those six tiles, matching the placed line and its pending replacements.

Since the three-hour save, the factory made 7,312 advanced circuits, 2,838 chemical packs, 273 processing units and 100 nuclear fuel cells. The 20 drills produced 14,616 uranium ore. The centrifuges yielded 1,403 U-238 and 11 U-235. The fuel shop consumes nineteen common isotopes per rare isotope. The bank's single steel chest held 1,169 U-238 at the final survey. Add storage or uranium ammunition before it fills.

Low-density structure research is complete. Bulk inserters are in progress, with research speed, production science and utility science queued. Increase copper smelting throughput into the eastern circuit lines. Use the existing FK modules for the next bus expansion. Purple, yellow and space science, rockets and the ship are still ahead.

## What protected the factory

* **West.** The pit alone was too late and too far south. The [western screen](kw_westshield.fk) puts the first 81 mines across the moving column. The [pit guard](kw_pitguard.fk) adds 76 around the drills. Four drills, one pole and three belts were lost before the technology finished. Only mines were lost between unlock and 3h20.
* **Center.** A group of 163 gathered at (170, −123) in the earlier test. It reached the starter labs through the break in port coverage. The relay at (101, −24) and [crosswise screen](kw_crossguard.fk) closed that route. The protected branch retained all 18 labs.
* **Worms.** A destroyed mine generates a replacement job. Waiting for all those jobs to finish kept sending individual robots into live worms. The [assault controller](kw_assault.lua) selects one reachable cluster, aims at live worms first and places 50 ordinary construction ghosts. It checks the available robots and mine stock on a powered network. Sweep mode revisits the actual survivors every 62 seconds even with outstanding replacement orders. [Threat surveys](kw_threat.lua) record live enemy entities and groups separately from the orders.
* **East.** Clear the five spawners and five worms at the uranium patch. Recover the mines in the ore lane and keep the far side armed. The east acid works supplied all 20 drills. The [southern screen](kw_oilguard.fk) and [relay](kw_southport.fk) protected the refinery and power district when the next colony formed. In the earlier run this wave cost six refineries, 21 boilers and 29 engines. The selected run lost seven builders and 191 mines over that interval, with zero production equipment lost.
* **Production.** The [FK surplus tap](kw_redreserve.fk) takes red circuits at the tail of the processor line into a capped storage chest. The pickup stops at 180 in the network. The 600 concrete, 600 red circuits, gears and steel produced six centrifuges. At 4h42m55s all six were operating and the output chest already contained one U-235 and 117 U-238.
* **Fuel.** The eastern drills supplied the isotope bank. Nuclear power research finished while the swarm was supplying all 18 labs. The cell assembler made 100 fresh fuel cells on this branch. These are additional to the starter supply.
* **Recorded issues.** Several bounded pickup orders ran short or waited on production. Early calls to the eastern patrol without an argument failed to read the optional sector. The current script handles an absent argument and was tested on the paused game. The named assault orders and the southern and core breach checks ran separately.

## Play or audit

From the Ember directory on the laptop, set the Python import path to the FK checkout and use a unique record name for each new play. The planner saves, record files and this branch all belong to `ember-parallel`. The ordinary `ember` folder holds the original three-hour run.

```powershell
$env:PYTHONPATH = 'C:/fk'
python -B kw_front.py kw_bank283a
python -B kw_three.py
python -B -m fk sim start --folder ../.game/ember-parallel
python -B kw_front.py next_observation --play next.plan
```

The audit reads the full record without running the game. The last example assumes a new plan file with a unique output save name. Use `from kilnway_inlet326a` as its first line. In a fresh segment, installed entities, inventory requests, research and pending ghosts remain in the game. Include the repeating production and assault handlers you want to keep active. The fixed-duration plays can report a nonzero status for untriggered conditions. Check the last tick, the named save, pending jobs and the action log individually.
