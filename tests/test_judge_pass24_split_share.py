"""Two nets on the two lanes of one belt are each graded on their own (A4, F1, J1; judge pass 24).

bay-redbay's science cells: iron plates ride the cell belt's left lane and copper plates its
right, two nets (``fe_in, cu_in: in iron-plate | copper-plate``): the iron net joins the iron
furnaces' takes with the gear maker's feed, the copper net the copper furnaces' takes with the
pack makers' feeds. When the lane pair was one net of two items, a route it could not carry whole
was shared first come over all its connections, so the gear makers' iron feeds, short at their
hands, left copper furnace takes "can carry 0/s". Each net now carries one item and is solved
alone, so the iron net's shortfall stays in the iron net.
"""
import unittest

from fk.asks import nominal

from tests import _pass24kit as K
from tests._judgekit import cat


def setUpModule():
    K.force_none()


def tearDownModule():
    K.force_clear()


class SplitShare(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        # round 4 (the corpus's last): round 1 places no route for the ore nets
        cls.d, cls.t, cls.r, cls.j = K.at_round(K.SCI, 4)
        cls.cu = {r.port: r for r in cls.j.rows if r.net == "cup"}
        cls.fe = {r.port: r for r in cls.j.rows if r.net == "fep"}
        cls.lines = {ln.split(":")[0]: ln for ln in cls.j.lines}
        cls.short = {f.where for f in cls.j.findings if f.code == "short"}

    def test_A4_F1_copper_takes_are_not_short_for_the_iron_feeds_shortfall(self):
        """A4, F1: every copper furnace take carries its figure together; none is short, and the
        copper net is met on its own."""
        takes = [p for p in self.cu if p.startswith("cu/") and p.endswith("f.take")]
        self.assertEqual(len(takes), 3)
        self.assertNotIn("s1/0/g.feed", self.cu)
        for p in takes:
            row = self.cu[p]
            self.assertTrue(row.met, p)
            self.assertAlmostEqual(row.together, row.asked, places=6)
            self.assertNotIn(p, self.short)
        self.assertIn("complete", self.lines["net cup"])

    def test_A4_iron_furnace_takes_are_met_on_their_own_test(self):
        """A4: an iron furnace take that waits for the gear feed's hand is not itself short."""
        for p in ("fea/0/f.take", "fea/1/f.take"):
            self.assertTrue(self.fe[p].met, p)
            self.assertNotIn(p, self.short)

    def test_A2_the_gear_feed_asks_its_full_speed_and_its_hand_is_short(self):
        """A2, P1: the gear maker's own need is the machine's full-speed iron (modules and
        beacons); its figure is the lesser of that and its net's supply, the iron net's alone
        (the copper on the other lane is another net). Its one bulk hand at research none carries
        2.712/s of it, a true shortfall."""
        row = self.fe["s1/0/g.feed"]
        ent = next(e for e in self.d.layout.entities.values()
                   if e.attr("recipe") == "iron-gear-wheel")
        need = -nominal.machine_rates(self.d.layout, ent, cat())["iron-plate"]
        ask = next(a for a in self.t.rows if a.port == "s1/0/g.feed")
        self.assertAlmostEqual(ask.own, need, places=6)
        self.assertLessEqual(row.asked, need + 1e-9)
        self.assertGreater(row.asked, 2.712 * 1.2)
        self.assertAlmostEqual(row.alone, 2.712, places=2)
        self.assertFalse(row.met)
        self.assertIn("s1/0/g.feed", self.short)
        self.assertFalse(self.j.verdict.complete)


if __name__ == "__main__":
    unittest.main()
