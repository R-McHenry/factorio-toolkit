"""An `any` net fed by belt ends loaded on both lanes is as many belts as its flow needs (N2, N3;
router pass 25, item 4).

The wide-net width of an `any` net reckoned one lane a belt, as for hands that drop on a belt's
far lane. A 45/s net driven by two belts already loaded on both lanes then asked for three fast
belts and failed: "net iron width 6 is 3 belts, and 2 drivers are placed". `any` keeps the belts
apart; a belt-end driver loaded on both lanes brings a whole belt. Only the one-lane drivers'
share is reckoned a lane a belt (``crossing._whole_belt_share``).
"""
import unittest

from fk.router import Effort, Options
from fk.router.options import Scoped
from fk.router.result import FAILED
from tests._judgekit import asks, design, judge, route, standing


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


FAST = Options(effort=Scoped(Effort(lanes=True, ground=True, width=True,
                                    tier=("fast-transport-belt",))))


def source(reach):
    return f"""
box (0, 0) (30, 24)
port a: in iron-plate @(6, 24, s) rate=22.5/s
port b: in iron-plate @(14, 24, s) rate=22.5/s
port x: out iron-plate @(10, 0, n) rate=22.5/s
port y: out iron-plate @(20, 0, n) rate=22.5/s
net iron{reach}: a, b -> x, y
"""


class AnyFromBeltEnds(unittest.TestCase):

    def test_N2_N3_two_full_belts_make_two_belts_not_three(self):
        d = design(source(" any"))
        t = asks(d)
        r = route(d, standing(d), t, options=FAST)
        rec = {x.net: x for x in r.routes}["iron"]
        self.assertNotEqual(rec.state, FAILED, rec.reason)
        self.assertNotIn("3 belts", rec.reason or "")
        j = judge(d, r.layout, t)
        self.assertTrue(j.verdict.complete, [f.msg for f in j.findings])

    def test_N2_the_share_of_whole_belt_drivers(self):
        from fk.router import crossing
        self.assertTrue(hasattr(crossing, "_whole_belt_share"))

        class C:
            def __init__(self, role, figure, edge, lane=None, machine=None):
                self.role, self.figure, self.edge, self.lane = role, figure, edge, lane
                self.machine = machine

        class G:
            fluid = False
            conns = ()

        a = C(crossing.DRIVER, 20.0, ((0, 0), "s"))
        b = C(crossing.DRIVER, 10.0, ((1, 0), "s"), lane="L")
        h = C(crossing.DRIVER, 10.0, None)
        ends = [(a, "a", ("iron-plate",)), (b, "b", ("iron-plate",)), (h, "h", ("iron-plate",))]
        share = crossing._whole_belt_share(G(), ends, {id(a), id(b)}, None, None)
        # a: an edge belt end on both lanes; b: on one lane; h: a hand
        self.assertAlmostEqual(share, 0.5)


if __name__ == "__main__":
    unittest.main()
