"""53-lanetrace (Rory, 2026-11-10: "the lane model should only have one way to know what nets are
on lanes and it's by tracing all of it"): ``lanes.contents`` traces items from where they are
made along the lane physics, wanted or not; the pair router judges a layout by it (no part's belt
end stamped as its own net), and the route judge refuses any route that puts an item on a lane of
a net that does not carry it (5.0.1, Rory 12-08: "put nets where they go"). The T6 flower's case:
a column's paired belt runs on out of a one-item port, and its leftovers would ride along.""" 
import types
import unittest

from fkcore import centres, connect, expand, fkp, lanes, lang, route
from fkcore.catalog import Catalog
from fkcore.centres import Entity
from fkcore.elaborate import elaborate
from tests.test_lanes_pairs import SMELT

CAT = Catalog.load()
N, E, S, W = 0, 4, 8, 12


def belt(key, x, y, d):
    """A belt on tile (x, y), a row of the router's side (its game centre)."""
    return Entity(key, "transport-belt", x + 0.5, y + 0.5, d, {})


def traced(ents, seeds, key):
    """{lane: items} on belt ``key`` from ``seeds`` {belt key: (left items, right items)}."""
    lg = lanes.build(ents, CAT)
    got = lanes.contents(lg, CAT, seeds=[((k, ln), items) for k, (li, ri) in seeds.items()
                                         for ln, items in (("L", li), ("R", ri))])
    return {ln: set(got.get((key, ln), ())) for ln in "LR"}


class Contents(unittest.TestCase):
    """A trunk east along y=5 (t0, t1, t2); feeds from the north side-load its left lane, from
    the south its right."""

    def test_two_one_item_feeds_make_two_lanes(self):
        ents = [belt("t0", 5, 5, E), belt("t1", 6, 5, E), belt("a", 5, 4, S), belt("b", 5, 6, N)]
        got = traced(ents, {"a": (["iron-plate"], ["iron-plate"]),
                            "b": (["coal"], ["coal"])}, "t1")
        self.assertEqual(got, {"L": {"iron-plate"}, "R": {"coal"}})

    def test_a_feed_that_carries_two_items_puts_both_on_one_lane(self):
        """The leak: B's belt still carries its pair's leftover iron on one lane."""
        ents = [belt("t0", 5, 5, E), belt("t1", 6, 5, E), belt("a", 5, 4, S), belt("b", 5, 6, N)]
        got = traced(ents, {"a": (["copper-plate"], ["copper-plate"]),
                            "b": (["iron-plate"], ["coal"])}, "t1")
        self.assertEqual(got, {"L": {"copper-plate"}, "R": {"iron-plate", "coal"}})

    def test_items_ride_on_past_where_nothing_picks_them(self):
        ents = [belt(f"t{i}", 5 + i, 5, E) for i in range(6)]
        got = traced(ents, {"t0": (["iron-plate"], ["copper-plate"])}, "t5")
        self.assertEqual(got, {"L": {"iron-plate"}, "R": {"copper-plate"}})

    def test_a_turn_keeps_its_lanes(self):
        ents = [belt("a0", 5, 5, E), belt("a1", 6, 5, S), belt("a2", 6, 6, S)]
        got = traced(ents, {"a0": (["iron-plate"], ["coal"])}, "a2")
        self.assertEqual(got, {"L": {"iron-plate"}, "R": {"coal"}})

    def test_a_machine_passes_on_only_what_it_makes(self):
        """The smelter pair routed: plates come off the smelters, no ore or coal rides onto the
        plate belt, and the trunk's lanes hold ore and coal apart."""
        flat = elaborate(*_parsed(SMELT), CAT, "t")
        lay = centres.enter(expand.expand_factory(flat, CAT)[0], CAT)     # the router's side
        r = route.route_layout(flat, lay, CAT)
        self.assertEqual(r.failed, {})
        lg = lanes.build(list(r.layout.entities.values()), CAT)
        have = lanes.contents(lg, CAT)
        plates = [k for k, e in r.layout.entities.items()
                  if e.attrs.get("net") == "plates" and CAT.kind(e.name) == "transport-belt"]
        self.assertTrue(plates)
        for k in plates:
            for ln in "LR":
                self.assertLessEqual(set(have.get((k, ln), ())), {"iron-plate"})
        self.assertEqual(_mix(flat, r.layout), {})


