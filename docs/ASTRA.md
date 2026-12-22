# Astra | Field guide and acceptance notes

The examples use Factorio 2.1.28. Run from the toolkit root. The Python examples assume a connected game called `game`. See [API](API.md) for make script calls and [the live example](../tests/test_astra_live.py) for a complete private run.

## A01 | Recover an editable block (X1, X2, X9, M27)

`python -m fk read --sim --folder FOLDER -o factory.json --editable factory.ent` saves a reading and a labelled Literal. Omit the area to capture the force on the surface. Capture more than the intended block to see both ends of boundary wires.

```python
from pathlib import Path
from fk.game.reading import load
from fk.game.inspection import section, occupancy
from fk.game.compare import to_literal, as_module, compare
from fk.design.elaborate import elaborate

r = load("factory.json")
part, crossing, straddling = section(r, (-12, 18, -12, 18))
print(crossing, straddling, occupancy(r).get((-11, 18)))
to_literal(part, "pole.ent", editable=True)
Path("block.fk").write_text(as_module(part, "Block", literal_file="pole.ent"),
                            encoding="utf-8")
design = elaborate("block.fk", module="Block")
print(design.findings, compare(part, design.layout).differs)
```

Coordinates remain absolute. Select by origin using inclusive bounds. Straddling keys include bodies reaching into the area from outside. Occupancy is a footprint index. Check terrain, resources and game placement separately. The section keeps the selected entities' Seen rows. Use the wider reading for `fk.game.found.found_nets(r)`, carrier keys, drivers and consumers, and the existing walk view. Generated module ports are belt hints. Pipe connections and unobserved neighbours require inspection.

Editable text retains structural attributes present in the layout and internal wires. Live inventory, status, ghost state and orders stay in the JSON. A structural export includes ghosts and pending removals as design entities. Check `r.skipped` and `r.seen` before reuse. A standing vehicle may overlap buildings. Use `section(r, r.area, exclude=[vehicle_key])` to omit it from a static design. Installed contents alone do not create module requests. The default export remains a blueprint.

## A04 | Expand power (Y13–Y17)

`write_layout` generates reachable same-id copper. Direct paste sends the layout's actual wire rows. A new layout without any standing anchors has no declared relationship to its neighbours. A game grid number is an observation, never a durable design id.

After `join_standing` and power placement, pass the relevant pole keys to selection. For example, in the Ember compound builder use

```python
extension = select(full, design, roots, nets=list(design.nets),
                   covers=["power"], anchors=anchors)
write_layout(extension, "extension.fkp")
```

Keep the anchor set local. Selected poles are part of the paste, so read them again if the factory changed. Without anchors the original selection rule drops a wire when either end is absent. For multiple grids give `join_standing(..., power_ids={reading_key: "east", ...})` explicit assignments. Omitted poles use "0". Conflicting ids across an existing copper edge fail. Editable source assigns each observed connected component a local id based on one pole label. Copy its power attribute onto the added pole and enlarge the module box. The live test does this without a wire command.

## A02 | Check construction (K9, K16, X10)

```text
cop: paste extension.fkp @0,0 ghosts strict
when built cop
```

Strict checks the original names, cells and meaningful directions every look until satisfied. A later matching build can satisfy a previously refused cell. A straight pipe still needs to stand. Belts need the requested direction. A turned furnace, roboport or substation counts on the cells it was pasted on: the game stands it facing north. Old plans track accepted work. Use `fk.game.inspection.construction(fresh, layout, change=result)` for per-cell acceptance and current state. Retain paste findings for refusal reasons. Existing matches count as accepted. A live two-piece test accepted a wooden chest ghost and refused the drill at (263,220) for lack of a resource. A missing accepted entity may have disappeared later. Read the whole intended area and use the original placement transform. The structural comparison can also flag settings and wiring. Operational status is separate.

## A03 and A06 | Delivery and robot activity (K16, X1, X20)

```python
from fk.game.inspection import locations
from fk.game import swarm

print(list(locations(r, "storage-chest")))
s = swarm.sample(game, "storage-chest")
print(swarm.supply(s, (-8, 18), demand=1))
print(swarm.counts(s, (-20, 0, 10, 30)))
```

