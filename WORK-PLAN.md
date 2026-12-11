# Work plan

The goal is a settled release of the toolkit, finished to `SPEC.md`. This plan is coarse: it marks what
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
   - The planner, kickoff, prompts, docs and paper games are outside the release. Nothing is
     deleted: they stay where they are, to be mined later for game facts and process wisdom.
     They are not kept working, and they set no requirement on any step.

## Keep or throw

The marks: **keep**; **keep the thing** (its use changes); **keep the use** (the thing is
rewritten); **reference** (read, not built on); **throw**.

### Zone 1

| What | Mark | Note |
|---|---|---|
| `fkcore\cells.py`, `fkcore\transform.py` | keep | The geometry basis. Step 2 tightens it before anything is built on it. |
| `fkcore\frames.py` | throw | Its six callers move to `transform.py`. |
| `fkcore\fkp.py`: the entity record and the `.fkp` text | keep the use | Keys, canonical form and invariants stay. An entity is an origin cell and a direction, in a stated node. Extents and plot boxes become closed boxes. |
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
| `fkcore\sim.py`, `simview.py`, `explore.py`, `stage.py`, `stagecut.py`, `runstats.py`, `commons.py`, `gateway.py`, `kickoff_setup.py`; `agent\prompts`, `agent\docs\*.md`, `kickoff\`, `games\`, `scenario\fk-play` | outside the release; left in place for later mining |
| `agent\docs\examples` | keep: builds and tests read these designs |
| `docs\RELEASE-*.md`, `docs\notes-*.md` | untouched; history |
| `shelf\` and `..\shelf\`: earlier specs, readmes and design notes | reference |

## Order

An order of development: what is converted first so that later work has ground to stand on. A
step is not a checkpoint. Steps 2 to 7 are one change and run as one stretch on a branch:
commits are frequent, the tests run are the ones near the work, and the full suite and the
rebuild of stored data happen once, when the geometry is all on cells. `main` takes the stretch
whole.

1. **The ground.** The spec is committed. The pieces of prose that name a spec agree with it.
2. **The basis tightened.** `transform.py` and `cells.py` refuse what has no meaning, before
   any caller is moved onto them.
   - A cell plus a cell is an error; a cell plus a step is the one addition.
   - Every cell-bearing value checks for whole numbers: `Step`, `Edge`, `Box`, `Piece`, `Dir`
     and `Cells` as `Cell` does now. A fraction is an error, never a truncation.
   - A geometric value always has a node. Parsed source holds plain placements until
     elaboration binds them.
   - The numbers are read by naming the node the caller expects, `value.xy(node)`. The
     components are private and a value does not unpack or index.
   - A node's placement changes only through `place()`, which drops the cached transforms.
   - `cells.area()` returns a closed box and takes whole numbers only.
   - `tests\test_cell_coords.py` gains one test per mistake above, each showing the error.
   - One entity record and one nested placement run through the tightened basis, with an
     even-sided, non-square machine and a port on its edge. Allocation and run time are
     measured against a real build before the sweep.
3. **The entity record.** An entity is an origin cell and a direction, in memory and in the
   `.fkp` text. This is one sweep, not a layer beside the old record: every reader changes with
   it.
   - Each record states the node its cells are in. A key's owner (a net, a cover) is
     attribution, not a coordinate system: entity cells are in the layout's root node, and a
     module's port is in the module's node.
   - The `.fkp` text stays plain numbers. Reading binds them to the layout's nodes; writing
     reads them out by node.
   - Half-open boxes go: `Layout.extent`, `Plot.box` and every reader of them hold closed boxes.
4. **The two boundaries.** The game boundary through `cells.py`. The router's conversion layer,
   where a layout enters and leaves the route step; inside it the router keeps its own plain
   tuples.
   - The game boundary has two conversions with two names: the tile under a point
     (`cell_of`), and an entity's origin from its centre, size and direction (`origin_of`).
   - Both boundaries are tested by round trip on odd and even footprints, turned even-sided
     entities and positions below zero.
5. **Placement onto `transform.py`.** `frames.py` goes. Tests cover a deeply nested instance, a
   conversion between siblings, a step under a translation, a port edge, and a move of an
   ancestor.
6. **Zone 2, an area at a time.** Each area's half-cell arithmetic is replaced by calls to the
   basis. An area is done when its own tests pass and the source scan is clean on its files.
   The scan is a tool over the list of converted files: it flags `0.5`, `floor`, `round`,
   direct reads of a value's components and position arithmetic outside the basis, and a
   planted bad snippet proves it sees each. The list grows with each area.
7. **Stored layouts built again**: the corpus, the examples, the tests' fixtures. The isotropy
   suite passes at every rotation, and `tools\isotropy.py` does its own undo arithmetic
   through the basis.
8. **One judge.**
9. **Commands as functions**, and the flat flow retired.
10. **The spec's words in the language**: connection, the tolerances in one configuration place,
    ends found and reported.
11. **The corpus measured** in the oracle. The router is finished when it passes (C1).

Steps 2 to 7 are the geometry change. Steps 8 to 11 do not depend on each other.

Four kinds of evidence check the geometry, and where they disagree says where the fault is:
the basis's own mistake tests, the numeric tests, whole-build isotropy, and a readback from
the game. Local tests passing with a build that is not isotropic points at a caller; isotropy
passing with wrong centres in the game points at the game boundary. Fixtures are asymmetric:
a one-cell or square piece hides a wrong rule.

## Known going in

- `main` at 5.2.1 has 14 failing test modules of 288 (`STATE.md` lists them and their causes).
  Three of the nine that came with 5.2.1 are router faults from carry inserters being on by
  default.
- The record sweep is wider than one conversion layer: the catalog's footprint functions take
  centres, ten other records carry centres, `Inst` and `Plot` are placed by a corner, and the
  router calls back into shared code with centre entities (`STATE.md` has the inventory).
- Two branches hold work written before cells: `claude/no-silent-defaults-2` and
  `claude/iso-s5`. Each is folded into the step it belongs to, or dropped.
- `tests\test_contract.py` reads a gap table the spec no longer has.
- The spec does not yet cover power, robots, circuits, templates, placement or terrain.
- The `.fk` language's grammar is written down only in `shelf\CORE.md` and `agent\docs\LANGUAGE.md`.
- `tools\spec_status.py` stops reading promises at part 13, so the L, I, W and F promises are
  not counted.
- Immutable node trees, for holding several candidate layouts at once, are not planned; step 2's
  measurements say whether they are worth their cost.
