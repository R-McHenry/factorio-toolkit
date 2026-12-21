# Ember • From the robot line to Vulcanus

**[Field survey and revised ship budget](FOUNDRY-SCOUT.md)** · Oil and uranium are now located. Use 26 launches as the conservative planning case and the original 18 below as the light comparison.

**Current build** — [Kilnway](KILNWAY-FRONTIER.md) uses 12 AM2s per advanced colour at 77.14 packs/min each. The original tables below size a smaller demand case. Use the current build's material bill when allocating production. [Recipe arithmetic](foundry_numbers.py) · [Cargo mass probe](foundry_numbers.lua) · [Starter export](delta90.json)

**Convert the starter to a belted machine shop.** Keep its power, oil, metals, circuit production, robot chain and laboratories. Accept a pause in science production. Build the replacement science district once, on a trunk designed for the launch industry. The order that matters most is to find new crude while the first drills and furnaces are being made.

Aim for **two silos, one platform that makes white science in orbit and then flies to Vulcanus, and a working reactor fuel cycle**. Assume normal recipes, no productivity, no added mining productivity and yellow belts. All rates below are per game minute. A rate is a design requirement, not a measurement. Iron includes the iron smelted into steel. Never add the steel column back to it. Crude assumes advanced refining, balanced cracking and no unplanned petroleum sink.

### The first purchase order

Spend the first new equipment on a **repeatable 900-plate/min smelting block**. For a nearby field allow 30 drills, 24 steel furnaces, 48 arms, 300 surface belts, 28 poles, four splitters and eight underground endpoints. That is 442 placements. The recipe bill is **2,186 iron, 251 copper and 480 stone**, including 144 steel, 158 circuits, 366 gears and 336 belts before component consumption. Add the actual long-distance route, fuel branch and roboports separately. Twenty-four stone furnaces cost 720 less iron but deliver only 450 plates/min. Leave their upgrade sites clear.

At the seed shop's flat 20% rates, even one block would wait 15 minutes for its drills. Prioritize the drill, furnace and belt lines above their average allocation. Draw two iron blocks and a copper block together. Release the first supplied iron block before waiting for all three. A shared three-block estimate with 80 poles and ten splitters is **6,526 iron, 736 copper, 1,440 stone** before long links. That is about eleven minutes at 600 iron/min if the whole stream were free. Directly pricing this queue replaces guesswork about how many builders to add.

## 1 • Start with what has to be delivered

| Test of success | Bill | Why this amount |
|---|---|---|
| Purple is used | 50 production packs, craft 51 | Research nuclear fuel reprocessing, then reprocess five spent cells |
| Yellow is used | 150 utility packs | Research worker robot speed 3 after level 2 |
| White is used | 1,500 space packs | 500 for thrusters and 1,000 for Vulcanus discovery |
| Uranium is processed | A working acid-fed mine, centrifuges and a new batch of 10 reactor cells | Existing fuel stock does not count. Reprocessing is a separate operation |
| A ship is underway | One functioning platform, fueled thruster, powered defenses, ammunition, assigned route, actual movement away from Nauvis | A launch or stationary hub alone fails this test |

These research jobs establish the original demand case. Install both advanced lines at full scale alongside the ship factories. Let the research queue determine how quickly each buffer empties.

### Research ledger from the actual 90-minute unlocks

| Incremental group | Red | Green | Blue | Other | Base lab-minutes |
|---|---:|---:|---:|---|---:|
| Mines, military 2, turret, radar, circuits, repair and fast arms | 455 | 350 | 0 | 100 military | 133 |
| Silo and prerequisites | 2,775 | 2,775 | 2,400 | — | 2,038 |
| Solar and orbital unlocks | 250 | 250 | 0 | Create platform, then build collector | 125 |
| Thruster and destination | 1,500 | 1,500 | 1,500 | 1,500 white | 1,500 |
| Purple and yellow unlock paths | 625 | 625 | 200 | — | 313 |
| Uranium mining and nuclear power | 900 | 900 | 900 | Mine uranium to unlock processing | 450 |
| Reprocessing and robot speed 2–3 | 300 | 300 | 300 | 50 purple, 150 yellow | 225 |
| **Total** | **6,805** | **6,700** | **5,300** | **1,800 other packs** | **4,783** |

