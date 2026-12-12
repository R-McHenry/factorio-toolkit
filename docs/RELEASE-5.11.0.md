# 5.11.0: the prototype as it stands (2026-12-12)

The last release of the 5.x prototype. `SPEC-5.md` is its spec; `SPEC.md` is the design, and
`PROTOTYPE.md` lists the promises of the design this code does not meet. No player docs,
kickoff or run was made for this release.

**What came together**

- **No `size`, no corners** (`docs\RELEASE-no-size.md`; SPEC-5 G3, G8, G25, G26): an area is a
  box or a shape about its origin; `size WxH` is refused in `.fk`, `.fkp` and surface files with
  the box to write; nothing past the parser holds a corner.
- **The build script is Python only** (`docs\RELEASE-retire-fkb.md`): `.fkb` and
  `fkcore\script.py` are gone; `fk build X.build.py` runs the script with the run context
  (`fkcore\buildrun.py`) round it.
- **The spec in two files**: `SPEC.md` (229 promises, one voice), `SPEC-5.md` (the text the
  tests name).

**Not readable across**

- A source, layout or surface file with `size WxH`, and a `.build.fkb`, are refused.

**Checked**

- The whole suite: 3,671 tests, 8 failing, the same 8 that fail on 5.10.0 (`test_route_orders`
  2, `test_design` 2, `test_circuit_poles_order`, `test_width2`, `test_fluid_route`,
  `ribbon-bus` in `test_examples_docs`).
- The golden file is taken again. The 330 layouts of its 55 cases hold the same entity rows as
  5.10.0's; the area lines and the instance origins are the ones that changed.
