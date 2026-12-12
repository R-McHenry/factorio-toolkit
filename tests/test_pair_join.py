"""pair-join (exp10, P5-NOTES item 14 and the iron head's gear makers): a lane pair's join takes
the short legal move, its makers hand onto the belt it shares, and seeds on either net of a pair
(or on the pair) stand.

- **The join** (SPEC J1): a start at a sealed unit's out-port holds the lanes the unit's trace
  puts there (``lanejob.start_lanes``), so coal on one lane runs straight into the pair's belt
  and the ore side-loads onto the free lane; laid as coal on both lanes it went round.
- **Seeds** (SPEC S4, S5, S7): a piece of one net of a pair is that net's own belt
  (``route._route_seeded``); with no trunk in the seed the pair is searched whole over it
  (``route._seed_pair``, ``lanejob.PairSeed``); the designer's words on a net of a pair go to
  the pair's file (``routestep.route_name``); a seed stands as laid or the net fails saying why.
- **Makers along a shared belt** (SPEC J1, N3): a maker's hand drops onto a host stretch its tree
  rides already (``lanesearch._driver_starts``), a consumer that takes one net's item alone is
  that net's end only (``lanejob._asked``), a net ``any`` joins wherever its items reach a
  consumer (``LaneTree.stem``), and a one-item in-port into a pair's net holds its item on the
  pair's lane for it (``lanes.shared_port_lane``).
"""
import unittest

from fkcore import centres, design, expand, lang, route
from fkcore import routestep
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate
from tests.test_lanes_pairs import PAIR, SMELT, committed

CAT = Catalog.load()


def routed(text, **kw):
    f = lang.parse(text, "t.fk")
    flat = elaborate(f, dict(f.modules), CAT, "t")
    lay, _notes = expand.expand_factory(flat, CAT)
    return flat, route.route_layout(flat, centres.enter(lay, CAT), CAT, **kw)


def line_of(r, net):
    return next(x for x in r.lines if x.split()[1] == f"{net}:")


def pieces(r, net):
    return [e for k, e in r.layout.entities.items() if k.startswith(f"~{net}/")]


def stands(r, seed):
    now = {(e.name, e.x, e.y, e.dir) for e in r.layout.entities.values()}
    return [e.key for e in seed if (e.name, e.x, e.y, e.dir) not in now]


#: coal from a sealed unit's out-port (its inserter puts the coal on the right lane alone) into a
#: furnace cell's paired port (ore | coal), the ore from a unit on the east or the west
JOIN = """
module Cell box (0,0) (5,1) {
  port f_in : in iron-ore | coal @(0, 0, n)
  f = Furnace<recipe=iron-plate, fuel=coal> @(3, 1)
  net o items iron-ore: f_in -> f
  net c items coal: f_in -> f
  lanes o | c
}
module Src<item=coal> box (0,0) (0,2) {
  port out : out $item @(0, 2, s)
  c = Chest<requester, item=$item, rate=0.5/s> @(0, 0)
  net o: c -> out
}
module SrcW<item=iron-ore> box (0,0) (2,0) {
  port out : out $item @(0, 0, w)
  c = Chest<requester, item=$item, rate=0.5/s> @(2, 0)
  net o: c -> out
}
module SrcE<item=iron-ore> box (0,0) (2,0) {
  port out : out $item @(2, 0, e)
  c = Chest<requester, item=$item, rate=0.5/s> @(0, 0)
  net o: c -> out
}
cell = Cell @(10, 12)
coal = Src<item=coal> @(10, 7)
%s
net oo items iron-ore: ore.out -> cell.f_in
net cc items coal: coal.out -> cell.f_in
lanes oo | cc
"""
EAST = "ore = SrcW<item=iron-ore> @(12, 11)"
WEST = "ore = SrcE<item=iron-ore> @(6, 11)"


