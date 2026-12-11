"""The judge fails a route that lays two carriers on one tile (5.0 overlap, item 2).

``route._judge`` read only ``connect``, which reports a gap and never an overlap: redgreen's
``iron`` laid a splitter and an underground entrance on one tile and was failed only because a
branch hung off the hidden entrance. An overlap among this run's carriers is now a judged
failure of its own."""
import unittest

from fkcore import centres, expand, route
from tests.test_stacks import CAT, LINE, flat_of


class JudgeSeesOverlaps(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.flat = flat_of(LINE)
        lay, _ = expand.expand_factory(cls.flat, CAT)
        cls.lay = route.route_layout(cls.flat, centres.enter(lay, CAT), CAT).layout
        cls.js = {"fe": route.NetJob("fe"), "line/0/f": route.NetJob("line/0/f")}

    def with_extra(self, key, like):
        e = self.lay.entities[like]
        extra = centres.Entity(key, "transport-belt", e.x, e.y, (e.dir + 4) % 16, dict(e.attrs))
        self.lay.entities[key] = extra
        return extra

    def test_a_clean_route_is_not_judged(self):
        self.assertEqual(route._judge(self.flat, self.lay, CAT, ["fe"], self.js), {})

    def test_a_route_over_itself_fails(self):
        self.with_extra("~fe/b99", "~fe/b0")
        try:
            out = route._judge(self.flat, self.lay, CAT, ["fe"], self.js)
        finally:
            del self.lay.entities["~fe/b99"]
        self.assertIn("fe", out)
        reason, tiles = out["fe"]
        self.assertIn("two carriers on one tile", reason)
        e = self.lay.entities["~fe/b0"]
        self.assertEqual(tiles, {(int(e.x), int(e.y))})

    def test_the_later_route_takes_the_blame(self):
        other = next(k for k in self.lay.entities if k.startswith("~line/0/f/"))
        self.with_extra("~fe/b99", other)
        try:
            out = route._judge(self.flat, self.lay, CAT, ["line/0/f", "fe"], self.js)
        finally:
            del self.lay.entities["~fe/b99"]
        self.assertIn("two carriers on one tile", out["fe"][0])
        self.assertNotIn("line/0/f", out)


if __name__ == "__main__":
    unittest.main()
