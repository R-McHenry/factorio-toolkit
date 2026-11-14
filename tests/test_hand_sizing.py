"""3.9.5, inserter throughput (Rory 11-14, ..\\assessment-20261114\\INSERTERS.md): a link's
inserters are counted with no stock read too, the count is part of a sealed unit's compile key
(a unit stored at one hand a link is laid again), and the ``hands`` step names every hand that
still carries less than its link needs as a ``too-thin`` check, long-handed ones included."""
import tempfile
import unittest
from unittest import mock

from fkcore import avail, expand, hands, lang, route
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate

CAT = Catalog.load()

# two cable assemblers (2/s each) into one provider chest that asks for 4/s (rate=): two fast hands
CAB = """
module Cab size 20x14 {
  q  = Chest<requester, item=copper-plate, rate=2> @(1, 6)
  a1 = Assembler<recipe=copper-cable> @(7, 2)
  a2 = Assembler<recipe=copper-cable> @(7, 9)
  b  = Chest<provider, rate=4> @(18, 6)
  net cu: q -> a1, a2
  net k: a1, a2 -> b
}
h = Cab @(2, 2)
"""


def placed(text):
    f = lang.parse(text, "t.fk")
    flat = elaborate(f, dict(f.modules), CAT, "t")
    return flat, expand.expand_factory(flat, CAT)[0]


def hands_of(lay, net):
    return sorted(k for k, e in lay.entities.items()
                  if "inserter" in e.name and e.owner == "~" + net)


def compile_line(r):
    return next(ln for ln in r.lines if ln.startswith("compile"))


class _Fresh(unittest.TestCase):
    def setUp(self):
        # nothing read: a stock snapshot another test installed would size in its rungs
        saved = avail._snapshot
        avail._snapshot = avail.Snapshot()
        self.addCleanup(setattr, avail, "_snapshot", saved)


class SizingTest(_Fresh):
    def test_nothing_read_counts_in_the_fast_inserter(self):
        flat, lay = placed(CAB)
        r = route.route_layout(flat, lay, CAT)
        self.assertEqual(r.failed, {})
        self.assertEqual(route._TAPS.get(("h/k", "h/b/c0")), 2)
        self.assertGreaterEqual(len(hands_of(r.layout, "h/k")), 4)   # 1+ out of each, 2 in

    def test_a_unit_stored_at_one_hand_a_link_is_laid_again(self):
        flat, lay = placed(CAB)
        with tempfile.TemporaryDirectory() as store:
            with mock.patch.object(route, "TAPS_MAX", 1):        # what every build did before
                old = route.route_layout(flat, lay, CAT, store=store)
            self.assertEqual(old.failed, {})
            new = route.route_layout(flat, lay, CAT, store=store)
            self.assertEqual(new.failed, {})
            self.assertNotIn("1 from the compiled store", compile_line(new))
            self.assertGreater(len(hands_of(new.layout, "h/k")), len(hands_of(old.layout, "h/k")))
            again = route.route_layout(flat, lay, CAT, store=store)
            self.assertIn("1 from the compiled store", compile_line(again))
            self.assertEqual(hands_of(again.layout, "h/k"), hands_of(new.layout, "h/k"))

    def test_a_unit_with_one_hand_a_link_keys_as_before(self):
        # no link above one hand: no sizing part, so a stored unit's key does not move
        flat, lay = placed(CAB.replace("rate=2", "rate=0.5").replace(", rate=4", "").replace(
            "a2 = Assembler<recipe=copper-cable> @(7, 9)\n", "").replace("a1, a2", "a1"))
        seen = []
        real = route.unit_parts

        def spy(*a, **k):
            parts = real(*a, **k)
            seen.append([n for n, _v in parts or ()])
            return parts
        with mock.patch.object(route, "unit_parts", spy):
            route.route_layout(flat, lay, CAT)
        self.assertTrue(seen)
        self.assertTrue(all("sizing" not in names for names in seen), seen)


