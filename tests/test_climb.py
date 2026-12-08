"""SPEC P2, B9, B13: the ladder past rung 1 as a library script (``fkcore.climb``). A unit the
default build leaves short is judged, a rung is tried on a copy, and the try is kept only when
fewer of the unit's nets are short; nothing outside the unit's own nets changes."""
import unittest

from fkcore import climb, steps
from tests.test_route_calls import CAT, placed


class ClimbTest(unittest.TestCase):
    def test_a_short_unit_climbs_to_red_belts_and_nothing_else_moves(self):
        flat, lay = placed("belt-switch")
        table = steps.asks(flat, CAT)
        laid = steps.route(flat, lay, CAT, asks=table).layout
        laid = steps.tier({"t": laid}, {"t": flat}, CAT, allow=("yellow",),
                          tables={"t": table}).layouts["t"]
        unit = "bay/c1/fea/0"
        c = climb.climb(flat, laid, CAT, unit, table=table)
        self.assertEqual((c.before, c.after), (["bay/c1/fea/0/o", "bay/c1/fea/0/p"], []))
        self.assertEqual(c.lines, ["climb     bay/c1/fea/0: tier (yellow, red, blue): 2 short "
                                   "-> 0, taken"])
        own = {"~" + n for n in climb.unit_nets(flat, laid, unit)}
        moved = {k for k, e in c.layout.entities.items() if laid.entities.get(k) != e}
        self.assertTrue(moved)
        self.assertTrue(all(c.layout.entities[k].owner in own for k in moved), moved)
        self.assertEqual(set(c.layout.entities), set(laid.entities))


class ClimbStepTest(unittest.TestCase):
    """SPEC P2 (Rory 12-08: settings first, the climb a step the designer turns on): ``climb``
    is a build line. A build without it climbs nothing past rung 1; with it, the units the
    build's settings leave short get faster belts where fewer nets are then short."""

    def build(self, with_climb):
        import shutil
        from fkcore import script
        from tests.test_script import game

        d = game("belt-switch", "64x70")
        self.addCleanup(shutil.rmtree, d, True)

        def fn(b):
            b.read_surface("nauvis")
            b.read_terrain()
            b.elaborate()
            b.asks()
            b.place(keep="pinned")
            b.route(only="stale", hand="any")
            b.hands("minimize")
            b.tier("minimize", allow="yellow")
            if with_climb:
                b.climb()
            b.judge()
        code, ctx = script.run(fn, d, cat=CAT, echo=lambda _l: None, force=steps.Force())
        self.assertEqual(code, 0)
        return ctx

    def test_the_line_climbs_and_its_absence_climbs_nothing(self):
        plain, climbed = self.build(False), self.build(True)
        def short(v):
            return v.not_routed + v.design_bound + v.limited + v.unresolved
        self.assertLess(short(climbed.verdict), short(plain.verdict))
        self.assertTrue(any(e.name == "fast-transport-belt"
                            for lay in climbed.layouts.values() for e in lay.entities.values()))
        self.assertFalse(any(e.name == "fast-transport-belt"
                             for lay in plain.layouts.values() for e in lay.entities.values()))


if __name__ == "__main__":
    unittest.main()
