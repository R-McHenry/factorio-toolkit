# 5.0.13: wire ports on sealed modules (2026-12-09)

A sealed module's circuit input or output is a port like any other (Rory 12-09; exp10 finding 19).

```
module IronStart size 18x33 {
  port gear_ctl : wire red @n7
  g1 = Assembler<recipe=iron-gear-wheel> @(7, 18) when gear_ctl.iron-gear-wheel < 100
  ...
}
set bus_ge: read=hold-all
wire gear_ctl red: bus_ge -> fe_start.gear_ctl
```

## What a port is

- **Declaring one:** `port NAME : wire red|green @SIDE[POS]` declares a circuit connection point on
  the frame's edge. It seals the module as an item port does, and is placed and turned the same way.
- **Inside the module:** the port is a wire named NAME, an ordinary circuit network with no fixed
  purpose. `when NAME.SIGNAL < N` gates a machine or a net's hands on any signal on it.
  `wire NAME red: a -> b` joins more inner entities to it, which read or write it with their own
  circuit settings (`cb.`).
- **From the parent:** `inst.NAME` is an end of any wire of its colour. The outer and inner wires
  become one network in the game.
- **The seal holds:** a world wire still can't name an inner machine, and the refusal now explains
  wire ports.
- **Check lines:** a port used inside with no wire outside, or wired outside and used by nothing
  inside, gets a `no-wire` check line.
- **In the game:** ends within 9 tiles get a direct wire. A longer run goes through one medium pole on
  the port's tile (`circuit-poles/port-<inst>-<name>`), plus hop poles as needed. A staged play must
  give that pole a stage.

## Measured

- **Live check** (`tools/laptop_server.py wireports`): a sealed module's gated inserter, driven by a
  constant combinator outside and built by robots, moved 0 plates at signal 10 and 40 at signal 1,
  twice over.
- **exp10's IronStart** with a port, on a copy: the paper build is complete (128 of 128 nets), and
  the gates and the wire are in world.fkp and the stage files.
- **Tests:** test_wire_ports (9), test_circuits, test_open_circuits, test_ghost_wires, test_lang,
  test_elaborate, test_contract, test_examples_docs.
- **router_tests:** 861 of 861 on the branch.