class BulkTest(_Fresh):
    """3.9.6 (Rory 11-14): more than three hands a link, and the bulk inserter where it pays."""

    def test_a_link_takes_more_than_three_hands(self):
        # lay16's grove cable->circuit link, 9.61/s: four fast hands (2.5/s each), where three
        # was the cap; past six it is the cap and too-thin says the rest
        flat, lay = placed(CAB)
        route.route_layout(flat, lay, CAT)
        self.assertEqual(route._HAND, 2.5)
        self.assertEqual(route.TAPS_MAX, 6)
        self.assertEqual(route._link_k("x", need=9.61), 4)
        self.assertEqual(route._link_k("x", need=40.0), 6)

    def test_a_bulk_hand_of_one_counts_in_the_fast_inserter(self):
        # at a bulk hand of 1 a bulk inserter moves what a fast one does: no reason to lay it
        route._HAND_SIZE = (1, 1)
        self.assertEqual(route._sizing_hand(CAT), "fast-inserter")

    def test_the_bulk_inserter_counts_where_the_force_gives_it_a_bigger_hand(self):
        flat, lay = placed(CAB.replace("rate=2", "rate=9"))
        route.route_layout(flat, lay, CAT, hand_size=(3, 4))
        # fast at hand 3: 7.5/s; bulk at bulk hand 4: 10/s, so 9/s is one bulk hand
        self.assertEqual(route._HAND, 10.0)
        self.assertNotIn(("h/cu", "h/q/c0"), route._TAPS)
        self.assertEqual(route._HAND_SIZE, (1, 1))          # put back after the route

    def test_hands_takes_bulk_only_where_it_is_faster(self):
        self.assertEqual(hands.choose(5.0, False, hands.HANDS, 1, 1, CAT)[0], "fast-inserter")
        self.assertEqual(hands.choose(5.0, False, hands.HANDS, 1, 4, CAT)[0], "bulk-inserter")
        self.assertEqual(hands.choose(2.0, False, hands.HANDS, 1, 4, CAT)[0], "fast-inserter")


class MallTest(_Fresh):
    def test_a_malls_links_keep_one_hand(self):
        # Rory's compact mall (2026-10-21): one inserter on every link between makers. Its makers
        # feed only the mall chest (no rate=, several products), so nothing in it is sized
        import os
        from fkcore.elaborate import elaborate_file
        path = os.path.join(os.path.dirname(__file__), "..", "agent", "docs", "examples",
                            "compact-mall.fk")
        flat = elaborate_file(path, CAT)
        mall = route._mall_makers(flat, CAT)
        lay = expand.expand_factory(flat, CAT)[0]
        route.route_layout(flat, lay, CAT)
        self.assertGreater(len(mall), 20)
        self.assertEqual({k: n for k, n in route._TAPS.items() if k[1] in mall}, {})

    def test_a_line_into_a_chest_of_one_item_is_no_mall(self):
        flat, _lay = placed(CAB)
        self.assertEqual(route._mall_makers(flat, CAT), set())


class ThinCheckTest(_Fresh):
    def test_a_hand_short_at_the_top_rung_is_a_too_thin_check(self):
        flat, lay = placed(CAB)
        with mock.patch.object(route, "TAPS_MAX", 1):
            r = route.route_layout(flat, lay, CAT, hand="inserter")
        cks = []
        _new, lines, _changed = hands.assign(r.layout, flat, CAT, allow=("inserter",),
                                             checks=cks, where="t")
        thin = [c for c in cks if c.code == "too-thin"]
        self.assertTrue(thin, lines)
        self.assertTrue(any(c.where == "t net h/k" for c in thin), thin)
        self.assertTrue(all("required where its inserter carries 0.86/s" in c.msg for c in thin))

    def test_no_check_where_the_hands_carry_the_link(self):
        flat, lay = placed(CAB)
        r = route.route_layout(flat, lay, CAT)
        cks = []
        hands.assign(r.layout, flat, CAT, checks=cks, where="t")
        self.assertEqual([c for c in cks if c.where == "t net h/k"], [])

    def test_a_long_handed_hand_is_judged(self):
        lay = mock.MagicMock()
        e = mock.MagicMock()
        e.attrs, e.owner = {"net": "n"}, "~n"
        lay.entities = {"~n/i0": e}
        (c,) = hands._thin_checks(lay, [("~n/i0", 3.0, 1.2, "long-handed-inserter")], "f")
        self.assertEqual((c.code, c.where), ("too-thin", "f net n"))
        self.assertIn("its long-handed-inserter carries 1.20/s (ratio 2.50)", c.msg)


if __name__ == "__main__":
    unittest.main()
