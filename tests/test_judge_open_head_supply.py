"""An open belt end beside drivers that state what they give is no source (P1, A5, N6).

Two furnace lines give one plate net 32 a second between them, and it is asked for 27, each on one lane of its belt; the
first joins the trunk, the second's belt, by a stretch of yellow. The second line's own belt starts
at an open end nothing feeds. Read as a source without limit it filled the second lane to its brim
and made up for what the yellow stretch held back, so a starved line was judged complete (an iron
district's yellow twin: complete, and 85 of 100 plates in the game).
"""
import types
import unittest

from fk.judge import calls, flat
from tests import _judgekit as J
from tests import _pass18kit as K


def setUpModule():
    K.force_all()


def tearDownModule():
    K.force_clear()


def joined(tier, plates=27.0):
    """(net pl judged, its row in the ask table) with the first line joined on ``tier`` belts."""
    d, t = K.made(K.furnaces(cells=9, plates=plates)
                  .replace("copper-plate @(27, 40, s)", "copper-plate @(19, 40, s)"))
    rows = [f"a33 {tier}transport-belt 9,33 S net=pl"]
    rows += J.belts("x", 34, 9, 19, "E", "pl", tier + "transport-belt")
    rows += [f"y{y} express-transport-belt 19,{y} S net=pl" for y in range(33, 41)]
    judged = calls.judge(d, J.lay(J.standing(d), rows), t, catalog=J.cat())
    return next(n for n in judged.nets if n.net == "pl")


class OpenHeadSupply(unittest.TestCase):
    def test_P1_a_line_held_back_is_short_whatever_open_end_stands_beside_it(self):
        n = joined("")
        self.assertTrue(n.routed and n.connected)
        self.assertFalse(n.met)
        self.assertLess(n.got, 22.0)          # one yellow lane, 7.5, and the second line's own

    def test_P1_the_same_join_on_express_carries_both_lines(self):
        n = joined("express-")
        self.assertTrue(n.met, n)

    def test_P1_a_joined_nets_total_is_what_its_stated_drivers_give(self):
        """A mine strip's drills dig 23.5 a second, its furnaces could take 26.25."""
        def end(role, figure, **kw):
            return types.SimpleNamespace(role=role, figure=figure, intermittent=False, fluid=False,
                                         inner=True, edge=((0, 0), "n"), port="a.i", **kw)
        table = types.SimpleNamespace(net=lambda path: types.SimpleNamespace(total=30.0))
        parts = [types.SimpleNamespace(path="n")]
        ends = [end("driver", 23.5), end("driver", 0.0), end("consumer", 26.25)]
        self.assertEqual(flat._total(table, parts, ends), 23.5)
        # with no driver that states a figure the open end is all there is: unbounded, as before
        self.assertEqual(flat._total(table, parts, ends[1:]), 26.25)


if __name__ == "__main__":
    unittest.main()
