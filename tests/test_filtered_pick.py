"""A filtered pick off a mixed belt with no buffer (NOTES "Filtered pick off a mixed belt:
design (not built)"; N9, N10, N13, M34, F1, J1).

A stone furnace smelting iron takes, by hand, from a sushi belt of iron ore, copper ore and
coal: its connection takes iron ore and coal. The language and the asks already hold it (no
buffer, its row owed joining only, the plates it makes asked at its nominal rate). The router
and the judge do not yet: the hand is laid unfiltered, so the game's hand would put copper ore
into the furnace (``Catalog.hand_takes``), and the judge calls that complete. Those two are
marked.
"""
import os
import tempfile
import unittest

from fk.asks import step as asks_step
from fk.design import elaborate
from fk.facts import arms
from fk.facts.catalog import Catalog
from tests._marks import xfail

_CAT = []


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


def cat():
    if not _CAT:
        _CAT.append(Catalog.load())
    return _CAT[0]


SRC = '''
import Chest, Furnace from "machines.fk"
import Buffer from "buffer.fk"
module Source<item> box (0, 0) (0, 0) {
  c = Chest<entity=requester-chest> @(0, 0)
  port take: out $item @cells (0, 0)
}
o = Source<item=iron-ore> @(0, 4)
cu = Source<item=copper-ore> @(0, 6)
c = Source<item=coal> @(0, 8)
f1 = Furnace<recipe=iron-plate, fuel=coal> @(8, -2)
k = Chest @(8, -6)
end = Buffer @(18, 1)
net mix limited "requesters hold 50": o.take, cu.take, c.take -> f1.feed, end.fill
net pl: f1.take -> k.fill
'''

_DONE = {}


def design():
    if "d" not in _DONE:
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "t.fk")
            with open(p, "w", encoding="utf-8") as f:
                f.write(SRC)
            _DONE["d"] = elaborate(p, catalog=cat())
    return _DONE["d"]


def routed():
    if "r" not in _DONE:
        from fk.router import calls as router
        from fk.router.standing import standing_layout
        d = design()
        t = asks_step.asks(d, catalog=cat())
        _DONE["t"], _DONE["r"] = t, router.route(d, standing_layout(d), t, catalog=cat())
    return _DONE["t"], _DONE["r"]


def furnace_hands(layout):
    """The keys of the inserters that drop into f1."""
    root = layout.node
    f = layout.entities["f1/m/m"]
    c = cat()
    cells = set(c.cells(f.name, f.piece.xy(root), f.piece.dir(root)))
    out = []
    for key, e in layout.entities.items():
        if "inserter" in e.name and e.owner.startswith("~"):
            t = arms.tiles(e.name, e.piece.dir(root), dict(e.attrs), e.piece.xy(root))
            if t is not None and tuple(t[1]) in cells:
                out.append(key)
    return out


def judged(layout):
    from fk.judge import calls as judge
    t, _r = routed()
    return judge.judge(design(), layout, t, catalog=cat())


class Language(unittest.TestCase):
    """What already holds: the form needs no new word."""

    def test_N9_N13_a_mid_belt_pick_of_some_items_needs_no_buffer(self):
        """N9, N13: the furnace's hand takes from the sushi belt with no buffer; its connection is its port's items."""
        d = design()
        self.assertTrue(d.nets["mix"].sushi)
        self.assertFalse([f for f in d.findings if f.code == "sushi-end"])
        feed = next(c for c in d.nets["mix"].connections if c.port == "f1.feed")
        self.assertEqual(set(feed.items), {"iron-ore", "coal"})

    def test_N10_A2_the_pick_is_joining_only_and_the_machine_still_asks(self):
        """N10, A2, M34: the pick's row is 0 (joining); with no buffer the plates are asked at the furnace's nominal rate."""
        t = asks_step.asks(design(), catalog=cat())
        row = next(r for r in t.rows_of("mix") if r.port == "f1.feed")
        self.assertEqual((row.figure, row.source), (0.0, "joining"))
        self.assertAlmostEqual(t.net("pl").total, 0.3125, places=3)


class Router(unittest.TestCase):
    @xfail("N14 the router lays the pick of a connection that takes some of the belt's items "
           "unfiltered: a stone furnace's hand also takes copper ore (route._filter_chest_taps "
           "filters only into a chest)")
    def test_N14_the_hand_is_filtered_to_its_connections_items(self):
        """N14: each of the furnace's hands off the mixed belt is filtered to items of its connection (iron ore, coal)."""
        _t, r = routed()
        hands = furnace_hands(r.layout)
        mix = [k for k in hands if r.layout.entities[k].attr("net") == "mix"]
        self.assertTrue(mix)
        for k in mix:
            flt = str(r.layout.entities[k].attr("filter") or "")
            got = set(flt.split("|")) - {""}
            self.assertTrue(got and got <= {"iron-ore", "coal"}, (k, flt))


class Judge(unittest.TestCase):
    def layout_with(self, flt):
        _t, r = routed()
        lay = r.layout
        mix = [k for k in furnace_hands(lay) if lay.entities[k].attr("net") == "mix"]
        self.assertTrue(mix)
        return lay.with_entities(add=[lay.entities[k].with_attrs(filter=flt) for k in mix])

    def test_J1_a_filtered_pick_off_the_mixed_belt_is_no_leak(self):
        """J1, F1: filtered to its connection's items, the pick leaks nothing."""
        j = judged(self.layout_with("iron-ore|coal"))
        self.assertTrue(j.of("mix").connected, j.lines)
        self.assertTrue(j.verdict.complete, j.lines)

    @xfail("J1 an item of a sushi net reaching a connection of the same net that does not take "
           "it (copper ore into an iron furnace by an unfiltered hand) is not called a leak")
    def test_J1_an_unfiltered_pick_that_takes_an_item_its_connection_does_not_is_a_leak(self):
        """J1, N13, F1: copper ore into the iron furnace by an unfiltered hand is a leak."""
        j = judged(self.layout_with(None))
        self.assertFalse(j.verdict.complete, j.lines)


if __name__ == "__main__":
    unittest.main()