Use 90 labs total, including the 18 existing labs. The slower technologies take 60 seconds per unit, so 90 labs are needed to take 90 sets/min without speed bonuses. At 80% delivery that is 72/min. Make seven lanes available to the labs, one for each pack including military, with room to add more later. A 90/min RGB plant delivering 72/min needs about 95 productive minutes to cover the red bill. A 60/min orbital line needs 25 productive minutes to cover white. No downtime penalty is charged to the starter conversion.

**Checkpoints for a four-hour attempt.** Work backward. At 3h20 a functioning station has 40 minutes left, requiring 37.5 white/min delivered on average or 50/min if reserving ten minutes for commissioning and departure. Target 3h15–3h20 for the science deck. With nine flights to get there, budget a departure every three minutes starting about 2h50. Aim to finish silo research by 2h35–2h40 and build the first silo immediately. This is aggressive. Its prerequisites plus the chosen early military and control group already cost 3,230 red. At 72/min those take about 45 productive minutes. Delay optional jobs if that gate is slipping. Stage prefabricated materials before unlock. Only the actual technology, crafting, loading and travel results establish feasibility.

## 2 • The machine shop at minute 90

The export has **25 assemblers assigned science recipes**. Three are workshop positions. The main red row has four at y=25, the green column has six at x=22, and blue has twelve at y=−10. The other three are at (−4,−4), (0,−4), (4,−4). This is a reuse count, not a claim that the current belts suit new recipes.

1. Clear pack orders and recover the pack assemblers, output arms and pack-only return belts. Keep the power poles that bridge districts, the gear and circuit feeds, the steel lane, lab inputs, the light-oil outlet, sulfur and the two electric-engine machines. Redirect the four frame machines toward the workforce order. Use the workshop for a finite military batch and any critical unlocks. Keep an inexpensive restart path for basic science until the new production rows are powered.
2. Run **iron, gears, green circuits, steel and copper** along the shop. Branch bricks, poles, red circuits and pipe to their users. Build AM1 into AM2, belts into undergrounds and splitters, and normal arms into long arms by direct insertion or short belts. Parallel feeds into the bottleneck machines matter more than recipe speed. No requester chest is needed to keep a production machine supplied. Use the logistics network to expose finished equipment to builders.
3. Start at one fifth of the rates below and build into the full footprint. The starter stock includes only 160 belts, 5 drills, 4 AM2, 3 small poles and 1 underground endpoint. Prioritize advanced material processing (75 red and green) before stripping out the last basic pack machines, or use temporary stone furnaces. The full mall rate needs a new metal supply. Cap stock and keep a separate construction reserve before diverting components to research.

| Net product | Full rate | Suggested stock cap | AM2 minimum or feed |
|---|---:|---:|---|
| Surface belts | 240 | 1,200 | 2 for the mall alone, 3 including 90 green science |
| Ordinary / long arms | 60 / 12 | 300 / 60 | 2 ordinary including green science, 1 long |
| Underground endpoints / splitters | 16 / 6 | 100 / 40 | 1 each |
| AM2 / electric drills | 10 / 10 | 60 / 60 | 1 AM1, 1 upgrade, 1 drill. Double the feed arms |
| Steel furnaces / small poles | 10 / 36 | 60 / 200 | 1 each. Wood demand is 18/min |
| Ports / labs / chemical plants | 0.5 / 2 / 1 | 3 / 12 / 6 | 1 each, allow batch override |
| Pipe / underground pipe endpoints | 10 / 2 | 150 / 30 | 1 each before engine demand |
| Mines | 24 | 300 | 1 assembler plus explosives plant. Use 2 for 48/min during enclosure |
| Builders / logistics bots | 4 / 2 | Stop against funded jobs | 2 finishers sharing the frame line |