class JoinTest(unittest.TestCase):
    """SPEC J1: no item reaches an end that does not ask for it, and the join is the short
    legal move."""

    def test_the_ore_beside_the_join_on_its_lanes_side_is_one_side_load(self):
        _flat, r = routed(JOIN % EAST)
        self.assertEqual(r.failed, {})
        belts = [e for e in pieces(r, "oo|cc") if e.name == "transport-belt"]
        # the coal's belt straight on, the pair's first belt, the ore's one side-loading belt
        self.assertEqual(sorted((e.x, e.y, e.dir) for e in belts),
                         [(10.5, 10.5, 8), (10.5, 11.5, 8), (11.5, 11.5, 12)])

    def test_the_ore_on_the_other_side_is_laid_legally_not_onto_the_coals_lane(self):
        # from the west a side-load would put the ore on the coal's lane: the router goes
        # round (the judge's trace refuses anything else), and says nothing is mixed
        _flat, r = routed(JOIN % WEST)
        self.assertEqual(r.failed, {})
        belts = [e for e in pieces(r, "oo|cc") if e.name == "transport-belt"]
        self.assertGreater(len(belts), 3)
        self.assertIn("(oo on the left lane, cc on the right)", line_of(r, "oo|cc"))


class MemberSeedTest(unittest.TestCase):
    """SPEC S4: a seed of one net of a lane pair stands, and the pair is laid through it."""

    def test_a_seed_of_either_net_of_the_pair_stands(self):
        _flat, r0 = routed(SMELT)
        ents = committed(r0)[PAIR]
        for net in ("ore_", "fuel"):
            own = [e for e in ents if e.attrs.get("net") == net and e.name == "transport-belt"]
            self.assertTrue(own, net)
            seed = [centres.Entity(f"~{PAIR}/p{k}", e.name, e.x, e.y, e.dir, dict(e.attrs))
                    for k, e in enumerate(own[:3])]
            _flat, r = routed(SMELT, seeds={PAIR: seed})
            self.assertEqual(r.failed, {}, net)
            self.assertIn("through your seed", line_of(r, PAIR))
            self.assertEqual(stands(r, seed), [], net)
            # the seed's keys are kept (the net file's seed line names them)
            self.assertTrue({e.key for e in seed} <= set(r.layout.entities), net)

    def test_the_designers_words_on_a_net_of_a_pair_go_to_the_pairs_file(self):
        f = lang.parse(SMELT, "t.fk")
        flat = elaborate(f, dict(f.modules), CAT, "t")
        self.assertEqual(routestep.route_name(flat, "ore_"), PAIR)
        self.assertEqual(routestep.route_name(flat, "fuel"), PAIR)
        self.assertEqual(routestep.route_name(flat, "plates"), "plates")
        self.assertTrue(routestep._known(flat, PAIR))
        # SPEC S5: a held pair that does not connect is laid through its pieces
        self.assertTrue(routestep._seedable(flat, PAIR, CAT))

    def test_a_seed_of_each_net_is_one_seed_of_the_pair(self):
        import tempfile
        out = tempfile.mkdtemp(prefix="fkpairseed-")
        a = design.pieces(["transport-belt 1,1 N"], PAIR)
        b = design.pieces(["transport-belt 4,1 N"], PAIR)
        design.seed(out, "t", PAIR, a, label="ore_")
        design.seed(out, "t", PAIR, b, label="fuel")
        rec = design.read_net(design.net_path(out, "t", PAIR))
        got = sorted((rec["lay"].xy(e)[0], e.attrs.get("net")) for e in design.seed_of(rec))
        self.assertEqual(got, [(1, "ore_"), (4, "fuel")])
        self.assertTrue(design.seeded_with(rec, a, label="ore_"))
        self.assertTrue(design.seeded_with(rec, b, label="fuel"))
        self.assertFalse(design.seeded_with(rec, b, label="ore_"))


#: a straight plate belt (a seed of the plates net), a plate chest at its foot and one beside the
#: gear maker, the gear maker against its east side, the belt maker above taking both
ALONG = """
src = Chest<infinity, item=iron-plate, rate=2/s> @(3, 12)
f2  = Chest<infinity, item=iron-plate, rate=2/s> @(3, 7)
g1  = Assembler<recipe=iron-gear-wheel> @(8, 7)
bm  = Assembler<recipe=transport-belt>  @(8, 2)
box = Chest<provider> @(12, 2)
net plates%s: src, f2 -> g1, bm
net gears items iron-gear-wheel: g1 -> bm
lanes gears | plates
net belts: bm -> box
"""
TRUNK = [centres.Entity(f"~gears|plates/p{i}", "transport-belt", 5.5, y + 0.5, 0,
                        {"net": "plates"}) for i, y in enumerate(range(13, -1, -1))]


