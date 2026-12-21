# Kilnway • frontier and flight

[Continuous plan](kilnway.plan) · [Observed construction and future sites](Kilnway-frontier.svg) · [Science belt map](Kilnway-science.svg) · [Two platform configurations](Kilnway-orbit.svg)

## Field evidence

The plan starts once at steady50_ninety. The latest observation is kw_defend132 at 2h12. Experiments use FK prefix caching. Check the first action time after a prefix change. An appended parallel track in kw_cover132 first executed at 132 instead of 128. That experiment was discarded. The replacement inserted the redeployment in the existing 128m01s track and verified its execution time.

* At 1h52 the green pack assemblers had belts but no inserters. The inserter maker was waiting on iron. Sharing starter iron with the circuit machine in 30-second intervals and replenishing the pole workshop got construction and research moving. Between 1h52 and 2h12 the pack count increased by just 67. All 18 labs were present. Explosives reached 55%. Research and the eastern iron supply remain the critical work.
* The 2h11m50s read found 44 steel furnaces, 672/997 trunk entities, 600/728 shop entities, 261/483 circuit entities and 194/286 chemical science entities standing. The smelting district had coal but no ore flow. The port at (207,74) had power, (135,129) did not. The eastern pit, launch district and midgame hall were still ghosts. Check the pole chain and prioritize the east pit relays at (174,18), (222,-22) and (270,-22).
* The comparison lost three drills, a pole and twelve belts in kw_surge132. Moving rear guns toward (61,-23) and (66,-23) in kw_defend132 reduced the losses to one drill and six belts. Seven loaded guns were standing. The active raid preceded land mines. No nest clear is confirmed.
* The survey found seven spawners near (87,-251) and (90,-297), then a new one at (98,-162). The plan extends coverage from the copper corridor and orders three concentrated 50-mine waves from nearest to farthest. The four staggered rows covering the north approach use 234 mines. They leave a corridor for the copper line. The rest of the perimeter remains open. Check the next enemy survey after each engagement.

## Advanced production

The modules compile independently. Ground placement and power checks cover 208 new loads and compare the eastern footprints against the surveyed cliffs and water. The 132-minute experiment predates the relocated academy and belted science rows. The late recipe releases, extended lab requests, launch feeds, screen and platform actions remain untested in the field.

| Supplied fixture | Result | Field connections |
|---|---|---|
| Purple | 18 packs/min | Isolated row with six belt inlets, local electric furnaces, sticks and rails, and three pack assemblers. |
| Yellow | 20.25 packs/min | Isolated row with belts for frames, low-density structures and processors. |
| White | 60 packs/min | Four AM2s tested at zero gravity and pressure with external ice, carbon and plates. Asteroid supply and the return to the ground still require a platform test. |
| Launch | 27 processors and 24 rocket fuel/min | Six processor AM2s, eight fuel AM2s and four solid fuel plants. The test supplied both circuit types and kept fluid networks filled. Measured minutes 2 through 6. |
| Uranium | 271 ore processing cycles, 20 fuel cells in ten minutes | Actual surveyed patch reproduced in the lab. Twenty drills, six centrifuges, one unbarreler and one cell assembler. The test supplied 120 acid barrels and 100 iron. U-235 yield varies. |

The uranium survey counted 1,943,313 ore across 484 tiles. The power line crosses north of the cliff. Sulfuric acid barrels enter at (410,99), iron at (446,56). The cell shop releases at nuclear power, independently of the earlier processing unlock. Acid barrel production, delivery and fuel reprocessing still need field work.

The circuit tails at y50 and y55 continue to the processor bank. The battery acid header continues to (273,69). Connect light oil at (285,69). At full speed budget 540 green and 54 red circuits plus 135 acid/min for the processors. The fuel machines need 2,640 light oil/min including solid fuel. The plan orders a first 50-part fill for each silo. Sustained reload, cargo delivery, starter-pack launch and creation of the platform remain open.

## Belted science

[Compare the two layouts](Kilnway-columns.svg) · [Compiled layout](Kilnway-science.svg) · [Reusable pack rows](kw_packs.py) · [Launch and quarry connections](kw_packfeed.py) · [Joined test](kw_packtest.py)

The three columns keep all machine centres within each chain at the same x coordinate. [The layout check](kw_check.py) reads the compiled entities and compares both the recipe counts and their coordinates. The science assemblers form matching rows at y124, 128 and 132.