`locations` lists physical holdings visible to the reader, including hands and trunks. `have` sums game stock across networks. `free` subtracts aggregate obligations for ghosts, requests and upgrades. Neither establishes local delivery. Supply lists covering networks separately using construction squares, available builders, game stock and available supply by provider type. Shortfall compares declared demand with provider counts. Buffer eligibility, robot assignments, mobile coverage, other jobs and already travelling cargo can affect delivery. An empty result means no sampled coverage. Never sum overlapping networks as a promise of delivery.

`fk read --swarm --stock-item small-electric-pole` prints a snapshot alongside the reading summary. For repeated sampling call `swarm.sample` alone. Keep the raw dictionaries, including tick, positions, energy, cargo, order queue, charging and waiting counts. The caller controls the clock. In a private test advance 300 ticks between observations for five game seconds. `swarm.averages(samples, area)` uses left endpoints weighted by ticks. Current positions, first order type and charge or cargo state are separate counts and can overlap. Targeting counts outside robots whose first target is inside. Unknown includes empty robots with no observed charging state. Short trips between observations can be missed.

## A05 | Quantities and evidence (K19, K24)

```python
from fk.api import material_cost, ratio
from fk.planner.record import throughput

cost = material_cost({"transport-belt": 120, "inserter": 24,
                      "electric-mining-drill": 4, "assembling-machine-2": 6})
print(cost.raw, cost.findings)
print(ratio("inserter", 2).machines)
# For two IntervalRow values from one history
# print(throughput(first, last, "inserter"))
```

Cost uses continuous craft equivalents and machine-seconds. Options match ratio, including recipes, machines, modules, raw boundaries and mining productivity. No whole-batch rounding or guaranteed supply is assumed. Throughput gives measured production, use and network stock change over the requested ticks. The archived Steady 50 record shows 54 robots made over ticks 313200 to 326700, or 0.24/s over 225 seconds, with zero net change in network stock. It cannot attribute force totals to one block. Use rate_plan for conditional steady state, inspect exclusions, and measure actual delivery. Finite chest refill, mixed lanes, lab demand and fluid routing still need case-specific verification.

## A07 | Changeover (X1, X13)

Inspect `list(fk.game.inspection.hands(r))` with the inspection module imported. Target positions are game centres. Resolved keys refer to the same reading. An absent target may be outside the sample or not established yet. The hand's outside_recipe field compares item names to known ingredients. It cannot prove current insertion capacity. No hand is cleared automatically.

In the private test an AM2 held four plates and two finished gears with progress set to 0.5. Setting copper cable returned six plates and two gears from Factorio's set_recipe. The machine was empty with zero progress. The nearby unpowered inserter retained its plate and pointed to the new recipe. Removed items are reported in Changed.changed and lines. The free action does not return them to a player inventory. The held plate remained after setting a copper filter and marking the inserter for deconstruction. The assembler reported its pending AM3 upgrade. In the powered test a circuit-disabled inserter kept its copper plate during the robot upgrade from AM2 to AM3. The gear recipe and two finished gears survived. Deconstructing both entities returned the copper plate, both gears, the inserter and the AM3 to network storage.

## A08 | Reproduction

Run `python -m unittest tests.test_astra tests.test_astra_rates`. For the private acceptance test set FK_LIVE=1 and FK_ASTRA_MAP to the absolute path to steady50_ninety.zip and run `python -m unittest tests.test_astra_live tests.test_astra_delivery`. The test starts an isolated copy under .game and stops its own server. Its assertions depend on this particular save.

The accepted extension at (-11,18) kept the three original boundary wires at (-12,18). A construction order was visible after five seconds and the pole stood by ten seconds. Repeated paste and separate power ids were checked independently. A pair of connected ghosts retained the wire through save and reload. Four swarm calls took roughly 10–13 ms each with 50 deployed logistics robots. A full read of 2,712 entities took roughly 220–280 ms on this laptop.

On the archived flightbus_mid reading, 3,896 entities and 350 wires elaborated and compared cleanly. Writing a static layout required excluding the spidertron overlapping a lab. The remaining 3,895 entities and 350 wires also compared cleanly after writing and loading the .fkp. A fresh Steady 50 replay on Factorio 2.1.28 ran from a private copy of start.zip through the planned stop at 90:45. All 589 action texts and start, completion and built ticks matched the historical record. All 92 interval rows and 92 capital rows were equal. The 11 named saves went to the private planner. Research, first and fifty occurred at 87:40, 87:50 and 88:40. At 89:00 the game had made 54 and deployed 104. Of 76 recipe actions, 37 reported removed items totalling 429 units.

