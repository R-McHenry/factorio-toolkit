# State

## The spec

- `SPEC.md` is the one spec (12-10).
- `WORK-PLAN.md` is the plan: the rework's boundary, keep or throw, and the order. No step of
  it has started.

## The toolkit

- **v5 main is 5.2.1** (tag `v5.2.1`, `d3bdb45`, 12-10): inserters are moves of the lane search,
  on by default (kernel 0.5.14), on 5.2.0's integer cells. What each release changed is in
  `docs\RELEASE-*.md`.
- **Against the spec:** layouts and the entity record hold half-cell game centres (the spec:
  cells only), `transform.py` has no callers and placement runs on `frames.py`, and
  `tests\test_contract.py` reads a gap table the spec no longer has.
- **Remotes:** `origin` is GitHub (`R-McHenry/factorio-toolkit`, public), which local `main`
  tracks, and `t7` is the mirror on zybo. `main` and the release tags are pushed to both.
- **Branches with work not on main:**
  - `claude/no-silent-defaults-2` (hands `--allow`, `route --ug any`, `fuel=` as the build's
    choice), written on 5.1.2, before cells;
  - `claude/iso-s5` (isotropy step 5), written on 5.1.2, before cells.
- **Red on 5.2.1** (one full run, 12-10: 274 of 288 test modules pass). Nine modules fail that
  5.2.0's release note did not list: `test_compact`, `test_compiled`, `test_contract` (the route
  step gained `hands_allow`), `test_examples_docs` (six examples' quoted lines), `test_fluid_route`,
  `test_route_orders`, `test_stats_graphs`, `test_steps_golden`, `test_width2`. None has been
  traced to the merge or to 5.2.0. The five known before:
  - `test_flow`: default redgreen has an extra `research-unknown`;
  - `test_design`: routing library pieces (mg/p lane mix);
  - `test_build_speed_2126`: `_ladder`;
  - `test_circuit_poles_order` and `test_wire_ports` do not import;
  - `tools\router_test_times.json` lists the deleted `test_route_ground`.
- **Two reported faults with no fix on main:** the hands step raises a hand past its net's
  `inserter only`; a lane pair that routes fresh fails when rebuilt over its kept layout.
- **Open questions for Rory:**
  - the lane-search rule `_ahead`, which bends a trunk round an unbounded provider chest;
  - the prose questions in the 12-09 audit (the "router issue is a hierarchy issue" box, the
    `# ladder:` line name, the non-default briefs).

## History

Earlier states are in the design repo, one folder up (`git log -p STATE.md` there).
