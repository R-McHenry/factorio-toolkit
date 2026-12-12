# no-size: every area is a box about its origin (no number yet: assigned at merge)

`size` is gone, and so are corners. Every area (a module's, a plot's, a Literal's, a factory's
frame) is a box or a shape about its thing's origin cell, which may stand anywhere inside or
outside it (SPEC G3, G8, G25). Nothing past the parser holds a corner, or a width and height in
place of a box. A design built at turns 0 to 3 lays four exact rotations of one layout (G26).

## What a design written with `size` writes instead

**The rewrite rule** (one line, for a run's own sources):

    size WxH  ->  box (0,0) (W-1,H-1)        in a .fk: module lines, instance lines, the file's top level

It keeps every layout where it was: `size WxH` meant cells 0 to W-1 and 0 to H-1 about the
origin, which is that box. In a `.surface` or `.fkp` file a plot or frame line takes the box with
commas and no brackets, and a plot's old `size` was its columns and rows **on the surface**, so a
quarter-turned plot swaps them:

    place F = M origin X,Y rot R size WxH  ->  place F = M origin X,Y rot R box 0,0 W-1,H-1   (R even)
                                           ->  place F = M origin X,Y rot R box 0,0 H-1,W-1   (R odd)
    size WxH  (a .fkp's frame line)        ->  box 0,0 W-1,H-1

Every old form is refused with the line to write, and nothing reads it any more:

- `.fk`: `t.fk:3: size 24x10 is gone: an area is a box, its first and last cells about the
  origin; write box (0,0) (23,9)`;
- `.surface`: `size 60x40 is gone: a plot's area is a box in the factory's own cells about
  its origin: write place ... box 0,0 59,39`;
- `.fkp`: `size 82x58 is gone: ... write box 0,0 81,57`. A run's stored layouts are
  written again by its next build; a committed `.fkp` takes the same one-line rewrite.
- `fk layout --plot WxH` is `--plot X0,Y0,X1,Y1`.

**A box need not start at the origin.** `module Line box (-16,-24) (11,11) { ... }` seals round
parts that lie behind the origin, `n = Line @(60, 60, rot 1)` turns the box about cell (60, 60),
and a pinned port names its own cell (`@(-16, -2, w)`). A plot can stand on its area from any
corner: `place base = base origin 80,80 rot 0 box -40,-40 39,39`.

## What changed meaning

- **A Literal with no `@` hint** stands with its file's cell (0, 0) on its parent's origin, as
  any unplaced instance does. Before, it stood with its box's first cell there. A Literal cut
  from a capture with `box="X0,Y0,..."` and no hint now writes `@(-X0, -Y0)` to stay put
  (`games\nauvis\plant.fk` took `@(34, 39)`).
- **A single machine's record** in a `.fkp` (`inst a Assembler ... origin X,Y`) is its origin
  cell, where its `@(x, y)` puts it. Before, it was the first cell of its footprint (one cell up
  and left for a 3x3). Entities did not move. A run's next build re-keys every single machine
  once (its record moved), and a unit holding one keys again in the compile store.
- **A root design's turned, non-square plot** takes the instance's box about its origin. Before,
  the plot covered the box's columns and rows on the surface, which agreed with the instance's
  frame only when the plot was unturned or square.
- **Compaction** (`fk compact --write`) keeps the module's origin and writes a smaller `box`;
  before, it moved the origin to the new frame's first cell and moved every member's hint.
- **A `shape`** is any polygon about the origin: vertices behind it are not `bad-shape`.
- Printed areas are first and last cells: `fk explain` says `box 0,0..19,15 (20x16, about its own
  origin)`, a check says `GearRib is box (0,0) (23,9)`, the place step's summary `box X0,Y0..X1,Y1`.

## In the core

- The elaborator keeps every hint as written (`hints["at"]`: origin and turn). Gone:
  `lang.cell_hint`, `hint_cell`, `expand.corner_hint`, `origin_hint`, `corner_transform`,
  `transform_hint`, `designer_hint`, `origin_hints`, the `by-corner` check, `elaborate._shifted`,
  `_shift_hint`, `_machine_hint`, `hints["box"]`, `hints["cell"]`, `hints["written"]`,
  `layout.hint_placement`, `territory.corner_hint`, `fkp.Plot.at_corner`, `.corner()`,
  `compose.frame_turn`, `turn_cell`, `unturn_cell`, `turn_box`, `turn_piece`, `plot_frame`,
  `plot_transform`, `terrain.frame_size`, `Frame.turn`, `unturn`, `from_size`.
- An instance's absolute placement is its hint composed with every enclosing module's
  (`expand._origin`), no frame needed. Module, instance, port, fragment, Literal, layout, plot and
  territory seed hold a `box` (x0, y0, x1, y1); a fragment's machine stands on its origin.
- A Stack's cells meet edge to edge by their boxes from the Stack's origin (no "each frame's
  origin is its own top-left").
- `territories.json` keeps each cell's placement (origin and turn) and its `box`; the hull file's
  `declared` keeps a `box`.
- **The placer kernels** (`fkroute.place`, `place_seeds`) keep their private form: an instance
  stepped by its turned area's first cell, a seed as columns and rows. It is crossed in one place
  each (`layout.kernel_spec` / `_from_kernel`, `territory._kernel_tspec` / `_from_kernel`), since
  the Rust loop and the Python loop must agree tie for tie and its search order is the step.
- The router's centre form (`fkcore\centres.py`) is unchanged in shape; its corner of an instance
  is now worked out from the instance's area for every turn.

## Turned designs (SPEC G26)

`tools/isotropy.py` builds a design at rot 0 to 3, turns each build back and compares it part by
part. Its `iron-box` case (exp10's iron line sealed by `box (-16,-24) (11,11)`) builds again: it
imported exp10's `cells.fk`, which that game folder no longer holds, and now builds beside the
library's (the same cells). `tests/test_isotropy.py` runs four cases in the suite (sealed-4, a
Stack, a design in negative cells, iron-box): entities, boxes, frames, ports, judge, rates and
every check line but the cover's are the same at every turn, routes the same or of equal cost.

Not the same yet:

- **The cover:** poles and roboports break ties north, then west, in the layout's coordinates,
  so a turned design gets a valid cover that is not the same cover turned (sealed-4: 6 poles at
  rot 0, 7, 7 and 9 at rot 1 to 3). An expected failure in `tests/test_isotropy.py`.
- **Two designs' routes** of the 31 in `--suite`: `library-lines` at rot 3 and `red-chain`.

## Stored layouts

On the 55 golden cases (165 builds, 330 `.fkp` files, `tests\golden\steps.json` taken again):
every file keeps every entity line; what differs is the frame line (`box` for `size`), the plot
lines and single machines' and unhinted Literals' `inst` records, and no verdict or exit code
changed. The committed layouts of `games\lab-fluids` and `games\nauvis\plant.fkp` were written
again by their flows with the same differences. The corpus's 32 admitted layouts changed in their
frame line only; their admissions were re-stamped with the new file hash (the entities the oracle
passed are the same).

## The world's cells are the map's

The template's world was a 2000x2000 file counted from its corner and placed at map -1000,-1000,
the only way `size` could centre it, so a map tile x,y was `world.fk`'s x+1000, y+1000. With a box
it stands on map 0,0: `world = World @(0, 0) box (-1000,-1000) (999,999)` (`kickoff\template\game\nauvis.fk`),
and `world.fk` writes map cells (`plant @(-34, -39)`, `kit @(0, 0)`; the Sea Block template's
too). `world.fkp` built again: the same 50 entities, each 1000 less in x and y; its plant
Literals' `inst` origins, stale since they gained `@(34, 39)`, now read 0,0. A plan pastes the
world `@0,0` (`plan-v1.md`, `tools\rehearse_plan.py`); `core-v1.md` and `lead-v1.md` say the
file's cells are the map's. `fk inspect`'s far-area hint (5.5.3, there only for the offset) is
gone with its test. The tests, tools and the EXAMPLES chapter that put factories beside the kit
at 10xx moved by the same 1000. Runs started before keep their own world files: a run's world.fk
counted from its corner builds as it did once its nauvis.fk line reads
`World @(-1000, -1000) box (0,0) (1999,1999)` (the `size` rewrite above). The two
frozen live captures (`tests\golden\live-*`) and the history notes keep their numbers.
