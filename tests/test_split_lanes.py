"""2.0.76 (Rory, 2026-10-31: "figure out why we keep getting shared belt jams"): a route inserter
that loads from a chest of several items is filtered to its net's items, and ``net NAME split:``
puts each item on a lane of its own, one filtered inserter per lane, side-loaded together."""
import unittest

from fkcore import centres, codec, expand, fkp, lang, route
from fkcore.catalog import Catalog
from fkcore.elaborate import ElabError, elaborate

CAT = Catalog.load()

BLUE = """
bq   = Chest<requester, item="engine-unit,advanced-circuit,sulfur,plastic-bar"> @(3, 3)
bsc  = Assembler<recipe=chemical-science-pack> @(15, 1)
bsc2 = Assembler<recipe=chemical-science-pack> @(15, 8)
net blue items engine-unit, advanced-circuit, sulfur{split}: bq -> bsc, bsc2
"""
PAIR = """
bq   = Chest<requester, item="engine-unit,sulfur,plastic-bar"> @(3, 3)
bsc  = Assembler<recipe=chemical-science-pack> @(15, 1)
net eng items engine-unit: bq -> bsc
net sul items sulfur: bq -> bsc
lanes eng | sul
"""


def flat_of(text):
    f = lang.parse(text, "t.fk")
    return elaborate(f, dict(f.modules), CAT, "t")


def routed(text):
    flat = flat_of(text)
    lay = centres.enter(expand.expand_factory(flat, CAT)[0], CAT)
    return flat, route.route_layout(flat, lay, CAT)


def loaders(r):
    """{net: [filter]} of the route inserters standing beside the chest at (3, 3)."""
    out = {}
    for e in r.layout.entities.values():
        if "inserter" in e.name and e.owner.startswith("~") and abs(e.x - 3.5) + abs(e.y - 3.5) <= 2:
            out.setdefault(e.attrs["net"], []).append(e.attrs.get("filter"))
    return out


class FilterTest(unittest.TestCase):
    def test_a_sushi_loader_takes_only_its_nets_items(self):
        # unfiltered it put the plastic on the belt too, which no sink on it takes (the 10-29 run)
        _flat, r = routed(BLUE.format(split=""))
        self.assertEqual(loaders(r), {"blue": ["engine-unit|advanced-circuit|sulfur"]})

    def test_a_pair_from_one_chest_gets_one_item_per_lane(self):
        _flat, r = routed(PAIR)
        self.assertEqual(loaders(r), {"eng": ["engine-unit"], "sul": ["sulfur"]})

    def test_a_single_item_source_is_left_unfiltered(self):
        _flat, r = routed("""
fe   = Chest<requester, item=iron-plate> @(3, 3)
gear = Assembler<recipe=iron-gear-wheel> @(15, 1)
net fe: fe -> gear
""")
        self.assertTrue(all("filter" not in e.attrs for e in r.layout.entities.values()))

    def test_the_filter_reaches_the_blueprint(self):
        _flat, r = routed(PAIR)
        text = fkp.dumps(centres.leave(r.layout, CAT))       # the layout as a file holds it
        back = fkp.loads(text)
        ins = [e for e in back.entities.values() if e.attrs.get("filter") == "sulfur"]
        self.assertEqual(len(ins), 1)
        fields = codec.control_behavior(ins[0].attrs)
        self.assertTrue(fields["use_filters"])
        self.assertEqual([f["name"] for f in fields["filters"]], ["sulfur"])

    def test_hands_minimize_lowers_a_filtered_hand_and_keeps_its_filter(self):
        # every inserter filters (2.x, Rory 11-14): `hands minimize --allow inserter` may lower a
        # filtered loader to a plain inserter, and the filter goes with it
        from fkcore import hands
        flat, r = routed(PAIR)
        new, lines, _changed = hands.assign(r.layout, flat, CAT, allow=("inserter",))
        got = {e.attrs["net"]: (e.name, e.attrs.get("filter")) for e in new.entities.values()
               if "inserter" in e.name and e.attrs.get("filter")}
        # (the sulfur loader is a long hand: a chemical science assembler takes 0.03 sulfur/s,
        # which a long hand carries, and it stays one: no plain inserter reaches from its tile)
        self.assertEqual(got, {"eng": ("inserter", "engine-unit"),
                               "sul": ("long-handed-inserter", "sulfur")})
        self.assertNotIn("raised for their filter", lines[0])


