# 5.8.0: the power cover keeps nothing of an earlier build (2026-12-12)

SPEC part 16, Q3 for poles; and a fix to 5.7.0.

**Changed, and what to write**

- **`cover power` lays its poles from this build's layout alone** (Q3), the same poles for the
  same layout. The committed poles are no longer pinned. A second build of an unchanged design
  now writes what a fresh build writes (the golden `shape` example's second build had one pole
  more than its fresh one; now they agree, as SPEC U1 asks). A pole that should stay is a `Pole`
  the design places: it stands, powers and joins.
- **`cover power --fresh` is gone**: an error saying so. Every build lays fresh.
- Poles join by straight-line distance within the lesser wire reach (Q6), as before.

**Fixed**

- 5.7.0: `cover robots` dropped the `robots` cover record when it laid no roboport, even where a
  merged factory still held roboports under that owner, and the layout writer refused the result
  (`owner robots is not an inst or cover line`). The record now goes only when nothing of it is
  left.
- 5.7.0 shipped `tests\test_ports`' elaboration baseline without `games\plant\plant.fk`'s new
  `Roboport`; the baseline now has it and the plant's two `Pole`s.

**Fixtures and docs**

- `games\plant\plant.fk` places its two poles (`Pole @(4, 4)`, `Pole @(9, 9)`), as it placed its
  roboport in 5.7.0: the plant keeps Rory's arrangement by saying so, not by a pin.
- `tests\test_router_keep`'s standing-poles test and `tests\test_build`'s kept-poles test pinned
  the old behaviour and are gone; `tests\test_power_cover.py` holds Q3 for poles.
- TOOLKIT.md, STEP-DATA.md, the step's help; EXAMPLES.md's quoted counts (shape, red-chain); the
  golden snapshot (layout files only).

**Not yet built from part 16**

- Q1/Q2: a cover written as its own layout for the script to paste.
- `cover beacons`.
- Q11: the cover checks on a layout as it stands.