def _parsed(text):
    f = lang.parse(text, "t.fk")
    return f, dict(f.modules)


def _mix(flat, lay):
    """The foreign ends of the router's layout ``lay``; the port edges are the build's (tiles,
    the same on both sides)."""
    ports = expand.port_edges(flat, centres.leave(lay, CAT), CAT) if flat.ports else None
    return lanes.foreign_connections(lay, CAT, flat, ports)


#: The T6 Ridge shape, small: a column's cells pass iron | copper up a paired belt; the column
#: hands it out of a one-item port as copper; the copper belt's end carries the iron too.
LEAK = """
module Cell box (0,0) (2,2) {
  port i : in iron-plate | copper-plate @(0, 2, s)
  port o : out iron-plate | copper-plate @(0, 0, n)
  stack i -> o
  box = Chest<provider> @(2, 1)
  net a items iron-plate: i -> box, o
  net c items copper-plate: i -> o
  lanes a | c
}
module Col box (0,0) (4,9) {
  port ac_in : in  iron-plate | copper-plate @(1, 9, s)
  port c_out : out copper-plate @(1, 0, n)
  cells = Stack<cell=Cell, n=2> @(1, 5)
  net a items iron-plate:   ac_in -> cells.i
  net c items copper-plate: ac_in -> cells.i
  lanes a | c
  net cx items copper-plate: cells.o -> c_out
}
fe = Chest<infinity, item=iron-plate, rate=5/s> @(2, 24)
cu = Chest<infinity, item=copper-plate, rate=5/s> @(8, 24)
col = Col @(2, 6)
out = Chest<provider> @(4, 1)
net fe_in items iron-plate: fe -> col.ac_in
net cu_in items copper-plate: cu -> col.ac_in
lanes fe_in | cu_in
net cu_out: col.c_out -> out
"""


class LaneMix(unittest.TestCase):
    def test_a_one_item_port_off_a_paired_belt_takes_its_own_lane(self):
        """SPEC J1, N4: the copper net off the column's paired belt (leftover iron on its other
        lane) takes only its own lane: its belt side-loads into an underground entrance whose
        closed side stops the iron, which backs up past its net's last end (5.0.2; 5.0.1 failed
        the net, 5.0.0 laid it and report_checks warned)."""
        flat = elaborate(*_parsed(LEAK), CAT, "t")
        lay = centres.enter(expand.expand_factory(flat, CAT)[0], CAT)     # the router's side
        r = route.route_layout(flat, lay, CAT)
        self.assertEqual(r.failed, {})
        self.assertEqual(sum(1 for k, e in r.layout.entities.items()
                             if k.startswith("~col/cx/") and e.name == "underground-belt"), 2)
        self.assertEqual(_mix(flat, r.layout), {})


#: LEAK's copper port paired with a coal feed: its belt end carries the iron on, so a side-load
#: of it would put iron on the copper lane.
PAIRED_LEAK = LEAK.replace("net cu_out: col.c_out -> out\n", """coal = Chest<infinity, item=coal, rate=5/s> @(14, 2)
net coal_in items coal: coal -> out
net cu_out items copper-plate: col.c_out -> out
lanes coal_in | cu_out
""")


class PairJudge(unittest.TestCase):
    def test_a_pair_fed_by_the_column_gets_no_iron(self):
        """SPEC J1: the copper the column hands out comes without its leftover iron (the
        connector above), so the coal | copper pair it feeds routes with nothing foreign on any
        lane (before 5.0.2 the iron rode on and the pair was refused)."""
        flat = elaborate(*_parsed(PAIRED_LEAK), CAT, "t")
        lay = centres.enter(expand.expand_factory(flat, CAT)[0], CAT)     # the router's side
        r = route.route_layout(flat, lay, CAT)
        self.assertEqual(r.failed, {})
        self.assertEqual(_mix(flat, r.layout), {})

    def test_a_pair_after_the_nets_that_feed_its_unit(self):
        flat = elaborate(*_parsed(PAIRED_LEAK), CAT, "t")
        lay = centres.enter(expand.expand_factory(flat, CAT)[0], CAT)
        js = route.jobs(flat, lay, CAT)
        order = route._feed_order(js, ["coal_in|cu_out", "fe_in|cu_in"])
        self.assertEqual(order, ["fe_in|cu_in", "coal_in|cu_out"])


