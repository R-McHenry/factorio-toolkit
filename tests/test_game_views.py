"""The views of a reading (X2-X6): found nets, matching to a layout, inspect, census, stock, walk.

Every view here runs on a reading made from a hand-written dump, with no game at all.
"""
import os
import tempfile
import unittest
from unittest import mock

from fk.game import read as R, reading as RD, views as V, match as M, found
from fk.game import record as REC
from fk.layout import Layout
from fk.geom import Node
from tests import _fake_link as F
from tests.test_game_read import at, CAT


def line_dump():
    """A chest feeds a belt line by an inserter; another inserter feeds a furnace. A chest at
    (0,4) and a lone belt at (0,3) carrying copper are not in the layout."""
    return F.dump(
        at("wooden-chest", (0, 0), hold=[["chest", "iron-plate", 50]]),
        at("inserter", (1, 0), 12),
        *[at("transport-belt", (x, 0), 4, hold=[["lane1", "iron-plate", 2]]) for x in (2, 3, 4)],
        at("inserter", (5, 0), 12),
        at("stone-furnace", (7, 0), bp={"recipe": "iron-plate"}),
        at("transport-belt", (0, 3), 4, hold=[["lane2", "copper-plate", 3]]),
        at("wooden-chest", (0, 4)))


def line_layout(dx=0):
    lay = Layout(name="line", node=Node("line"))
    ents = [lay.entity("src/chest", "wooden-chest", 0 + dx, 0, None, ()),
            lay.entity("src/ins", "inserter", 1 + dx, 0, 12, ()),
            *[lay.entity(f"~plates/b{x}", "transport-belt", x + dx, 0, 4, ()) for x in (2, 3, 4)],
            lay.entity("smelt/ins", "inserter", 5 + dx, 0, 12, ()),
            lay.entity("smelt/f", "stone-furnace", 7 + dx, 0, None, (("recipe", "iron-plate"),))]
    return lay.with_entities(add=ents)


def reading():
    return R.from_rows(line_dump(), (0, 0, 10, 5), catalog=CAT)


class FoundNetsTest(unittest.TestCase):
    def setUp(self):
        self.r = found.found_nets(reading(), catalog=CAT)
        self.net = [n for n in self.r.nets if "iron-plate" in n.items][0]

    def test_X3_a_found_net_carries_its_items_between_its_machines(self):
        n = self.net
        self.assertEqual(n.items, ("iron-plate",))
        self.assertEqual(set(n.carriers), {"?/1,0,inserter", "?/2,0,transport-belt",
                                           "?/3,0,transport-belt", "?/4,0,transport-belt",
                                           "?/5,0,inserter"})
        roles = {(c.name, c.role) for c in n.connections}
        self.assertEqual(roles, {("wooden-chest", "driver"), ("stone-furnace", "consumer")})
        self.assertFalse(n.fluid)

    def test_X3_a_found_net_has_the_form_of_a_declared_one_with_a_generated_name(self):
        n = self.net
        for f in ("path", "connections", "items", "carriers", "fluid", "scope", "joined"):
            self.assertTrue(hasattr(n, f), f)
        self.assertTrue(n.path.startswith("found-"))
        # the name is a function of the reading: the same reading names it the same
        again = found.found_nets(reading(), catalog=CAT)
        self.assertEqual([x.path for x in again.nets], [x.path for x in self.r.nets])

    def test_X3_two_unjoined_lines_are_two_nets(self):
        paths = [n.path for n in self.r.nets]
        self.assertEqual(len(set(paths)), len(paths))
        copper = [n for n in self.r.nets if "copper-plate" in n.items]
        self.assertEqual(len(copper), 1)
        self.assertEqual(copper[0].carriers, ("?/0,3,transport-belt",))

    def test_X3_every_carrier_gets_its_found_net(self):
        for k in self.net.carriers:
            self.assertEqual(self.r.seen[k].net, self.net.path)


class MatchTest(unittest.TestCase):
    def test_X4_each_entity_is_matched_by_cell_and_name_and_carries_key_path_and_net(self):
        m = M.match(reading(), line_layout(), catalog=CAT)
        s = m.seen
        self.assertEqual((s["?/0,0,wooden-chest"].key, s["?/0,0,wooden-chest"].path),
                         ("src/chest", "src"))
        self.assertEqual(s["?/7,0,stone-furnace"].path, "smelt")
        self.assertEqual((s["?/3,0,transport-belt"].key, s["?/3,0,transport-belt"].net),
                         ("~plates/b3", "plates"))
        self.assertIsNone(s["?/0,4,wooden-chest"].key)

    def test_X4_L2_the_same_cell_with_another_name_is_no_match(self):
        lay = Layout(name="x", node=Node("x"))
        lay = lay.with_entities(add=[lay.entity("a/c", "iron-chest", 0, 0, None, ())])
        m = M.match(reading(), lay, catalog=CAT)
        self.assertIsNone(m.seen["?/0,0,wooden-chest"].key)

    def test_X4_G17_a_layout_pasted_elsewhere_is_matched_where_it_was_pasted(self):
        d = line_dump()
        for r in d["rows"]:
            r["x"] += 20
        rd = R.from_rows(d, (20, 0, 30, 5), catalog=CAT)
        m = M.match(rd, line_layout(), at=(20, 0, 0), catalog=CAT)
        self.assertEqual(m.seen["?/27,0,stone-furnace"].key, "smelt/f")

    def test_X4_X17_the_record_marks_what_the_toolkit_pasted(self):
        rec = REC.Record((REC.Row((0, 4), "wooden-chest", "x/c", None, "paste", 1),))
        m = M.match(reading(), line_layout(), record=rec, catalog=CAT)
        self.assertTrue(m.seen["?/0,4,wooden-chest"].recorded)
        self.assertFalse(m.seen["?/0,0,wooden-chest"].recorded)


