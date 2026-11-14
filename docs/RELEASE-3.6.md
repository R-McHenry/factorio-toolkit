# 3.6.0: footprints (2026-11-12)

Rory, 11-12: "the 1 bit signal over tiles of whether stuff is somewhere ... one exposed unified
format of this that player agents can work with, and easily look at images of some footprints of
select things in the base, as well as generate them and use them explicitly as boundaries or
allowed spaces when routing."

The plan and the inventory of every tile mask in the toolkit are in
`..\assessment-20261112\PLAN-FOOTPRINT.md`. That inventory counts:

- eight entity-footprint implementations;
- about a dozen masks fed to the router, the layout and the territory placer;
- three run or tile encodings on disk.

This is wave 1, on branch `claude/69-footprint`, tested by `tests/test_footprint.py` (16 tests,
which join the merge set). On the tree rebased onto 3.5.0, the merge set plus `test_paste` and
`test_footprint` ran 700 tests, all OK.

## The footprint

A footprint is a set of map tiles. In memory it is a `fkcore.frame.Frame`, which gains `|`, `&`,
`-`, `complement` and `shrink`. On disk it is `footprints\NAME.fp.json`:

- `runs`, as `[y, x0, x1]`, the encoding `out\frames.json` already uses;
- `art`, rows of `#`, when the box is at most 120 tiles each way;
- `made`, the expression that made it.

A hand-written file may instead hold `boxes`, `tiles`, `shape` or `art`.

One expression names a footprint everywhere one is taken.

- **Atoms:**
  - `net:`, `inst:` (with the carriers of the nets named inside it), `entity:`, `plot:`;
  - `frame:`, `hull:`, `claim:`, `territory:`;
  - `design`, `water`, `cliffs`, `blocked`, `standing`, `ore[:R]`, `patch:R#k`, `free`;
  - `live[:N]`;
  - `box:`, `tiles:`;
  - a saved name.
- **Operators:** `+`, `-` and `&`, each with spaces round it; `^N` grows an atom (`^-N` shrinks
  it), and brackets group.

An atom that matches nothing says so.

## `fk fp`

`fk fp EXPR [--and EXPR ...] [--area A] [--zoom N] [--image] [--over design|terrain|both|none]
[--save NAME] [--remake NAME]` prints:

- one line per footprint (tiles, box, pieces);
- the text picture: `#` `+` `.` for one footprint, digits and `*` for several;
- with `--image`, a PNG: each footprint in its own colour over the design in grey, and with
  `--over terrain`, over water, ore and cliffs. The first footprint named is painted on top.

The player wrapper runs it on the laptop, or on the host when an atom says `live`.

## Routing with one

The `route` line takes `--avoid FP`, `--within FP` and `--for NET,...`, and `fk route NET` passes
them through. Each footprint is mapped into the factory frame by its plot, and then:

- `route.route_layout(regions=...)` hands it to `route._region_ground`;
- a net's region joins its per-net `avoid`, which reaches the main pass, the group retry, the
  failure memo's ground key and the repair (plain nets and ribbons);
- `within` blocks the box minus the footprint and minus the net's ends grown by 2, with an 11-tile
  wall round it so no tunnel leaves it. A tunnel may still pass under a tile inside the box.

These don't take a region yet; all three are wave 2:

- nets inside sealed modules (their compile key does not hold one);
- fluid nets;
- `FK_NEGOTIATE`.

## Measured

- **fk-t6 (58,423 entities):**
  - `fk fp net:circuit_cu_ore1/*` takes 8.7 s, almost all of it composing the surface;
  - `frame:core --and hull:core --and net:core/* --image` takes 18 s, because `frame:` also
    elaborates the design;
  - the fen coal mine drawn with `--over both` shows the mine, its frame and its coal patch, each
    where the design has it.
- **A copy of redgreen:** `fk fp box:20,29,40,33 --save band`, then
  `fk route gear --avoid band --for gear`, moved the gear trunk round the band, and `--and band`
  shows no `*`.
