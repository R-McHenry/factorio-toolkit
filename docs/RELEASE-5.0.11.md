# 5.0.11: a play's paste lays its wires (2026-12-08)

## Wires from a sim paste (exp10 finding 17)

**The cause.** `fk sim paste` of a `.fkp` (`Sim._rows`) read the rows but threw away the layout's
`w` records. The paste's design had no circuit wires: the blueprint carried none, and the wire pass
had nothing to lay, so it said nothing. exp10's auto mall was built with 0 connections on every
connector, and its set-recipe assembler ran uncapped: 596 inserters.

**Game behaviour, measured on 2.1.27:**
- wires in a blueprint stay on the ghosts, and robots build them wired;
- a Lua wire from a ghost to a standing entity survives the robot build;
- a blueprint pasted over a standing entity connects its wire.

**The fix:**
- `Sim._rows` returns the `w` records, and `apply.paste_at(..., wires=)` takes them.
- The blueprint carries every wire between pasted rows, and the wire pass lays the design's wires
  on built entities.
- `fkcore/wires.py` reads and lays wires on ghosts, and never cuts one with a ghost end.
- **The report line:** a paste always has a wires line where the design has wires. It reads
  `wires: 3 in the design here, 3 in the game after the paste`, or `... 3 added (3 on ghosts: robots
  build them wired), 0 cut, N wait for an end that is not in the game yet`.

`python tools/laptop_server.py ghostwires` goes through the sim's paste path:

| | connections after the build |
|---|---|
| before | decider 0, arithmetic 0, chests 0/0 |
| after | decider 3, arithmetic 1, chests 1/1 |

A paste over built, unwired entities lays all three wires.

## `cb.` / `bp.` fields checked (exp10 finding 18)

- **The field lists:** `tools/read_blueprint_fields.py` reads each entity type's blueprint and
  control-behaviour fields from the game's `runtime-api.json` (2.1.27), confirms them live on 43
  types, and writes `fkcore/data/blueprint_fields.json`.
- **The check:** a `set` field, or a Literal file field, that the type lacks gets a CIRCUIT check
  line naming the fields it does have. The field is still written.
- **Found doing this:** an assembler's set-recipe field is `cb.set_recipe`, not
  `cb.circuit_set_recipe` (the game ignores the latter), and `read_contents`, not
  `circuit_read_contents`. LANGUAGE.md's example used the wrong one; it is fixed.
- **The roboport:** it does take `read_items_mode` (0 none, 1 logistics, 2 missing requests), so
  exp10's `=1` was the default.
- **Known false alarm:** the legacy roboport `read_logistics` is flagged, though the game takes it.

## Tests

- test_ghost_wires: 12 tests.
- Passing: test_open_circuits, test_literal_cb, test_sim, test_apply, test_paste, test_hand,
  test_contract.
- router_tests: 861 of 861 on the branch.