**Gross, not net.** The underground and splitter recipes consume 40 + 24 belts/min. Green science consumes another 90 belts and 90 arms/min. The shop therefore makes 394 belts before lab demand and 402 after it. Three AM2 have a recipe ceiling of 540. Allocate dedicated feeds. For the entire plant, 764.5 gears/min needs 1,529 plates/min and at least nine AM2. Place 12 gear machines in local pairs near big consumers. The 25 recovered positions are enough to start the shop, with feeder machines and recycling of the existing mall. Reserve 32–40 positions for the finished shop.

**Construction budget.** An example gross order is 6,500 belts, 400 underground endpoints, 160 splitters, 1,100 arms, 220 long arms, 900 poles, 480 drills, 440 steel furnaces, 300 AM2, 72 labs, 10 refineries, 32 chemical plants, 32 ports, 600 pipes, 90 underground pipes and 18 pumpjacks. That is 11,354 items before power and defenses. It costs about **80,000 iron and 17,300 copper**. Credit reusable structures only after a layout audit. Extra wells, water systems, storage, arm upgrades and longer routes may add to the order.

At the full shop rate 480 drills take 48 minutes, 440 furnaces take 44, and 300 AM2 take 30 in parallel. Ports take 64 minutes at 0.5/min. Load the first 10 ports early. At the historical 1.51 placements per busy builder-minute and 80% activity, 104 builders could place about 126/min and 400 about 483/min. The 11,354 placements take about 90 or 24 minutes at those rates. Treat that as a labor comparison only. **At 400 builders, equipment output already determines the construction schedule.** Make the next drill, furnace and port rows before spending another 100 frames on builders.

## 3 • Whole-factory sizing

Use the 1.25× rule once. For example, 72 delivered RGB/min calls for a 90/min plant. This comparison prices 18/min of each advanced colour and 24 launch parts/min. The column totals below assume all jobs running together. The mall and robots are already charged. Do not divide these totals by a reinvestment factor again.

| Load | Iron | Copper | Steel | Crude | Stone | Coal incl. burner smelting |
|---|---:|---:|---:|---:|---:|---:|
| 90 red + green + blue | 1,755 | 900 | 90 | 3,462 | 0 | 247 |
| 18 purple | 945 | 345 | 150 | 1,231 | 210 | 136 |
| 18 yellow | 600 | 897 | 48 | 1,923 | 0 | 132 |
| 24 rocket parts + 12 platform tiles | 2,018 | 1,560 | 288 | 4,205 | 0 | 289 |
| 4 builders and 2 logistics bots | 147 | 89 | 12 | 497 | 0 | 15 |
| Full shop | 2,275 | 456 | 114 | 554 | 200 | 151 |
| **Simultaneous design** | **7,740** | **4,247** | **702** | **11,872** | **410** | **968** |

The full shop and robots absorb about 31% of the iron bill at this operating point. The rate sheet is a ceiling for laying out the districts. The campaign below is a finite order. Do not continuously manufacture tiles, silos or science without a consumer.

### Hand ratios you can check on the map

* **Blue** — 90 packs require 90 engines, 135 red circuits, 45 sulfur. At 24 seconds per two packs and speed 0.75, use 24 AM2. The red circuit bill alone consumes 270 plastic/min.
* **Purple** — six crafts/min turn 180 rails, six electric furnaces and six productivity modules into 18 packs. Rails consume 90 steel, 90 stone and 90 sticks. Furnaces take 60 steel and 60 bricks. The modules and furnaces together consume 60 red circuits. Use three final AM2. **One 18/min purple line consumes more steel than the entire 90/min RGB factory.**
* **Yellow** — six crafts/min take 12 processors, six frames and 18 lightweight structures. Those structures alone use 360 copper, 36 steel and 90 plastic/min. Use three final AM2. Put the frame split after the robot reserve and before uncontrolled buffering.
* **Launch** — 50 parts take 50 each of processors, lightweight structures and rocket fuel. At 24 parts/min that adds 24 of each per minute. Twelve foundations add 240 steel and 240 cable/min. Build the starter's 60 foundations first, then the flight payloads. Keep the next 50-part set behind a separate stock limit.
* **Laboratory productivity** — no bonus is assumed. First spend 36 basic productivity modules on the original 18 labs if supply permits. That costs 180 green and 180 red circuits. At +8% output with two modules, pack draw per research unit is about 92.6% of baseline when the bonus is used. Keep purple's six modules/min reserved. Reprice speed and power before adding modules to the entire plant.