| Column | Machines on this axis | Count |
|---|---|---:|
| x207 | Battery plant, two electric engine assemblers, three frame assemblers | 6 |
| x239 | Eight low-density structure presses and three yellow science assemblers | 11 |
| x253 | Four module assemblers, one electric furnace assembler, a stick press, two rail presses and three purple science assemblers | 11 |

Compared with 3944b3b, the seven science and supply layouts use 678 ordinary belt tiles instead of 791. Horizontal tiles fell from 234 to 206, underground pairs from 27 to 24 and splitters from one to zero. These counts exclude the unchanged bus and the upstream quarry. The two quarry lanes run east together on y106 and 107.

The joined test starts with empty launch bins. At six minutes the science bins held 33 purple and 30 yellow packs. At ten minutes they held 114 and 108. That gives **81 purple and 78 yellow in the four-minute measurement window**. Use 18/min for sizing. Transfers arrive in batches, and the two dedicated productivity assemblers supply six modules/min.

* The purple module starts at (248,105). A single branch of the launch steel line supplies both the furnace and the rail presses. The other belt beside them carries productivity modules and electric furnaces on separate lanes. Iron comes from the mall drop. Local sticks and quarry stone share the opposite belt at the rails. The separate quarry test delivered 120 stone and 75 bricks/min against a budget of 90 and 60.
* Yellow starts at (236,122). Frames from the west and structures from the north share one input belt, with processors on the other side. Steel enters the frame line at (202,66). [The frame factory](kw_frames.py) makes its own electric engines. [Its supply line](kw_framefeed.py) taps motors and green circuits, produces batteries from plates and acid, and pipes lubricant from (−19,−15). The acid tap at (2,−22) feeds both batteries and [six processors](kw_chipacid.py). The frame test delivered 6.75/min.
* Two inserters feed yellow from the launch district when the network has more than 50 of the respective item. This gives the first rocket priority. Other consumers can still draw from those stocks. Allow 18 low-density structures and 12 processors/min for yellow at 18 packs/min. Both launch bins held 50 at minutes six and ten in the joined test.
* The two output chests at (249,134) and (242,134) serve the existing laboratory requester. All ingredients arrive on belts. The ten layouts including supply routes and the academy need 1,118 straight or turning belts, 56 underground belt pieces and 152 underground pipe pieces, plus the launch spine changes.

The test uses the surveyed quarry with coal, powered buildings, and supplied plates, steel, circuits, plastic, engine units, lubricant and sulfuric acid at the factory boundaries. It exercises actual acid and lubricant routes, batteries, electric engines, frames, rails, productivity modules, furnaces, low-density structures, processors and both science rows. It does not test upstream capacity, competing rocket launches, robot construction or pack consumption. The 135-minute inspection horizon still precedes these unlocks in the observed run.

## First flight

The platform branch assumes the first surface is platform-1, with hub origin (0,0). Verify these at creation. The two alternatives share a 31-panel hull with three leading collectors, three crushers, two furnaces, one magazine machine and 12 guns on two ammo belts. The deck checks found no footprint overlap or disconnected island. The orbit configuration uses 594 occupied tiles outside the original deck. The transit configuration uses 498. Budget spare tiles and ammo in addition to that geometry. The older 26-flight estimate is a planning allowance. Repack the actual bill, including 128 belts and eight long inserters in orbit.

The plan waits for platform creation before placing the hull and for the collector unlock before placing the white row. It orders the south refit only after Vulcanus discovery. This ends local white production. The separate propulsion fixture produced water and delivered both correct fluids to the two thruster inlet positions. It did not fly. Check collector filters and overflow, hub inventory, solar production, plate and ammo reserves, cargo transfers, rocket requests, repair stock, thruster clearance and asteroid damage before setting a destination. The plan does not command departure.

## Reproduction

Run from C:/fk/ember with PYTHONPATH=C:/fk. Only the isolated Oracle tests modify test-world conditions. The fuel fixture uses the kw_range119 ore survey and the clearance check reads kw_switch124 and kw_defend132. The stone test reads ember2survey.txt.

```
python -B launch_build.py
python -B kw_packs.py --check
python -B kw_quarryfeed.py --lab
python -B kw_frames.py --test
python -B kw_framefeed.py --test
python -B kw_packfeed.py
python -B kw_frontier.py
python -B kw_launch.py --check
python -B kw_chipacid.py --test
python -B kw_packtest.py --debug
python -B kw_packmap.py
python -B kw_columns.py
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