class AlongTest(unittest.TestCase):
    """SPEC S4, J1 and N3: makers standing along a seeded belt are handed onto it, each onto its
    own net's lane; a seed stands as laid or the net fails saying why."""

    def test_the_gear_maker_drops_onto_the_seeded_plate_belt(self):
        _flat, r = routed(ALONG % " any", seeds={"gears|plates": TRUNK})
        self.assertEqual(r.failed, {})
        line = line_of(r, "gears|plates")
        self.assertIn("through your seed, 14 carriers", line)
        self.assertIn("gears: 0 belts, 0 underground ends, 0 splitters, 1 inserters", line)
        self.assertEqual(stands(r, TRUNK), [])
        belts = [e for e in pieces(r, "gears|plates") if e.name != "fast-inserter"
                 and "inserter" not in e.name]
        self.assertEqual({e.x for e in belts}, {5.5})

    def test_a_net_any_joins_where_it_reaches_a_consumer(self):
        # no seed: the plate chest beside the gear maker joins the belt past the maker's pick
        # (its plates reach the belt maker), so the belt runs straight
        _flat, r = routed(ALONG % " any")
        self.assertEqual(r.failed, {})
        belts = [e for e in pieces(r, "gears|plates") if "inserter" not in e.name]
        self.assertEqual({e.x for e in belts}, {5.5})
        self.assertIn("gears: 0 belts", line_of(r, "gears|plates"))

    def test_a_seed_that_cannot_stand_fails_saying_so(self):
        # reach: every plate driver must reach the gear maker too, which the straight seed
        # does not give the chest beside it; the seed is never laid over or turned
        _flat, r = routed(ALONG % "", seeds={"gears|plates": TRUNK})
        self.assertIn("gears|plates", r.failed)
        self.assertIn("through your seed", r.failed["gears|plates"])
        self.assertFalse(any(k.startswith("~gears|plates/") and e.name == "transport-belt"
                             and (e.x, e.dir) != (5.5, 0) for k, e in r.layout.entities.items()))


#: a sealed head: plates come in at a one-item port into the pair's plates net, the gear maker
#: hands gears onto the other lane of the same belt
HEAD = """
module Head box (0,0) (5,13) {
  port p_in : in iron-plate @(1, 13, s)
  g1  = Assembler<recipe=iron-gear-wheel> @(4, 7)
  bm  = Assembler<recipe=transport-belt>  @(4, 2)
  box = Chest<provider> @(5, 0)
  net plates: p_in -> g1, bm
  net gears items iron-gear-wheel: g1 -> bm
  lanes gears | plates
  net belts: bm -> box
}
src = Chest<infinity, item=iron-plate, rate=3/s> @(2, 22)
h = Head @(0, 0)
net feed: src -> h.p_in
"""


class InPortTest(unittest.TestCase):
    """SPEC J1: a one-item in-port into a net of a pair holds its item on the pair's lane for
    it, so the other net's maker drops onto the other lane of the belt from the port on."""

    def test_the_gear_maker_hands_onto_the_belt_from_the_port(self):
        _flat, r = routed(HEAD)
        self.assertEqual(r.failed, {})
        line = line_of(r, "h/gears|h/plates")
        self.assertIn("0 underground ends", line.split(";")[0])
        self.assertIn("h/gears: 0 belts", line)
        belts = [e for e in pieces(r, "h/gears|h/plates") if "inserter" not in e.name]
        self.assertEqual({(e.x, e.dir) for e in belts}, {(1.5, 0)})

    def test_an_open_port_gives_no_lane(self):
        # the head alone: nothing of the build feeds its port (a stand-in or a test does), so
        # nothing is assumed of the lanes its item comes in on (the corpus's yelchain)
        from fkcore import lanes
        f = lang.parse(HEAD, "t.fk")
        flat = elaborate(f, dict(f.modules), CAT, "t")
        self.assertEqual(lanes.shared_port_lane(flat, "h/p_in"), "R")
        alone = HEAD.split("src =")[0] + "h = Head @(0, 0)\n"
        f = lang.parse(alone, "t.fk")
        flat = elaborate(f, dict(f.modules), CAT, "t")
        self.assertIsNone(lanes.shared_port_lane(flat, "h/p_in"))


if __name__ == "__main__":
    unittest.main()