### Machines and material distribution

AM2 count = round up (output per minute × recipe seconds ÷ outputs per craft ÷ 45). A steel furnace has 120 crafting seconds/min. The catalog yields 37.5 plates or 7.5 steel per furnace-minute.

| Production group | Gross output/min | Minimum machines | Layout choice |
|---|---|---|---|
| Red / green / blue / purple / yellow | 90 / 90 / 90 / 18 / 18 | 10 / 12 / 24 / 3 / 3 | Give the last two rows room to double |
| Cable / green circuits / red circuits | 6,586 / 1,712 / 293.5 | 37 / 20 / 40 | Direct-insert cable, leave extra cable capacity beside red circuits |
| Processors / lightweight structures | 36 / 42 | 8 / 14 | 10 / 16, with independent feeds to yellow and rockets |
| Engines / electric engines / frames | 102 / 12 / 12 | 23 / 3 / 6 | 26 / 6 / 8 to bank silo motors |
| Rocket fuel / foundations | 24 / 12 | 8 / 3 | 10 / 4 with separate light-oil and steel reserves |
| Iron / copper / steel / brick | 7,740 / 4,247 / 702 / 160 | 207 / 114 / 94 / 5 | 216 / 120 / 96 / 8 |
| Plastic / solid fuel / batteries | 797 / 240 / 24 | 7 / 4 / 2 chemical plants | 8 / 5 / 3 |
| Refining / heavy cracking / light cracking | 118.7 / 69.7 / 159.8 crafts | 10 / 3 / 6 | Allow an eleventh refinery and additional cracking for uranium acid |

The all-on recipe minimum is **251 AM2, 420 steel furnaces, 26 chemical plants, 10 refineries and two silos**, before extra parallel feeds, concrete production and batch construction recipes. Target about 300 AM2 and 440 steel furnaces. This is the ground factory. Space and the centrifuge district are separate.

**Standard smelting unit.** A yellow belt is 900 items/min. Thirty unboosted drills fill one at 30 ore/min apiece. Use opposing staggered rows and balance both lanes. Feed 24 steel furnaces from a full ore belt with separate fuel, or two half-belt banks of 12 with mixed ore and coal. Do not assume a single mixed belt can carry 900 ore. Nine iron blocks and five copper blocks give 8,100 and 4,500/min. Four dedicated iron blocks feed 96 steel furnaces directly for 720 steel/min. The remaining five iron belts carry at most 4,500/min against about 4,232 needed. Preserve crossfeeds so stalled steel cannot strand iron.

**Bus corridor.** Start with five iron, five copper, one steel, two green circuit, one red circuit, one plastic, one coal for chemistry, and stone/brick lanes. Reserve additional lanes for copper, green circuits and a second plastic belt. Run a separate coal spine to furnaces. Split into two corridors if crossing costs grow. Supply gears, cable and pipes locally. Copper consumed in the circuit district need not travel down the entire bus. Move packs to labs on their own return belts.

**Extraction.** Minimum regular drills at 30/min are 258 iron, 142 copper, 33 coal and 14 stone. The 480-drill order allows 33 extra above that minimum, including uranium or replacement positions. Count actual drill coverage. The known eastern 16-drill line can put only 450 ore/min through its mixed belt, about 6% of full iron demand. It is one half-block. The plan needs several new patches or much larger fields. See the linked scout report for the verified oil and uranium fields. Additional metal capacity still needs surveying.

## 4 • Sequence production by the resources actually arriving

| Operating point | Iron/min | Copper/min | Steel/min | Crude/min | What runs |
|---|---:|---:|---:|---:|---|
| Seed | 602 | 180 | 35 | 608 | 20% shop, 4 builders and 2 logistics bots/min |
| Growth | 2,454 | 917 | 129 | 3,082 | Half shop, 60 RGB and the same robot rate |
| Bank capital | 3,923 | 1,767 | 257 | 5,144 | Half shop, 90 RGB, robots, materials for both silos, pad, starter and six centrifuges over 40 minutes |
| Launch campaign | 4,474 | 2,690 | 419 | 8,003 | Quarter shop, 90 RGB, 24 parts/min, 12 tiles/min and machinery payloads over 40 minutes |
| All loads | 7,740 | 4,247 | 702 | 11,872 | The simultaneous production table above |

