"""Three bugs in turned designs (assessment-20261208/ISOTROPY-AUDIT.md rules 4, 5 and 6), fixed
through ``fkcore.frames``: one small test each.

- Rule 4: beacons under a turned module were dropped (their place needed a fragment before the
  nets were resolved, and the error was swallowed).
- Rule 5: ``expand._unturn`` was not the inverse of ``compose.turn`` for a frame that isn't
  square, at rot 1 and 3.
- Rule 6: a combinator (1x2, no direction) in a quarter-turned module had its centre turned but
  not its size, and the build stopped.
"""
import unittest

from fkcore import expand, fkp, lang
from fkcore.catalog import Catalog
from fkcore.compose import turn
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
                        cx, cy = x + 0.5, y + 0.5
                        tx, ty, _d = turn(cx, cy, None, rot, (w, h))
                        self.assertEqual(expand._unturn(tx, ty, (w, h), rot), (cx, cy),
                                         f"tile {x},{y} of {w}x{h} at rot {rot}")


class BeaconsTurnedTest(unittest.TestCase):
    SRC = """
kind Asm3   = Machine<entity=assembling-machine-3, modules=productivity-module-2>
kind Beacon = Entity<name=beacon, modules=speed-module-2>
module Cell {
  b = Beacon @(0, 0)
  u = Asm3<recipe=processing-unit> @(5, 0)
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
  d = Decider<if="A < 20", out="S=1"> @(2, 0)
}
m = Latch @(10, 10, rot ROT)
"""

    def test_a_combinator_turns_with_its_module(self):
        for rot in range(4):
            flat = flat_of(self.SRC.replace("ROT", str(rot)))
            lay, _notes = expand.expand_factory(flat, CAT)
            d = lay.entities["m/d/m0"]
            tiles = fkp.tiles_of(CAT, d)          # raises if centre and size disagree
            xs, ys = {t[0] for t in tiles}, {t[1] for t in tiles}
            self.assertEqual((len(xs), len(ys)), (2, 1) if rot % 2 else (1, 2), f"rot {rot}")


if __name__ == "__main__":
    unittest.main()
