# Pictures: a layout drawn by the game (on main 12-11, not yet in a release)

Branch `claude/pictures`. SPEC gains section 14 (V1 to V9) and the term **viewer**.

**What it does.** `fk picture LAYOUT` (`steps.picture` in a script) draws a layout as the game
draws it and writes a PNG or JPEG: every entity on its own cell, with recipes, filters, wires
and modules, in alt mode, on open ground or on the terrain file's ground. As a call it returns a
`Picture`: path, pixel size, the box of cells shown, the zoom.

- `LAYOUT` is a `.fkp` file or a game folder with a written layout (its composed surface, with
  the terrain its build read). `--box X0,Y0,X1,Y1` (cells, default the layout's and 2 round
  them), `--zoom N` (pixels a cell, default 64), `--terrain NAME`, `-o PATH`, `--stop`.
- Larger than the engine draws at once (8192 px a piece with anti-aliasing), a picture is drawn
  in pieces of whole cells and joined; the zoom is never lowered.
- A viewer that cannot start (no game, no PDB, no `frida` package) is reported in the result
  and nothing is written.

**The viewer** (`fkview/`, new) is a private Factorio client driven through `factorio.pdb` and
Frida: the game's own screenshot renderer, called the way `Scenario::savePreviewPicture` calls
it, and the console the way `InputActionHandler::writeToConsole` calls it. It shows no window,
never talks to Steam, keeps time paused, and empties its surface after each picture. It is
started on the first picture and kept running (`FK_VIEW_IDLE`, 600 s idle); a change to its
code starts a new one. fkcore stays stdlib-only; the viewer's process needs `frida` (and Pillow
for pieces). The code came from `C:\Users\Admin\zybo\factorio-design\fkrender`, where it was
built on 12-11.

**Measured** (RTX 3080 Ti laptop, Factorio 2.1.27): viewer start 15 to 60 s;
`corpus\bay-blubay` (4691 entities, 832 modules) at zoom 64, 11776x8576 px in 4 pieces, 14 s;
at zoom 16, 1.3 s. `tests\test_picture.py`: 7 tests, one a promise (V7 inside V1's), 3.3 s with
the viewer warm.

**12-11, later: what the ground and the nets hold.** V3: a terrain's trees, rocks and nests are
laid round the build (those where it builds are cleared); `read-terrain` records nests and worms
at their positions (`enemies_at`), so terrain files read before this show none. V4: every net's
belts are drawn full of its items, lane by lane as `net=A|B` says, and its pipes full of its
fluid (`--items none` draws them empty); the items come from the netlist or the source beside
the layout. Module requests go into their own slots (2.0's `insert_plan`). `bay-purbay`: 1862
carriers drawn full, 372 modules.