Operating points are examples, not elapsed phases to add together. The launch row pauses additional robots and advanced science. Overlay the purple and yellow batches using the incremental rows when supplies allow. Capital banking means accumulating unlocked ingredients, not crafting locked recipes. The starter pack and foundations themselves require the silo unlock.

**Oil sets the pace.** The historical control measured 1,654 crude/min from three wells near minute 90. At this flow even the growth point is short by about 1,430. Survey and connect fields at the beginning. At comparable yields, growth needs about six wells total, capital banking ten, launch fifteen and full overlap twenty-two, before depletion. Use metered aggregate yield, not well count. The proposed 18 new pumpjacks plus three installed and two spares cover only the planning estimate.

For full overlap the plants need 9,725 gas, 2,640 light oil and 180 heavy oil/min. A 100-crude cycle gives 25 heavy, 45 light and 55 gas. Crack only the unreserved heavy and light fractions. Equivalent crude = 100 × (9,725 + 2/3 × 2,640 + 0.5 × 180) / 97.5 = 11,872/min. Use pump conditions to preserve lubricant and fuel and prevent any one output backing up. Ten refineries give 12,000/min, almost no spare room. Uranium mining adds acid demand separately. At the old three-well rate, even 150 minutes without depletion would deliver only 248,100 crude.

**Power.** AM2, chemical plants, refineries and silos at recipe minimum draw about 48 MW at full machine use. Add 40 MW for 447 regular drills, 5.4 MW for 90 labs, about 2 MW for pumps extracting crude, 2.1 MW for six centrifuges, and allow 20–35 MW for arms, ports, drains, charging and extra machinery. Budget roughly 118–133 MW before reserve. Verify peaks. Steel furnace firing is already in the coal column and does not draw grid power.

Use the starter's one reactor and eight total exchangers to reach 40 MW with four exchangers and seven or more turbines. Bank steam before large swarms. A 20-boiler, 40-engine block is a 36 MW bridge at up to 540 coal/min, requiring another 18 drills at full load. Two adjacent fueled reactors can provide 160 MW thermal with the neighbor bonus. Plan for 16 exchangers, 28 turbines, water, heat routing and steam buffers. In the model the additional nuclear order is one reactor, eight exchangers, 18 turbines, 50 heat pipes and three offshore pumps. A simultaneous peak at the high end leaves limited headroom. Retain the coal bridge until verified. Startup kit inventory covers only part of the build. Verify that the second core can actually sit against the first or relocate the plant.

### Fuel processing is three different jobs

* **Mine and process.** Uranium mining research takes 100 RGB after concrete. Mining uranium triggers processing. One unboosted drill produces 15/min at mining time 2. Six centrifuges take 300 ore/min, or 20 drills and about 300 acid/min. The acid adds six iron, 30 sulfur, 450 gas and about 462 crude/min with full cracking. Allocate the additional acid capacity and pipe water.
* **Make fresh cells and reprocess spent cells.** At 10 ore per 12-second cycle, six centrifuges yield 30 rolls/min. U-235 has probability 0.007. Expect 0.21 U-235/min, about one every 4.8 minutes, or about 14.2 minutes to reach 95% probability of at least one. Nuclear power takes 800 RGB. One U-235, 19 U-238 and ten iron make ten cells. Two continuously burning reactors consume 0.6 cells/min combined. The expected yield is 2.1 cells/min before reprocessing. Keep the 88 stock cells as a buffer, with controlled fueling and both cores synchronized. After the purple research, process five spent cells into three U-238. There were already eleven spent cells at minute 90.
* **Optional vehicle fuel.** The item named `nuclear-fuel` needs Kovarex research, another 1,000 each of RGB and white, followed by 90 seconds with one rocket fuel and one U-235. That adds at least 16.7 minutes of 60/min white production. The enrichment recipe itself needs a 40 U-235 seed. It is not needed to craft the first vehicle fuel item. At six centrifuges, forty fresh U-235 would take roughly 190 minutes in expectation before other uses. The base campaign targets reactor cells and spent-cell processing. For the vehicle-fuel interpretation, increase the white target to 2,500 and budget a separate U-235 before departure.

