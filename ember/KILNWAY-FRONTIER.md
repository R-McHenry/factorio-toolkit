# Kilnway • frontier and flight

[Continuous plan](kilnway.plan) · [Observed construction and future sites](Kilnway-frontier.svg) · [Two platform configurations](Kilnway-orbit.svg)

## Field evidence

The plan starts once at steady50_ninety. The latest observation is kw_defend132 at 2h12. Experiments use FK prefix caching. Check the first action time after a prefix change. An appended parallel track in kw_cover132 first executed at 132 instead of 128. That experiment was discarded. The replacement inserted the redeployment in the existing 128m01s track and verified its execution time.

* At 1h52 the green pack assemblers had belts but no inserters. The inserter maker was waiting on iron. Sharing starter iron with the circuit machine in 30-second intervals and replenishing the pole workshop got construction and research moving. Between 1h52 and 2h12 the pack count increased by just 67. All 18 labs were present. Explosives reached 55%. Research and the eastern iron supply remain the critical work.
* The 2h11m50s read found 44 steel furnaces, 672/997 trunk entities, 600/728 shop entities, 261/483 circuit entities and 194/286 chemical science entities standing. The smelting district had coal but no ore flow. The port at (207,74) had power, (135,129) did not. The eastern pit, launch district and midgame hall were still ghosts. Check the pole chain and prioritize the east pit relays at (174,18), (222,-22) and (270,-22).
* The comparison lost three drills, a pole and twelve belts in kw_surge132. Moving rear guns toward (61,-23) and (66,-23) in kw_defend132 reduced the losses to one drill and six belts. Seven loaded guns were standing. The active raid preceded land mines. No nest clear is confirmed.
* The survey found seven spawners near (87,-251) and (90,-297), then a new one at (98,-162). The plan extends coverage from the copper corridor and orders three concentrated 50-mine waves from nearest to farthest. The four staggered rows covering the north approach use 234 mines. They leave a corridor for the copper line. The rest of the perimeter remains open. Check the next enemy survey after each engagement.

## Advanced production

The modules compile independently. Ground placement and power checks cover 166 new loads and compare the eastern footprints against the surveyed cliffs and water. The 132-minute experiment exercised the new power and territory orders. The late recipe releases, extended lab requests, launch feeds, screen and platform actions remain untested in the field.

| Supplied fixture | Result | Field connections |
|---|---|---|
| Purple | 18.75 packs/min | Two rail machines and a stick press feed three AM2s. The starter batch orders enough material for 51 packs. Supply stone, steel, iron, modules and electric furnaces. |
| Yellow | 20.25 packs/min | Three AM2s consume frames, lightweight structures and processors. The first order is for 150 packs. |
| White | 60 packs/min | Four AM2s tested at zero gravity and pressure with external ice, carbon and plates. Asteroid supply and the return to the ground still require a platform test. |
| Launch | 27 processors and 24 rocket fuel/min | Six processor AM2s, eight fuel AM2s and four solid fuel plants. The test supplied both circuit types and kept fluid networks filled. Measured minutes 2 through 6. |
| Uranium | 271 ore processing cycles, 20 fuel cells in ten minutes | Actual surveyed patch reproduced in the lab. Twenty drills, six centrifuges, one unbarreler and one cell assembler. The test supplied 120 acid barrels and 100 iron. U-235 yield varies. |

The uranium survey counted 1,943,313 ore across 484 tiles. The power line crosses north of the cliff. Sulfuric acid barrels enter at (410,99), iron at (446,56). The cell shop releases at nuclear power, independently of the earlier processing unlock. Acid barrel production, delivery and fuel reprocessing still need field work.

The circuit tails at y50 and y55 continue to the processor bank. Connect acid at (273,69) and light oil at (285,69). At full speed budget 540 green and 54 red circuits plus 135 acid/min for the processors. The fuel machines need 2,640 light oil/min including solid fuel. The plan orders a first 50-part fill for each silo. Sustained reload, cargo delivery, starter-pack launch and creation of the platform remain open. The science inputs are initial batches from network stock. Their orders do not create the input materials.

## First flight

The platform branch assumes the first surface is platform-1, with hub origin (0,0). Verify these at creation. The two alternatives share a 31-panel hull with three leading collectors, three crushers, two furnaces, one magazine machine and 12 guns on two ammo belts. The deck checks found no footprint overlap or disconnected island. The orbit configuration uses 594 occupied tiles outside the original deck. The transit configuration uses 498. Budget spare tiles and ammo in addition to that geometry. The older 26-flight estimate is a planning allowance. Repack the actual bill, including 128 belts and eight long inserters in orbit.

The plan waits for platform creation before placing the hull and for the collector unlock before placing the white row. It orders the south refit only after Vulcanus discovery. This ends local white production. The separate propulsion fixture produced water and delivered both correct fluids to the two thruster inlet positions. It did not fly. Check collector filters and overflow, hub inventory, solar production, plate and ammo reserves, cargo transfers, rocket requests, repair stock, thruster clearance and asteroid damage before setting a destination. The plan does not command departure.

## Reproduction

Run from C:/fk/ember with PYTHONPATH=C:/fk. Only the isolated Oracle tests modify test-world conditions. The fuel fixture uses the kw_range119 ore survey and the clearance check reads kw_switch124.

```
python -B kw_packs.py --check
python -B kw_frontier.py
python -B kw_launch.py --check
python -B kw_screen.py
python -B kw_ship.py
python -B kw_check.py
python -B -m fk sim play kilnway.plan --check
python -B kw_atlas.py kw_defend132
python -B kw_packs.py
python -B kw_launch.py
python -B kw_fueltest.py
python -B kw_drivetest.py
```
