# Work plan

The goal is a settled release of the toolkit, finished to `SPEC.md`. There are no users: nothing
plays on the toolkit, and no design, run or player document has to keep working while it is
reworked. This plan is coarse: it marks what
is taken from the code as it stands and gives a loose order. The marks come from each module's
description, size and imports; a module's body is read before its mark is acted on.

## The boundary

The spec covers recent work only. The rework has three zones.

1. **Inside the rework.** The spec covers it: geometry, the layout record, nets, asks, the
   judge, the build script, the oracle and the corpus. This is the only zone where anything is
   redesigned or thrown.
2. **Geometry change only.** The spec is silent and the code is mature: power and robot
   coverage, circuits, templates and rows, placement, terrain, reading and pasting a live game.
   These keep their behaviour exactly. They stop holding half-cell positions and call the cells
   basis.
3. **Outside the rework.**
   - The router is kept as it is, behind a conversion layer.
   - Anything that holds no positions is left as it is.
   - The user side (planner, kickoff, player prompts and docs, paper games) is a throw for the
     release. Nothing is deleted: it stays where it is, to be mined later for game facts and
     process wisdom. It is not kept working, and it sets no requirement on any step.

## Keep or throw

The marks: **keep**; **keep the thing** (its use changes); **keep the use** (the thing is
rewritten); **reference** (read, not built on); **throw**.

### Zone 1

| What | Mark | Note |
|---|---|---|
| `fkcore\cells.py`, `fkcore\transform.py` | keep | The geometry basis. |
| `fkcore\frames.py` | throw | Its six callers move to `transform.py`. |
| `fkcore\fkp.py`: the entity record and the `.fkp` text | keep the use | Keys, canonical form and invariants stay. An entity is an origin cell and a direction. |
| `fkcore\codec.py`, `apply.py`, `paste.py`, `togame.py`, `link.py` | keep the thing | They are the game boundary. Positions cross it through `cells.py` and nowhere else. |
| `fkcore\steps.py`, `script.py`, `default_build.py`, `stepstore.py`, `background.py` | keep | The build script and its steps. |
| `fkcore\flow.py`, `fkcore\__main__.py` | keep the use | Command names stay. A command is a function that returns data; the flat flow goes. |
| `fkcore\lang.py`, `fkcore\elaborate.py` | keep | The words follow the spec: connection, intermittent, end. |
| `fkcore\rates.py`, `lanes.py`, `lanephys.py`, `throughput.py`, `connect.py`, `routed.py`, `flowcut.py` | keep the things | They become one judge. |
| `fkcore\oracle.py`, `scenario\fk-oracle` | keep | |
| `corpus\` | keep the designs | Layouts are built again in cells. |
| Tests that name a spec promise (44 modules) | keep the use | Each is checked against the spec's wording as its area is reached. |
| Tests of pieces zone 1 replaces | reference | |
| `tools\spec_status.py`, `isotropy.py`, `native_build.py`, `laptop_server.py`, the oracle and corpus tools | keep | |

### Zone 2

| What | Mark |
|---|---|
| `fkcore\expand.py`, `fragments.py`, `templates.py`, `size.py` | keep; geometry onto cells |
| `fkcore\cover.py`, `power.py`, `domains.py`, `robust.py`, `robots.py` | keep; geometry onto cells |
| `fkcore\circuits.py`, `wires.py` | keep; geometry onto cells |
| `fkcore\frame.py`, `hull.py`, `footprint.py`, `territory.py`, `layout.py`, `compact.py`, `placer.py` | keep; geometry onto cells |
| `fkcore\terrain.py`, `surface.py`, `compose.py`, `root.py`, `literal.py`, `hand.py` | keep; geometry onto cells |
| `fkcore\sense.py`, `look.py`, `vision.py`, `scene.py`, `probe.py`, `own.py`, `placements.py` | keep; geometry onto cells |
| Their tests | keep: they show the behaviour did not change |

### Zone 3

| What | Mark |
|---|---|
| The router: `route.py`, `lanesearch.py`, `steiner.py`, `unitroute.py`, `fluid_route.py`, `ribbons.py`, `lanejob.py`, `lanenative.py`, `native\fkroute`, the route stores | keep as is, behind one conversion layer |
| The user side: `fkcore\sim.py`, `simview.py`, `explore.py`, `stage.py`, `stagecut.py`, `runstats.py`, `commons.py`, `gateway.py`, `kickoff_setup.py`; `agent\prompts`, `agent\docs\*.md`, `kickoff\`, `games\`, `scenario\fk-play` | throw for the release; left in place for later mining |
| `agent\docs\examples` | keep: builds and tests read these designs |
| `docs\RELEASE-*.md`, `docs\notes-*.md` | untouched; history |
| `shelf\` and `..\shelf\`: earlier specs, readmes and design notes | reference |

## Order

Loose. Each step leaves `main` whole.

1. **The ground.** The spec is committed. The pieces of prose that name a spec agree with it.
2. **The entity record.** An entity is an origin cell and a direction, in memory and in the
   `.fkp` text. This is one sweep, not a layer beside the old record: every reader changes with
   it.
3. **The two boundaries.** The game boundary through `cells.py`. The router's conversion layer,
   where a layout enters and leaves the route step.
4. **Placement onto `transform.py`.** `frames.py` goes.
5. **Zone 2, an area at a time.** Each area's half-cell arithmetic is replaced by calls to the
   basis, with its own tests as the check.
6. **Stored layouts built again**: the corpus, the examples, the tests' fixtures. The isotropy
   suite passes at every rotation.
7. **One judge.**
8. **Commands as functions**, and the flat flow retired.
9. **The spec's words in the language**: connection, the tolerances in one configuration place,
   ends found and reported.
10. **The corpus measured** in the oracle. The router is finished when it passes (C1).

Steps 2 to 6 are the geometry change. Steps 7 to 10 do not depend on each other.

## Open before step 2

- `main` at 5.2.1 has 14 failing test modules of 288 (`STATE.md` lists them). Nine are new
  with 5.2.1 and are not traced.
- Two branches hold work written before cells: `claude/no-silent-defaults-2` and
  `claude/iso-s5`. Each is folded into the step it belongs to, or dropped.
- `tests\test_contract.py` reads a gap table the spec no longer has.
- The spec does not yet cover power, robots, circuits, templates, placement or terrain.
- The `.fk` language's grammar is written down only in `shelf\CORE.md` and the player docs.
- `tools\spec_status.py` stops reading promises at part 13, so the L, I, W and F promises are
  not counted.
