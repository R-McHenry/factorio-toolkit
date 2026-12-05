# 4.3.0: `fk stats` reads every graph the game keeps (2026-12-05)

Rory, 2026-12-05: "In game there is a graph of power, production, also pollution. Ultimately that
should be somehting the toolkit can grab from the game without having to run its own sensing
scripts".

The game keeps each of those graphs as a LuaFlowStatistics, with the same windows (5s to 1000h)
and the same 300 samples per window as the production panel. `fk stats` already read the item and
fluid ones. It now reads all of them, on any surface. They are still free reads: a player opens
these panels from anywhere, and nothing here keeps state or raises an alert.

```
fk stats GAME --pollution [--window 1h] [--series N] [--items NAME,...]
fk stats GAME --kills | --built
fk stats GAME --power                          # every electric network: id, poles, made, used
fk stats GAME --power --network ID | --at X,Y  # one network's graph, per entity
fk stats GAME --surface vulcanus | platform-1  # any surface, with any of the above
```

| graph | the game's call | made side | used side |
|---|---|---|---|
| items (`--fluids`: fluids) | `force.get_item_production_statistics(surface)` | made | used |
| `--pollution` | `game.get_pollution_statistics(surface)` | emitted, per entity | absorbed (tile-proxy, tree-proxy, spawners) |
| `--kills` | `force.get_kill_count_statistics(surface)` | what the force killed | what it lost |
| `--built` | `force.get_entity_build_count_statistics(surface)` | built | mined |
| `--power` | a pole's `electric_network_statistics` | made, per generator | used, per consumer |

- **Columns:** per minute over the window, the count over the window, and the totals since the
  map began. Pollution also prints the surface's total pollution now. Rows other than items and
  fluids are sorted by their flow, the biggest first.
- **Power** is printed in watts. The game's electric flow is joules per tick, so W = flow x 60
  (`power.FLOW_W`). Totals are joules. The network's count column is left out: `count=true` on an
  electric graph is not energy.
- **Picking a network:**
  - With neither option, `--power` lists the surface's networks: id, poles, made and used, and
    one pole's position. The biggest network comes first.
  - `--network ID` reads that network.
  - `--at X,Y` reads the network of the force's pole within 1.5 tiles of X,Y, as
    `read-terrain`'s `power grid` does.
- **`--series N`** works with every graph: the window's 300 samples in N points, oldest first.
  Power points are the mean W in each point. Items and fluids still need `--items`, since their
  graph is per item. The other graphs draw every name, or only the names `--items` gives.
- **Refused before the game is read:** two graphs at once, `--network`/`--at` without `--power`,
  both of them, and an `--at` that is not X,Y.

**Lab check** (2026-12-05, a paused copy of the swarm's heron-long-313h, 2.1, tick 67745170, the
toolkit from this branch):

- `--pollution --window 1h`: 18 sources, 198,748 pollution on nauvis. Drills emit 1,168/min;
  tiles absorb 2,275/min and trees 1,100/min.
- `--kills --window 1h`: 87 kinds. It killed big biters at 15.9/min and lost land mines at
  12.5/min and laser turrets at 3.4/min.
- `--built --window 10h`: 80 kinds, land mines 16.1/min built.
- `--power`: 16 networks. Network 1 has 5,160 poles and made 585 MW, using 583 MW. The other 15
  are idle stubs of 1 to 180 poles.
- `--power --network 1`: steam turbines 577 MW (262 TJ in all), roboports 141 MW, assemblers 3
  133 MW, beacons 107 MW. The turbines' own `energy_generated_last_tick x 60` gave 611.6 MW on
  the same tick (the probe that confirmed the units), against the graph's 577 MW over the minute.
- `--power --network 1 --window 1h --series 6`: turbines 519, 492, 536, 537, 480, 489 MW per
  10 minutes.
- `--surface vulcanus --items tungsten-plate --window 1h`: 3,256 made. `--surface platform-1`:
  a platform's 8 items, 870 space science made in the hour. `--surface gleba --kills`: 25 kinds.
- **Timing:** a bare `tech` call through the sim wrapper took 4.8 s, and these reads 5.1 to 5.6 s.
  The longest was the 1000h, 300-point series over every one of network 1's 26 entities.

Tests: tests/test_stats_graphs.py (11). The item read is unchanged (tests/test_freereads.py).