class SplitTest(unittest.TestCase):
    def test_parses(self):
        (net,) = lang.parse("net b split: x -> y\n", "t.fk").body.nets
        self.assertTrue(net.split)
        (net,) = lang.parse("net b: x -> y\n", "t.fk").body.nets
        self.assertFalse(net.split)

    def test_one_net_per_item_two_to_a_belt(self):
        flat = flat_of(BLUE.format(split=" split"))
        self.assertEqual(sorted(flat.nets), ["blue_advanced_circuit", "blue_engine_unit",
                                             "blue_sulfur"])
        self.assertEqual(flat.pairs, {"blue_engine_unit|blue_advanced_circuit":
                                      ("blue_engine_unit", "blue_advanced_circuit")})
        self.assertEqual(flat.split["blue"], ["blue_engine_unit", "blue_advanced_circuit",
                                              "blue_sulfur"])
        self.assertEqual([c for c in flat.checks if c.code in ("CLOG", "SUSHI_SINK", "two-nets")],
                         [])
        self.assertEqual(flat._in_hold[("bsc/m0", "sulfur")], ["blue_sulfur"])

    def test_routes_with_a_filtered_loader_per_lane(self):
        _flat, r = routed(BLUE.format(split=" split"))
        self.assertEqual(r.failed, {})
        got = loaders(r)
        self.assertEqual(got["blue_engine_unit"], ["engine-unit"])
        self.assertEqual(got["blue_advanced_circuit"], ["advanced-circuit"])

    def test_clog_names_the_split(self):
        flat = flat_of(BLUE.format(split=""))
        (clog,) = [c for c in flat.checks if c.code == "CLOG"]
        self.assertIn("`net blue split:`", clog.msg)

    def test_one_item_has_nothing_to_split(self):
        flat = flat_of("""
fe   = Chest<requester, item=iron-plate> @(3, 3)
gear = Assembler<recipe=iron-gear-wheel> @(15, 1)
net fe split: fe -> gear
""")
        self.assertIn("split", [c.code for c in flat.checks])
        self.assertIn("fe", flat.nets)

    def test_split_takes_no_width(self):
        with self.assertRaises(ElabError):
            flat_of(BLUE.format(split=" width 2 split"))


class LongHandTest(unittest.TestCase):
    def test_a_filtered_load_is_one_hand_that_carries_the_flow(self):
        # the chest's west and north sides are free: one hand loads it. The two assemblers take
        # 0.5 items/s of it together at full speed, which a long hand carries, so the search
        # prices a long hand against a fast one and the belt between (it was a fast one while
        # the design asked the end nothing)
        _flat, r = routed(BLUE.format(split=""))
        names = [e.name for e in r.layout.entities.values()
                 if e.attrs.get("filter") or e.attrs.get("net") == "blue"
                 and "inserter" in e.name and abs(e.x - 3.5) + abs(e.y - 3.5) <= 2]
        self.assertEqual(len(names), 1)
        self.assertIn(names[0], ("fast-inserter", "long-handed-inserter"))

    def test_a_plain_or_long_handed_loader_is_filtered(self):
        # every inserter filters (2.x, Rory 11-14), long-handed and plain ones too
        flat = flat_of(BLUE.format(split=""))
        lay = centres.enter(expand.expand_factory(flat, CAT)[0], CAT)
        r = route.route_layout(flat, lay, CAT)
        ins = next(e for e in r.layout.entities.values() if e.attrs.get("filter"))
        want = ins.attrs["filter"]
        # (the names with the reach of the hand the router laid: same tile, same chest)
        same = {1: ("inserter", "burner-inserter"), 2: ("long-handed-inserter",)}
        for name in same[route._REACH.get(ins.name, 1)]:
            ins.name = name
            del ins.attrs["filter"]
            lines = route._filter_loads(flat, r.layout, CAT)
            self.assertEqual(ins.attrs.get("filter"), want, name)
            self.assertFalse(any(ln.startswith("  unfiltered") for ln in lines), lines)
        # the catalog (read from the game) gives every inserter 5 slots
        for name in ("burner-inserter", "inserter", "long-handed-inserter", "fast-inserter",
                     "bulk-inserter", "stack-inserter"):
            self.assertEqual(route._filter_slots(CAT, name), 5, name)

    def test_more_items_than_filter_slots_says_so(self):
        from unittest import mock
        flat = flat_of(BLUE.format(split=""))
        lay = centres.enter(expand.expand_factory(flat, CAT)[0], CAT)
        r = route.route_layout(flat, lay, CAT)
        ins = next(e for e in r.layout.entities.values() if e.attrs.get("filter"))
        del ins.attrs["filter"]
        with mock.patch.object(type(CAT), "filter_slots", lambda self, name: 1):
            lines = route._filter_loads(flat, r.layout, CAT)
        self.assertTrue(any(ln.startswith("  unfiltered blue:") and "takes 1 filters" in ln
                            for ln in lines), lines)


if __name__ == "__main__":
    unittest.main()
