# 5.2.0: cells (2026-12-10)

The source is written in cells (`assessment-20261209/ORIGIN-SPEC.md`): whole numbers, x east and
y south, cell (x, y) the game's tile (x, y). A design written for 5.1.2 lays differently on this
release and nothing detects it: there is no migrate command. The table below is what a design's
own sources need.

## What a source says now

| written | 5.1.2 | 5.2.0 |
|---|---|---|
| `@(x, y, rot r)` on a module, row, Stack, Bus or Literal | its origin, a grid corner; turns about that corner | its origin cell; turns about the middle of that cell, which stays put |
| `@(x, y, rot r)` on a single machine | the top-left corner of its footprint facing north | the cell its centre rounds down to when it faces north (a 3x3: its middle tile; a 2x2: the bottom-right of its four; a 1x2 pump: its lower tile); it turns about that cell like everything else, so an even-sided machine moves over by a tile when turned |
| a hint with `.5` | read | a syntax error: a placement is a cell |
| `module M box (x0,y0) (x1,y1)` | corners, x1 and y1 outside | its first and last cells, both in the box |
| `module M shape (x,y) ...` | grid corners; a tile is in when its centre is inside | cells; a cell is in when its centre is on or inside the polygon through the cells' centres |
| a pinned port | `@w4`, `@w4L`: side and tile along it | `@(0, 4, w)`, `@(0, 4, wL)`: the cell and the side of it the port opens on; a cell not on that side of the declared frame is a syntax error |
| an unpinned port | `@w`, `@wL` | the same |
| an area: `--area`, a positional area, `--frame`, `--park`, `--copy-ore`, `--render`, `--from AREA`, `box:` in a footprint expression, `boxes` in a footprint file, `Literal<box="...">`, a playback script's `remove` and `decon` | `X0,Y0,X1,Y1`, X1 and Y1 outside | `X0,Y0,X1,Y1`, its first and last cells: `0,0,9,9` is ten cells each way |
| a printed area, and the area in a suggested command | X1 and Y1 outside | first and last cells |

`size WxH`, a Bus's `load=s1, tap=n9`, lane letters (left and right looking along the flow) and
everything about nets read as before.

## Rewriting a 5.1.2 design so it lays what it laid

`turn(x, y, r)` is r quarter turns clockwise: (x, y) -> (-y, x).

- A module, row, Stack, Bus or Literal hint: subtract (0,0), (1,0), (1,1), (0,1) from (x, y) at
  rot 0, 1, 2, 3.
- A single machine of w x h facing north: the same, then subtract `turn(-(w//2), -(h//2), rot)`.
  At rot 0 that adds (w//2, h//2): an assembler `@(4, 4)` becomes `@(5, 5)`, a chest stays, a
  1x2 decider `@(0, 0)` becomes `@(0, 1)`.
- `box (x0,y0) (x1,y1)`: x1 and y1 less one.
- `shape`: each edge moved onto the centres of the cells it bounds. A rectangle's far corners
  lose one; a 1:1 diagonal keeps its slope: `(0,0) (24,0) (24,12) (16,20) (8,20) (0,12)` becomes
  `(0,0) (23,0) (23,11) (15,19) (8,19) (0,11)`.
- A pinned port on a `size WxH` module: `@nK` is `@(K, 0, n)`, `@sK` is `@(K, H-1, s)`, `@wK` is
  `@(0, K, w)`, `@eK` is `@(W-1, K, e)`; on a `box`, add its first cell; on a `shape`, the
  outermost cell of that column or row.
- An area: X1 and Y1 less one.

A design written before 5.1 is brought to 5.1.2 first, with that release's `fk migrate-frames`;
this release has neither it nor `fk migrate-origins`.

## What did not change

- The `.fkp` text, the surface file's `claim` lines, seeds and a Literal file's entity lines hold
  what they held on 5.1.2 (entity centres, tile boxes with the far side outside).
- The layout in memory, the judge, the cover and the router.
- Rails are outside this change and a turned rail Literal may break.

## Measured

- **Unit tests:** 287 modules, 282 pass. The five that fail, fail on main `c59f0f6` the same way:
  test_design's routing library, test_flow's redgreen check list, test_build_speed_2126's
  `_ladder`, and test_circuit_poles_order and test_wire_ports, which do not import.
- **Against a game** (the laptop's headless server, `tools/laptop_server.py`):
  - `cells` (new): a chest, a pump, a stone furnace and an assembler, alone and inside a module,
    each at every rot, 32 machines. Each stands on the cells the spec gives, read from the game's
    own bounding boxes, and each pump faces as its rot says.
  - `own`, `turned` and `wireports` pass, the last a sealed module with a pinned wire port that
    robots build.
- **Isotropy suite** (`tools/isotropy.py --suite`): all 30 designs give the line they give on
  main `c59f0f6`, part for part. The single machines, the Literal, bus4, red and mall-loop pass
  at every rot; the rest differ only where they differ on main (cover, hulls and equal-cost
  routes). The five iron designs read exp10's game folder, here a copy rewritten to cells
  (`FK_ISO_EXP10` names the folder).
- **A 5.0.28 game folder rewritten** (a copy of exp10's, 15 files): 5.1.2's `fk migrate-frames`
  first (6 hints), then 106 hints, 108 pinned ports and 3 Literal boxes by the rules above. 131
  designs lay the same 1,507 entities on main before and on this release after: each file as it
  stands, and each of its modules alone at every rot.
