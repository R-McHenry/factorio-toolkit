"""Three bugs in turned designs (assessment-20261208/ISOTROPY-AUDIT.md rules 4, 5 and 6): one
small test each.

- Rule 4: beacons under a turned module were dropped (their place needed a fragment before the
  nets were resolved, and the error was swallowed).
- Rule 5: reading a placed centre back into an instance's own cells (``expand._own2``) was not
  the inverse of its placement for a frame that isn't square, at rot 1 and 3.
- Rule 6: a combinator (1x2, no direction) in a quarter-turned module had its centre turned but
  not its size, and the build stopped.
"""
import unittest

from fkcore import compose, expand, lang
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate

CAT = Catalog.load()


def flat_of(src):
    f = lang.parse(src, "<t>")
    return elaborate(f, dict(f.modules), CAT)


class UnturnTest(unittest.TestCase):
    def test_unturn_is_the_inverse_of_turn(self):
        for w, h in ((1, 2), (2, 3), (3, 5)):
            for rot in range(4):
                for x in range(w):
                    for y in range(h):
                        # the cell's middle in doubled integers (cells.centre2), where the
                        # placement puts the cell
                        at = expand.corner_transform((7, -3, rot), (w, h))
                        tx, ty = at.cell(x, y)
                        self.assertEqual(expand._own2(at, 2 * tx + 1, 2 * ty + 1),
                                         (2 * x + 1, 2 * y + 1),
                                         f"cell {x},{y} of {w}x{h} at rot {rot}")
                        self.assertEqual(compose.unturn_cell(
                            *compose.turn_cell(x, y, rot, (w, h)), rot, (w, h)), (x, y))


class BeaconsTurnedTest(unittest.TestCase):
    SRC = """
kind Asm3   = Machine<entity=assembling-machine-3, modules=productivity-module-2>
kind Beacon = Entity<name=beacon, modules=speed-module-2>
module Cell {
  b = Beacon @(1, 1)
  u = Asm3<recipe=processing-unit> @(6, 1)
}
c = Cell @(20, 20, rot ROT)
"""

    def test_a_turned_module_keeps_its_beacons(self):
        got = {rot: flat_of(self.SRC.replace("ROT", str(rot))).beacons for rot in range(4)}
        self.assertEqual(got[0]["c/u/m0"][:2], (1, 0.9))
        for rot in (1, 2, 3):
            self.assertEqual(got[rot], got[0], f"rot {rot}")


class CombinatorTurnedTest(unittest.TestCase):
    SRC = """
module Latch {
  k = Constant<signals="signal-A=1"> @(0, 0)
  d = Decider<if="A < 20", out="S=1"> @(2, 1)
}
m = Latch @(10, 10, rot ROT)
"""

    def test_a_combinator_turns_with_its_module(self):
        for rot in range(4):
            flat = flat_of(self.SRC.replace("ROT", str(rot)))
            lay, _notes = expand.expand_factory(flat, CAT)
            d = lay.entities["m/d/m0"]
            tiles = lay.cells(CAT, d)             # turned with its module, 1x2 or 2x1
            xs, ys = {t[0] for t in tiles}, {t[1] for t in tiles}
            self.assertEqual((len(xs), len(ys)), (2, 1) if rot % 2 else (1, 2), f"rot {rot}")


if __name__ == "__main__":
    unittest.main()