## Measuring a replay

Add `--robot-ticks 300 --new-record --record trial` to sim play. This records every five seconds from the actual start or resume point plus the final tick. The file plays/trial.robots.jsonl must be new. The ordinary record retains its cadence. In Python use `play(..., robot_ticks=300, on_robots=samples.append)`. Zero disables sampling. Include --fresh for the full opening. The optional --new-record preflight checks the main record and log for collisions. Same-named saves inside the plan still require a separate folder.

```python
import json
from fk.game import swarm
with open("plays/trial.robots.jsonl", encoding="utf-8") as stream:
    samples = [json.loads(line) for line in stream]
print(swarm.averages(samples))
print(swarm.averages(samples, (-20, 0, 10, 30)))
```

Replaying the section from steady50_bridge at 48:40 through 60:15 produced 140 five-second samples. All 12 shared minute boundaries gave identical interval rows. From 50:00 to 58:00, 34.93 construction robots were deployed on average, 15.34 carrying, 2.58 charging, and 14.33 with construction as their first order. These categories overlap.

For an item sample, each network includes targeted pickups and deliveries, their point locations and in_transit from robot cargo. Deliveries can include pods. Pickup totals cover points exposed as providers, storage and requesters. `swarm.obligations(s)` groups normal-quality ghosts, proxies and upgrades by the exact set of covering networks returned by Factorio. The empty tuple identifies uncovered jobs. Overlapping networks count each job once.

In tests.test_astra_delivery two wooden chests were in storage. Ten ticks after ordering construction the network stock and provider supply both read one. The storage point had one targeted pickup and the robot had no cargo. Later the robot held one chest with the ghost still pending. Do not subtract targeted pickups from available supply again. There is no guarantee of assignment to a particular job.

## Conditional rates and lane checks

Run this example from Ember with fk on PYTHONPATH.

```python
from fk.api import elaborate, rate_plan

labs = elaborate("labs24.fk")
demand = {f"labs/{i}/m.feed": {"automation-science-pack": .05,
                              "logistic-science-pack": .05} for i in range(8)}
p = rate_plan(labs, terminal_rates=demand)
print(p.demands, p.supplies, p.unconnected, p.not_planned)
key = ("feedstock.take", "copper-plate")
north = elaborate("northcu.fk")
print(rate_plan(north).depletion({key: 84}, {key: 0}))
print(rate_plan(north, refill={key: .2}).supplies)
```

Specify every item on an overridden lab or roboport input. These are independent draws. Pack shortages do not pause the other draws. To set a research scenario use tech_cost(name).packs and .time together with your lab speed assumption. The eight labs above propagate 0.4/s of each pack. With squadron.fk, feedstock.deploy asking for 0.05 construction robots/s gives that planned rate. The game must still have space and accept them. Without overrides the original exclusions remain visible.

Supplies give port, item, planned draw and cap (None for unlimited). Demands give port, item, requested and planned flow. At 0.84/s, 84 plates last 100 seconds without refill. A refill cap of 0.2/s limits steady supply to that rate. Depletion returns None for missing stock or refill and infinity for a fully replenished source. These assume constant rates. For drive.fk, 0.075 electric engines/s needs 1.125 lubricant/s and assumes 0.15 circuits/s and 0.075 engines/s outside the nets. Check fluid box errors separately.

Use `fk.game.inspection.lane_graph(r, hand=1, bulk_hand=1)` with the force's hand sizes for incoming and outgoing edges, filters, capacities and problems. `list(closed_lanes(r))` from the same module or `fk inspect --closed-lanes` identifies underground side feeds blocked by geometry. Capture both endpoints. Ghosts are excluded.

In isolated copies of loom_live and woven_live the judge found one closed lane in Loom, the right lane from (19,5) into (18,5), and none in Woven. After 120 game seconds Loom held four green packs on lane 2 at (19,5). Woven had red packs at the downstream (12,-1). These observations alone cannot prove sustained delivery. The original routegreen sharing case now writes the judged plates+circuits inserter at ~plates/i2. The writer still rejects multiple nets on a single belt lane.

On a copy of sproutd_probe the first lab had empty module slots. Inserting two productivity modules for a controlled check yielded two in lab_modules and an items attribute with inventory 3 and stacks 0 and 1. A slot argument to carry identifies a stack within an inventory.
