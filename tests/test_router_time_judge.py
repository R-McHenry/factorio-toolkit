"""Routing time: the judge's readings the router takes to keep a result (S2, F1) are made once
for one content (``fk.router.crossing.judge_net``).

The router reads the judge on a net to sort a standing route (``standing.plan``), to keep a grown
route or lay it again (``crossing._met``) and to keep a second laying for a busy lane
(``crossing._busy_again``). Where a net cannot be carried whole a reading costs seconds (the
story's last stage: 7 to 13 s a reading), and the same layout was read up to three times.
"""
import dataclasses
import unittest

from fk.router import crossing, timing
from tests._judgekit import asks, design, route, standing
from tests.test_router_wide_balancer import YELLOW, source


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


class Readings(unittest.TestCase):

    def setUp(self):
        self.d = design(source(4, 1))
        self.t = asks(self.d)
        self.r = route(self.d, standing(self.d), self.t, options=YELLOW)
        crossing._JUDGED.clear()
        timing.reset()

    def test_S2_a_layout_of_the_same_content_is_read_once(self):
        j1 = crossing.judge_net(self.d, self.r.layout, self.t, "plates")
        # a copy of the layout with the same entities (as ``retier`` gives when no tier changes)
        copy = self.r.layout.with_entities(add=list(self.r.layout.entities.values()))
        j2 = crossing.judge_net(self.d, copy, self.t, "plates")
        self.assertIs(j1, j2)
        n = timing.counts()
        self.assertEqual(n.get("judge readings made"), 1)
        self.assertEqual(n.get("judge readings reused"), 1)

    def test_S2_another_layout_net_or_force_is_read_again(self):
        from fk import force
        lay = self.r.layout
        j1 = crossing.judge_net(self.d, lay, self.t, "plates")
        k, e = next((k, e) for k, e in lay.entities.items() if e.name == "transport-belt")
        other = lay.with_entities(add=[dataclasses.replace(e, name="fast-transport-belt")])
        j2 = crossing.judge_net(self.d, other, self.t, "plates")
        self.assertIsNot(j1, j2)
        force.force("all")
        try:
            j3 = crossing.judge_net(self.d, lay, self.t, "plates")
        finally:
            force.force("none")
        self.assertIsNot(j1, j3)
        self.assertEqual(timing.counts().get("judge readings made"), 3)
        # the reading is the judge's own
        from fk.judge import calls
        plain = calls.judge_net(self.d, lay, self.t, "plates")
        self.assertEqual(plain.verdict, j1.verdict)
        self.assertEqual(plain.rows, j1.rows)


if __name__ == "__main__":
    unittest.main()