## 5 • Launch and flight arithmetic

Two silos reduce dependence on a perfect launch turnaround. Each silo costs 1,000 steel, 200 processors, 200 electric engines, 100 pipes and 1,000 concrete. The landing pad adds 25 steel, ten processors and 200 concrete. The starter adds 20 steel, 20 processors and 60 foundations. Total bank for these three jobs is **3,645 steel including the 60 foundations, 430 processors, 400 electric engines, 200 pipes and 2,200 concrete**. The processor and electric engine recipes add upstream material costs beyond these line items. Concrete at 2,200 needs 220 ore, 1,100 bricks and 22,000 water. Two AM2 can do it in about 24.5 minutes.

One flight costs 50 processors, 50 lightweight structures and 50 rocket fuel even when carrying a single machine. That is 1,705 iron, 3,000 copper and 8,761 crude before cargo. At 3 seconds per part, one plain silo spends 150 seconds crafting each rocket before launch overhead. Two have 40 parts/min combined recipe capacity. A supply of 24 parts/min funds a departure every 125 seconds on average or **37.5 productive minutes for 18 rockets**. Budget about 45–55 elapsed minutes. Verify that alternating silos and loading actually support this.

### One possible 18-flight allocation

The local engine reports 1,000 kg capacity. One foundation weighs 20 kg. The five mixed loads below each total exactly 1,000 kg. These are verified weight sums, **not** verified automatic requests, valid deck geometry or flight tests. Send mixed cargo manually through legitimate game actions if supported. If the loader needs separate launches, charge a full rocket for each extra load.

| Flights | Payload |
|---|---|
| 1 | One starter pack, establishing the hub over Nauvis |
| 2–7 | 300 extra foundation tiles, 50 per flight |
| 8 | Three collectors, three crushers, one electric furnace, five AM2, 14 solar panels |
| 9 | 40 belts, 24 inserters, four underground endpoints, two splitters |
| 10–15 | Another 300 foundation tiles |
| 16 | One thruster, three chemical plants, 12 solar panels, six gun turrets, two tanks, 20 pipes |
| 17 | 40 belts, 18 inserters, four underground endpoints, two splitters, four deciders, two constants |
| 18 | 60 firearm magazines, ten repair packs, eight underground pipe endpoints, seven inserters |

Move loads 8 and 9 earlier if enough tiles are placed. Start collecting and crushing as soon as possible. The starter creates a 10×10 deck including an 8×8 hub, leaving 36 free tiles. With 600 extra tiles there are 636 usable before equipment. The major machines and tanks take about 422 tiles. Belts, hands, pipes and circuits consume most of the rest. Preserve collector edges, continuous foundation and the unobstructed thruster exhaust. Leave one or two 50-tile contingency flights in the budget if routing requires them. No passenger or colony cargo allowance is included.

**Science deck.** Building the first collector unlocks white. Four AM2 at 15 packs/min each need 12 ice, 12 carbon and 24 iron plates/min. One electric furnace supplies 37.5 plates/min. The 1,500-pack research order takes 300 ice, 300 carbon and 600 iron, equivalent to 60 oxide, 30 carbonic and 30 metallic crushes before recycled chunks. At 60/min this is 2.4, 1.2 and 1.2 crushes/min. Check actual asteroid arrivals, hub inventory, power and drops to the landing pad. Four machines are the correct scale here because the recipe yields five packs per craft. After researching the route, pause white to free furnace capacity for ammunition.