#: Two open in-ports of the design: one with a stated rate, one without.
OPEN = """
module M box (0,0) (7,5) {
  port a : in iron-plate @(0, 1, w) rate=1/s
  port b : in copper-plate @(0, 4, w)
  fe = Chest<provider> @(6, 1)
  cu = Chest<provider> @(6, 4)
  net fe_ items iron-plate: a -> fe
  net cu_ items copper-plate: b -> cu
}
m = M @(2, 2)
"""


class OpenPorts(unittest.TestCase):
    def test_a_port_with_a_stated_rate_brings_its_items_in(self):
        """SPEC A5, J1: an in-port of the design with a stated rate is a supply: the trace starts
        its items there, so a lane downstream that mixes them with another net's reads as a
        leak. An open in-port with no rate brings nothing (a stack's chain end)."""
        flat = elaborate(*_parsed(OPEN), CAT, "t")
        lay = centres.enter(expand.expand_factory(flat, CAT)[0], CAT)
        r = route.route_layout(flat, lay, CAT)
        self.assertEqual(r.failed, {})
        ports = expand.port_edges(flat, centres.leave(r.layout, CAT), CAT)
        _lg, have = lanes.traced(r.layout, CAT, flat, ports)
        on = {i for items in have.values() for i in items}
        self.assertEqual(on, {"iron-plate"})


#: bay-yelbay's shape, small: two one-item ports of a column feed a lane pair, each from a
#: rated port of the design, so each feed arrives on both lanes of its belt.
TWO_FEEDS = """
module Cell box (0,0) (2,2) {
  port i : in iron-plate | copper-plate @(0, 2, s)
  port o : out iron-plate | copper-plate @(0, 0, n)
  stack i -> o
  box = Chest<provider> @(2, 1)
  net a items iron-plate: i -> box, o
  net c items copper-plate: i -> box, o
  lanes a | c
}
module Col box (0,0) (7,9) {
  port a_in : in iron-plate @(1, 9, s)
  port c_in : in copper-plate @(3, 9, s)
  cells = Stack<cell=Cell, n=2> @(1, 3)
  net a items iron-plate:   a_in -> cells.i
  net c items copper-plate: c_in -> cells.i
  lanes a | c
}
module Bay box (0,0) (23,19) {
  port fe : in iron-plate @(23, 13, e) rate=2/s
  port cu : in copper-plate @(23, 12, e) rate=2/s
  col = Col @(2, 1)
  net fe_ items iron-plate: fe -> col.a_in
  net cu_ items copper-plate: cu -> col.c_in
}
bay = Bay @(2, 2)
"""


class TwoFeeds(unittest.TestCase):
    def test_two_lane_feeds_into_a_pair_route_with_each_item_on_its_lane(self):
        """SPEC J1: each feed comes off a rated port on both lanes; the pair's belt ends with
        iron on one lane and copper on the other, and a feed the pair side-loads onto its own
        lane may arrive on both lanes of its port's belt."""
        flat = elaborate(*_parsed(TWO_FEEDS), CAT, "t")
        lay = centres.enter(expand.expand_factory(flat, CAT)[0], CAT)
        r = route.route_layout(flat, lay, CAT)
        self.assertEqual(r.failed, {})
        self.assertEqual(_mix(flat, r.layout), {})

    def test_bay_yelbay_routes_complete_at_round_1(self):
        """The corpus entry with no room for a stub beside its processing-unit ports: the feed
        arrives on both lanes of the port's belt, which the chain's pair side-loads onto its
        own lane, so nothing is refused and nothing leaks."""
        import os
        import sys
        import tempfile
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "tools"))
        import corpus
        e = next(iter(corpus.entries(which="bay-yelbay")))
        with tempfile.TemporaryDirectory() as tmp:
            rows = corpus.run_rounds(e, CAT, corpus.load_rounds(), 1, False, None, tmp)
        self.assertTrue(rows[0]["met"], rows[0]["verdict"])


if __name__ == "__main__":
    unittest.main()