class ViewsTest(unittest.TestCase):
    def test_X2_every_view_runs_on_a_saved_reading_with_no_game_call(self):
        r = reading()
        with tempfile.TemporaryDirectory() as d:
            saved = RD.load(RD.dump(r, os.path.join(d, "r.json")))
        boom = mock.Mock(side_effect=AssertionError("a view called the game"))
        with mock.patch.object(R, "read", boom), \
                mock.patch("fk.game.link.Rcon.lua", boom), \
                mock.patch("fk.game.game.Game.lua", boom):
            for view in (V.inspect, V.census, V.stock):
                self.assertTrue(view(saved, catalog=CAT).lines)
                self.assertTrue(view(saved, line_layout(), catalog=CAT).lines)
            self.assertTrue(V.walk(saved, "plates", line_layout(), catalog=CAT).lines)
            from fk.game import compare
            self.assertTrue(compare.compare(saved, line_layout(), catalog=CAT).lines)
        boom.assert_not_called()

    def test_X5_inspect_prints_the_same_lines_with_and_without_a_layout_but_the_naming(self):
        r = reading()
        a = V.inspect(r, catalog=CAT).lines
        b = V.inspect(r, line_layout(), catalog=CAT).lines
        self.assertEqual(len(a), len(b))
        self.assertEqual(a[0], b[0])
        self.assertEqual([x.split(" ", 2)[2] for x in a[1:]], [x.split(" ", 2)[2] for x in b[1:]])

    def test_X5_with_a_layout_a_line_names_the_path_and_the_declared_net(self):
        b = V.inspect(reading(), line_layout(), catalog=CAT).lines
        furnace = [x for x in b if "stone-furnace" in x][0]
        self.assertTrue(furnace.startswith("smelt "), furnace)
        belt = [x for x in b if "transport-belt" in x and "iron-plate" in x][0]
        self.assertEqual(belt.split(" ")[1], "plates")
        a = V.inspect(reading(), catalog=CAT).lines
        furnace = [x for x in a if "stone-furnace" in x][0]
        self.assertTrue(furnace.startswith("7,0 "), furnace)
        belt = [x for x in a if "?" not in x and "transport-belt" in x and "iron-plate" in x][0]
        self.assertTrue(belt.split(" ")[1].startswith("found-"))

    def test_X5_census_and_stock_print_the_same_lines_either_way(self):
        r = reading()
        for view in (V.census, V.stock):
            self.assertEqual(view(r, catalog=CAT).lines, view(r, line_layout(), catalog=CAT).lines)

    def test_X6_an_entity_the_layout_does_not_explain_is_in_every_view_under_its_found_net(self):
        r = reading()
        lay = line_layout()
        ins = V.inspect(r, lay, catalog=CAT)
        self.assertIn("?/0,3,transport-belt", ins.rows)
        self.assertIn("?/0,4,wooden-chest", ins.rows)
        lone = [x for x in ins.lines if x.startswith("0,3 ")][0]
        self.assertTrue(lone.split(" ")[1].startswith("found-copper-plate"), lone)
        cen = V.census(r, lay, catalog=CAT)
        self.assertIn(("wooden-chest", "", 2, 2, 0, 0), cen.rows)
        st = V.stock(r, lay, catalog=CAT)
        self.assertIn(("copper-plate", "belts", 3), st.rows)
        net = [n for n in V.prepared(r, lay, catalog=CAT).nets if "copper-plate" in n.items][0]
        w = V.walk(r, net.path, lay, catalog=CAT)
        self.assertIn("?/0,3,transport-belt", w.rows)

    def test_X2_census_counts_ghosts_and_ordered_out_apart(self):
        d = F.dump(at("wooden-chest", (0, 0)), at("wooden-chest", (1, 0), g=True),
                   at("wooden-chest", (2, 0), dec=True))
        v = V.census(R.from_rows(d, (0, 0, 3, 1), catalog=CAT), catalog=CAT)
        self.assertEqual(v.rows, (("wooden-chest", "", 3, 1, 1, 1),))

    def test_X2_stock_leaves_out_ghosts_and_sorts_holdings_by_where(self):
        d = F.dump(at("wooden-chest", (0, 0), hold=[["chest", "coal", 7]]),
                   at("stone-furnace", (3, 0), hold=[["fuel", "coal", 2]]),
                   at("inserter", (5, 0), hold=[["hand", "coal", 1]]),
                   at("wooden-chest", (6, 0), g=True, hold=[["chest", "coal", 99]]))
        v = V.stock(R.from_rows(d, (0, 0, 7, 1), catalog=CAT), catalog=CAT)
        self.assertEqual(set(v.rows), {("coal", "chests", 7), ("coal", "machines", 2),
                                       ("coal", "hands", 1)})

    def test_X2_walk_goes_from_drivers_to_consumers_in_flow_order(self):
        r = reading()
        net = [n for n in found.found_nets(r, catalog=CAT).nets if "iron-plate" in n.items][0]
        w = V.walk(r, net.path, catalog=CAT)
        belts = [k for k in w.rows if "transport-belt" in k]
        self.assertEqual(belts, ["?/2,0,transport-belt", "?/3,0,transport-belt",
                                 "?/4,0,transport-belt"])
        text = "\n".join(w.lines)
        self.assertIn("from wooden-chest at 0,0", text)
        self.assertIn("to stone-furnace at 7,0", text)

    def test_X2_walk_of_a_net_with_nothing_on_it_says_so(self):
        w = V.walk(reading(), "no-such-net", catalog=CAT)
        self.assertEqual(w.rows, ())
        self.assertTrue(w.findings)


if __name__ == "__main__":
    unittest.main()