**Propulsion and defense.** Use one ice melter, one fuel plant and one oxidizer plant. Each propellant recipe produces 75 units in two seconds from ten water and either two carbon or two iron ore. At 30 crafts/min each, the two plants need 60 carbon, 60 iron ore and 600 water/min, hence 30 ice/min. This corresponds to six carbonic, three metallic and six oxide crushes/min before ammo. Buffer both fluids while parked and throttle to measured supply. The fifth assembler makes magazines. Each magazine costs four plates, so the single furnace can supply about 9.4/min once white stops. Stock the guns and check interception coverage before departure. Sixty magazines is a starting allowance, not proof of sufficient defense.

At Nauvis's 300% orbital solar multiplier, 14 ordinary panels provide 2.52 MW and 26 provide 4.68 MW. Three crushers at 540 kW each are intermittent loads. Stagger them and verify power. A ship leaving Nauvis ends local white supply unless it has banked packs or a second station is built. The one-hull approach is chosen for first departure.

## 6 • Campaign sanity check and construction order

| Gross order from minute 90 | Iron ore | Copper ore | Steel included | Crude |
|---|---:|---:|---:|---:|
| Research, two silos, starter, pad, 18 rockets, 600 extra tiles, machinery payloads and six centrifuges | 253,666 | 151,737 | 24,409 | 425,313 |
| Construction allowance, additional nuclear plant components, 300 builders, 100 logistics bots and 1,500 mines | 100,293 | 28,695 | 7,335 | 77,359 |
| **Combined** | **353,959** | **180,432** | **31,744** | **502,672** |
| **Average across 150 minutes** | **2,360/min** | **1,203/min** | **212/min** | **3,351/min** |

This is a scale check, not a deadline guarantee. It rounds purple to 51 packs, uses continuous ratios for intermediates, charges machinery gross without salvage credits, and assumes advanced cracking across the combined bill. Add uranium ore, mining acid, new fuel cells, steam backup, extra water and infrastructure, replacement losses and any extra launch loads. Starting stocks and existing equipment can offset some costs. The original three wells cannot deliver even the campaign average. **The first survey order is more crude, then iron, copper, coal, stone and uranium.**

### First build packets

1. **Convert and manufacture.** Stop the starter pack lines. Keep laboratories, robot production and bulk inputs intact. Reassign production to the seed shop. Prepare the first military batch, workers, radar and ports. Send roughly 50 mines per reachable nest in a concentrated wave, retaining replacement stock. Lay out a staggered three-to-four-row perimeter for the expanded estate.
2. **Claim the industrial site.** Reserve the full smelting area, bus crossings and oil shore before placing consumer rows. The first two iron blocks and one copper block need 90 drills, 72 furnaces, fuel, power and belts. Split some iron into steel immediately. Order more coal drills at the same time. Do not remove working mine sections until replacements are feeding the shared supply.
3. **Release the full drawings in parallel.** Queue the remaining drill fields, multiple smelting stacks, mall feeders, circuits, power, oil cracking, engine rows and 90-lab district against real equipment production. Prebuild shell footprints for locked recipes where the toolkit permits it. Reserve foundations and port steel separately. Measure net additions, delivered belts, charged builders, free output inventory and sustained extraction. Keep the big plan ready even when only the first packet is funded.
4. **Build the launch industry before commissioning the silo.** Bank processors, motors, concrete and steel as unlocks arrive. Manufacture centrifuges, turrets and solar in parallel. Meter plastic and fuel reserves. Spend purple on reprocessing and yellow on worker speed 3. Start white before finishing the ship.
5. **Use short checks.** Two minutes is enough to catch a disconnected belt, missing pole, empty mall line or robot charging collapse. Distinguish blocked inputs from a filled reserve. Short checks cannot prove sustained 60 SPM. Record actual consumption and stock changes before claiming a rate.

### Reproduce the figures

From C:/fk/ember with PYTHONPATH set to C:/fk, run `python foundry_numbers.py`. It reads the Steady 50 minute-90 technology set and fk recipe catalog, prints prerequisite groups, material bills and ideal machine counts, and checks the five payload masses. The raw recipe model follows [Orbit](orbit_budget.py). The [runtime weight probe](foundry_numbers.lua) is read-only. The local Space Age data sets a 50-part rocket and a 1,000 kg payload. Historical oil evidence is in [Horizon](HORIZON.md). No new save, replay or factory construction is part of this estimate.
