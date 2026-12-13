"""Comparing a game with a layout (X7), resolving each difference either way (X8), a reading as a
Literal file and as a starting module (X9).

The per-attribute rules are those decided in NOTES "Game-side leftovers" (X7): resource and fuel
never compared; empty values are no value; a request with empty sections is no value; an
``items`` request is met when the entity holds it; a furnace's recipe is the game's choice; an
energy interface's buffer and power fields only where the layout sets them; an assembler's
direction only with a fluid recipe; an entity the layout holds that is ordered out differs by
state.
"""
import json
import os
import tempfile
import unittest
from unittest import mock

from fk.game import read as R, compare as Cm, record as REC
from fk.layout import Layout, WireRec
from fk.geom import Node
from tests import _fake_link as F
from tests._marks import xfail
from tests.test_game_read import at, CAT


def L(*rows, wires=(), name="t"):
    """A layout from (key, name, x, y, d, attrs) rows."""
    lay = Layout(name=name, node=Node(name), wires=tuple(wires))
    return lay.with_entities(add=[lay.entity(*r) for r in rows])


def rd(*rows, wires=(), area=(0, 0, 30, 6)):
    return R.from_rows(F.dump(*rows, wires=wires), area, catalog=CAT)


def diff_of(c, name):
    got = [d for d in c.differs if d.name == name]
    return got[0].fields if got else ()


class ThreeListsTest(unittest.TestCase):
    def setUp(self):
        self.r = rd(at("wooden-chest", (0, 0)), at("iron-chest", (2, 0)),
                    at("assembling-machine-1", (5, 1), bp={"recipe": "iron-gear-wheel"}),
                    at("wooden-chest", (9, 0)))
        self.lay = L(("a/c", "wooden-chest", 0, 0, None, ()),
                     ("a/x", "wooden-chest", 2, 0, None, ()),
                     ("a/m", "assembling-machine-1", 5, 1, 0, (("recipe", "copper-cable"),)),
                     ("a/n", "wooden-chest", 12, 0, None, ()))

    def test_X7_the_three_lists_as_data(self):
        c = Cm.compare(self.r, self.lay, catalog=CAT)
        self.assertEqual({(d.cell, d.name) for d in c.game_only},
                         {((2, 0), "iron-chest"), ((9, 0), "wooden-chest")})
        self.assertEqual({(d.cell, d.name, d.key) for d in c.layout_only},
                         {((2, 0), "wooden-chest", "a/x"), ((12, 0), "wooden-chest", "a/n")})
        self.assertEqual([(d.cell, d.name, d.key) for d in c.differs],
                         [((5, 1), "assembling-machine-1", "a/m")])
        self.assertIn(("recipe", "copper-cable", "iron-gear-wheel"), c.differs[0].fields)
        for d in c.game_only + c.layout_only + c.differs:
            self.assertIn(d.kind, ("game-only", "layout-only", "differs"))

    def test_X7_a_game_only_difference_says_whether_the_record_has_it(self):
        rec = REC.Record((REC.Row((9, 0), "wooden-chest", "old/c", None, "old", 5),))
        c = Cm.compare(self.r, self.lay, record=rec, catalog=CAT)
        by = {(d.cell, d.name): d.recorded for d in c.game_only}
        self.assertIs(by[((9, 0), "wooden-chest")], True)
        self.assertIs(by[((2, 0), "iron-chest")], False)
        text = "\n".join(c.lines)
        self.assertIn("the toolkit laid it", text)
        self.assertIn("not in the record", text)

    def test_X7_equal_game_and_layout_compare_clean(self):
        lay = L(("a/c", "wooden-chest", 0, 0, None, ()), ("a/i", "iron-chest", 2, 0, None, ()),
                ("a/m", "assembling-machine-1", 5, 1, 0, (("recipe", "iron-gear-wheel"),)),
                ("a/w", "wooden-chest", 9, 0, None, ()))
        c = Cm.compare(self.r, lay, catalog=CAT)
        self.assertEqual((c.game_only, c.layout_only, c.differs), ((), (), ()))

    def test_X7_G17_a_layout_pasted_elsewhere_is_compared_where_it_stands(self):
        lay = L(("a/c", "wooden-chest", -20, 0, None, ()))
        c = Cm.compare(rd(at("wooden-chest", (0, 0))), lay, at=(20, 0, 0), catalog=CAT)
        self.assertEqual((c.game_only, c.layout_only, c.differs), ((), (), ()))


class AttributeRulesTest(unittest.TestCase):
    def one(self, row, ent):
        return Cm.compare(rd(row), L(ent), catalog=CAT)

    def test_X7_resource_and_fuel_are_never_compared(self):
        c = self.one(at("burner-mining-drill", (1, 0), 4),
                     ("a/d", "burner-mining-drill", 1, 0, 4, (("fuel", "coal"),
                                                              ("resource", "iron-ore"))))
        self.assertEqual(c.differs, ())

    def test_X7_an_empty_value_is_no_value(self):
        for empty in ("[]", "{}", ""):
            c = self.one(at("wooden-chest", (0, 0), bp={"bar": []}),
                         ("a/c", "wooden-chest", 0, 0, None, (("config", empty),)))
            self.assertEqual(c.differs, (), empty)

    def test_X7_a_request_whose_sections_name_nothing_is_no_value(self):
        c = self.one(at("storage-chest", (0, 0), bp={"request_filters": {"sections": [{"index": 1}]}}),
                     ("a/s", "storage-chest", 0, 0, None, ()))
        self.assertEqual(c.differs, ())
        # a section that names an item is a setting
        c = self.one(at("storage-chest", (0, 0), bp={"request_filters": {"sections": [
            {"index": 1, "filters": [{"index": 1, "name": "coal", "count": 5}]}]}}),
            ("a/s", "storage-chest", 0, 0, None, ()))
        self.assertEqual([f[0] for f in diff_of(c, "storage-chest")], ["request_filters"])

    def items(self, n):
        return json.dumps([{"id": {"name": "coal"}, "items": {"in_inventory": [
            {"inventory": 1, "stack": 0, "count": n}]}}])

    def test_X7_an_items_request_is_met_when_the_entity_holds_it(self):
        ent = ("a/f", "stone-furnace", 1, 0, None, (("items", self.items(5)),))
        c = self.one(at("stone-furnace", (1, 0), hold=[["fuel", "coal", 5]]), ent)
        self.assertEqual(c.differs, ())
        c = self.one(at("stone-furnace", (1, 0), hold=[["fuel", "coal", 2]]), ent)
        self.assertEqual(diff_of(c, "stone-furnace"), (("items.coal", 5, 2),))

    def test_X7_coal_on_a_belt_or_in_a_hand_does_not_meet_a_request(self):
        ent = ("a/f", "stone-furnace", 1, 0, None, (("items", self.items(1)),))
        c = self.one(at("stone-furnace", (1, 0), hold=[["hand", "coal", 5]]), ent)
        self.assertEqual(diff_of(c, "stone-furnace"), (("items.coal", 1, 0),))

    def test_X7_a_furnace_recipe_is_the_games_choice(self):
        c = self.one(at("stone-furnace", (1, 0), bp={"recipe": "iron-plate"}),
                     ("a/f", "stone-furnace", 1, 0, None, (("recipe", "copper-plate"),)))
        self.assertEqual(c.differs, ())

    def test_X7_energy_interface_fields_are_compared_only_where_the_layout_sets_them(self):
        row = at("electric-energy-interface", (1, 0),
                 bp={"buffer_size": 1000, "power_production": 5, "power_usage": 0})
        c = self.one(row, ("a/e", "electric-energy-interface", 1, 0, None, ()))
        self.assertEqual(c.differs, ())
        c = self.one(row, ("a/e", "electric-energy-interface", 1, 0, None,
                           (("power_production", "9"),)))
        self.assertEqual(diff_of(c, "electric-energy-interface"),
                         (("power_production", "9", "5"),))

    def test_X7_an_assembler_direction_counts_only_with_a_fluid_recipe(self):
        c = self.one(at("assembling-machine-2", (1, 1), 4, bp={"recipe": "iron-gear-wheel"}),
                     ("a/m", "assembling-machine-2", 1, 1, 0, (("recipe", "iron-gear-wheel"),)))
        self.assertEqual(c.differs, ())
        c = self.one(at("assembling-machine-2", (1, 1), 4, bp={"recipe": "electric-engine-unit"}),
                     ("a/m", "assembling-machine-2", 1, 1, 0,
                      (("recipe", "electric-engine-unit"),)))
        self.assertEqual(diff_of(c, "assembling-machine-2"), (("direction", 0, 4),))

    def test_X7_a_belt_turned_differs_by_direction(self):
        c = self.one(at("transport-belt", (0, 0), 8), ("~n/b", "transport-belt", 0, 0, 4, ()))
        self.assertEqual(diff_of(c, "transport-belt"), (("direction", 4, 8),))

    def test_X7_X1_an_entity_ordered_out_differs_by_its_state(self):
        c = self.one(at("wooden-chest", (0, 0), dec=True), ("a/c", "wooden-chest", 0, 0, None, ()))
        self.assertEqual(diff_of(c, "wooden-chest"), (("state", "standing", "ordered-out"),))

    def test_X7_a_wire_the_layout_has_and_the_game_lacks_and_the_other_way(self):
        rows = (at("wooden-chest", (0, 0)), at("wooden-chest", (3, 0)), at("wooden-chest", (6, 0)))
        a, b, c3 = rows
        game_wire = ["wooden-chest", b["x"], b["y"], "circuit_red",
                     "wooden-chest", c3["x"], c3["y"], "circuit_red", False]
        r = rd(*rows, wires=[game_wire])
        lay = L(("a/a", "wooden-chest", 0, 0, None, ()), ("a/b", "wooden-chest", 3, 0, None, ()),
                ("a/c", "wooden-chest", 6, 0, None, ()),
                wires=[WireRec("", "red", "a/a", "a/b")])
        c = Cm.compare(r, lay, catalog=CAT)
        fields = [f for d in c.differs for f in d.fields]
        self.assertIn(("wire:red", ((3, 0), "wooden-chest", ""), None), fields)
        self.assertIn(("wire:red", None, ((6, 0), "wooden-chest", "")), fields)
        self.assertEqual((c.game_only, c.layout_only), ((), ()))


class CopperWireTest(unittest.TestCase):
    def setUp(self):
        self.rows = (at("small-electric-pole", (0, 0)), at("small-electric-pole", (5, 0)))
        a, b = self.rows
        self.gw = [["small-electric-pole", a["x"], a["y"], "pole_copper",
                    "small-electric-pole", b["x"], b["y"], "pole_copper", 1]]
        self.poles = (("p/a", "small-electric-pole", 0, 0, None, ()),
                      ("p/b", "small-electric-pole", 5, 0, None, ()))

    def test_X7_a_copper_wire_the_layout_has_and_the_game_lacks_differs(self):
        c = Cm.compare(rd(*self.rows), L(*self.poles, wires=[WireRec("", "copper", "p/a", "p/b")]),
                       catalog=CAT)
        self.assertEqual(diff_of(c, "small-electric-pole"),
                         (("wire:copper", ((5, 0), "small-electric-pole", ""), None),))

    def test_X7_Y17_a_copper_wire_in_the_game_the_layout_lacks_differs(self):
        c = Cm.compare(rd(*self.rows, wires=self.gw), L(*self.poles), catalog=CAT)
        self.assertEqual(diff_of(c, "small-electric-pole"),
                         (("wire:copper", None, ((5, 0), "small-electric-pole", "")),))

    def test_X7_the_same_copper_wire_on_both_sides_is_no_difference(self):
        c = Cm.compare(rd(*self.rows, wires=self.gw),
                       L(*self.poles, wires=[WireRec("", "copper", "p/a", "p/b")]), catalog=CAT)
        self.assertEqual(c.differs, ())


class CompareCallTest(unittest.TestCase):
    """The comparison a plan's ``compare`` action makes (K21, K17) is X7's: its game-only rows
    say whether the record of the game folder has them."""

    @xfail("X7: the compare action never passes the game folder's record, so a game-only row "
           "cannot say whether the toolkit laid it (recorded is None)")
    def test_X7_K21_the_compare_action_says_whether_the_record_has_a_game_only_entity(self):
        from fk.layout import save
        from fk.planner.plan import Action
        from fk.planner.play import perform
        g = F.FakeGame(dump=F.dump(at("wooden-chest", (0, 0)), at("iron-chest", (2, 0)),
                                   at("iron-chest", (4, 0))))
        self.addCleanup(g.cleanup)
        REC.save(REC.Record((REC.Row((2, 0), "iron-chest", "old/i", None, "old", 1),)), g.folder)
        path = os.path.join(g.folder, "base.fkp")
        from fk.layout import InstRec
        base = Layout(name="base", node=Node("base"), insts={"a": InstRec("a", "A", 0, 0)})
        save(base.with_entities(add=[base.entity("a/c", "wooden-chest", 0, 0, None, ())]), path,
             CAT)
        c = perform(g, Action("compare", ("base.fkp", "@0,0", "0,0,6,2")), base_dir=g.folder)
        by = {d.cell: d.recorded for d in c.game_only}
        self.assertEqual(by, {(2, 0): True, (4, 0): False})


class ResolveTest(unittest.TestCase):
    """X8: each difference resolved the game's way (into source) or the layout's way (a call)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.src = os.path.join(self.tmp.name, "base.lit")
        with open(self.src, "w", encoding="utf-8") as f:
            f.write("# literal\nc: wooden-chest 0,0\nb: transport-belt 3,0 E\n"
                    "m: assembling-machine-1 5,1 recipe=copper-cable\n")
        self.r = rd(at("wooden-chest", (0, 0)), at("iron-chest", (8, 0)),
                    at("assembling-machine-1", (5, 1), bp={"recipe": "iron-gear-wheel"}))

    def lay(self):
        return Cm.from_literal(self.src, catalog=CAT)

    def test_X8_each_difference_written_into_source_compares_clean_afterwards(self):
        c = Cm.compare(self.r, self.lay(), catalog=CAT)
        self.assertEqual(len(c.game_only) + len(c.layout_only) + len(c.differs), 3)
        for d in c.game_only + c.layout_only + c.differs:
            Cm.to_source(d, self.r, self.src)
        c2 = Cm.compare(self.r, self.lay(), catalog=CAT)
        self.assertEqual((c2.game_only, c2.layout_only, c2.differs), ((), (), ()))

    def test_X8_to_source_says_which_lines_it_changed(self):
        c = Cm.compare(self.r, self.lay(), catalog=CAT)
        got = Cm.to_source(c.game_only[0], self.r, self.src)
        self.assertEqual(got, (("+", "iron-chest 8,0"),))
        got = Cm.to_source(c.layout_only[0], self.r, self.src)
        self.assertEqual(got, (("-", "b: transport-belt 3,0 E"),))
        got = Cm.to_source(c.differs[0], self.r, self.src)
        self.assertEqual(got[0], ("-", "m: assembling-machine-1 5,1 recipe=copper-cable"))
        self.assertEqual(got[1], ("+", "m: assembling-machine-1 5,1 recipe=iron-gear-wheel"))

    def test_X8_G17_to_source_writes_the_literal_in_its_own_cells(self):
        r = rd(at("iron-chest", (28, 2)))
        c = Cm.compare(r, self.lay(), at=(20, 2, 0), catalog=CAT)
        d = [x for x in c.game_only if x.name == "iron-chest"][0]
        self.assertEqual(Cm.to_source(d, r, self.src, origin=(20, 2, 0)),
                         (("+", "iron-chest 8,0"),))

    def test_X8_the_layouts_way_is_a_call_for_each_difference(self):
        g = F.FakeGame(dump=F.dump(), replies={"remove": [{"n": "iron-chest", "x": 8.5, "y": 0.5,
                                                            "d": 0, "how": "ordered"}]})
        self.addCleanup(g.cleanup)
        lay = self.lay()
        c = Cm.compare(self.r, lay, catalog=CAT)
        got = Cm.to_game(c.game_only[0], g, lay, catalog=CAT)
        self.assertEqual([x.call for x in got], ["remove"])
        self.assertEqual(got[0].ordered, (((8, 0), "iron-chest"),))
        got = Cm.to_game(c.layout_only[0], g, lay, catalog=CAT)
        self.assertEqual([x.call for x in got], ["paste"])
        self.assertEqual([(x[0], x[1]) for x in got[0].laid], [((3, 0), "transport-belt")])
        got = Cm.to_game(c.differs[0], g, lay, catalog=CAT)
        self.assertEqual([x.call for x in got], ["paste"])
        self.assertEqual([(x[0], x[1]) for x in got[0].laid], [((5, 1), "assembling-machine-1")])

    def test_X8_a_wire_difference_is_resolved_by_adding_or_cutting_the_wire(self):
        rows = (at("wooden-chest", (0, 0)), at("wooden-chest", (3, 0)))
        a, b = rows
        r = rd(*rows, wires=[["wooden-chest", a["x"], a["y"], "circuit_green",
                              "wooden-chest", b["x"], b["y"], "circuit_green", False]])
        lay = L(("a/a", "wooden-chest", 0, 0, None, ()), ("a/b", "wooden-chest", 3, 0, None, ()),
                wires=[WireRec("", "red", "a/a", "a/b")])
        c = Cm.compare(r, lay, catalog=CAT)
        g = F.FakeGame()
        self.addCleanup(g.cleanup)
        calls = [x.call for d in c.differs for x in Cm.to_game(d, g, lay, catalog=CAT)]
        self.assertEqual(sorted(calls), ["cut", "wire"])


class LiteralTest(unittest.TestCase):
    def reading(self):
        d = F.dump(*[at("transport-belt", (x, 0), 4, hold=[["lane1", "iron-plate", 2]])
                     for x in range(5)],
                   at("wooden-chest", (2, 2)), at("small-electric-pole", (0, 2)),
                   at("small-electric-pole", (4, 2)),
                   at("assembling-machine-1", (7, 1), bp={"recipe": "iron-gear-wheel"}))
        p0, p1 = d["rows"][6], d["rows"][7]
        d["wires"] = [["small-electric-pole", p0["x"], p0["y"], "pole_copper",
                       "small-electric-pole", p1["x"], p1["y"], "pole_copper", 1]]
        return R.from_rows(d, (0, 0, 4, 2), catalog=CAT)

    def same(self, a, b):
        def rows(lay):
            return sorted((lay.xy(e), e.name, lay.dir(e) or 0, e.attrs)
                          for e in lay.entities.values())

        def wires(lay):
            out = set()
            for w in lay.wires:
                ends = []
                for end in (w.a, w.b):
                    e = lay.entities[end.split(".")[0]] if end.split(".")[0] in lay.entities \
                        else lay.entities[end]
                    ends.append((lay.xy(e), e.name))
                out.add((w.colour, tuple(sorted(ends))))
            return out
        self.assertEqual(rows(a), rows(b))
        self.assertEqual(wires(a), wires(b))

    def test_X9_L4_a_reading_to_a_literal_file_and_back_is_unchanged(self):
        r = self.reading()
        with tempfile.TemporaryDirectory() as t:
            back = Cm.from_literal(Cm.to_literal(r, os.path.join(t, "a.lit"), catalog=CAT),
                                   catalog=CAT)
        self.same(r.layout, back)

    def test_X9_the_entity_list_form_round_trips_as_well(self):
        r = self.reading()
        with tempfile.TemporaryDirectory() as t, \
                mock.patch("fk.layout.blueprint.to_blueprint", side_effect=NotImplementedError):
            p = Cm.to_literal(r, os.path.join(t, "a.lit"), catalog=CAT)
            with open(p, encoding="utf-8") as f:
                self.assertTrue(f.read().startswith("#"))
            back = Cm.from_literal(p, catalog=CAT)
        self.same(r.layout, back)
        self.assertEqual(set(back.entities), set(r.layout.entities))

    def test_X9_a_literal_of_the_reading_compares_clean_against_it(self):
        r = self.reading()
        with tempfile.TemporaryDirectory() as t:
            back = Cm.from_literal(Cm.to_literal(r, os.path.join(t, "a.lit"), catalog=CAT),
                                   catalog=CAT)
        c = Cm.compare(r, back, catalog=CAT)
        self.assertEqual((c.game_only, c.layout_only, c.differs), ((), (), ()))

    def test_X9_the_module_has_ports_where_the_found_nets_cross_its_edge(self):
        text = Cm.as_module(self.reading(), "Found", literal_file="found.lit", catalog=CAT)
        self.assertIn("module Found box (0, 0) (4, 2) {", text)
        self.assertIn('Literal<file="found.lit">', text)
        ports = [ln.strip() for ln in text.splitlines() if ln.strip().startswith("port ")]
        self.assertEqual(len(ports), 2, text)
        self.assertTrue(any(p.startswith("port p") and ": in iron-plate @(0, 0, w)" in p
                            for p in ports), ports)
        self.assertTrue(any(": out iron-plate @(4, 0, e)" in p for p in ports), ports)

    def test_X9_M20_a_net_with_no_items_found_gets_no_invented_port(self):
        d = F.dump(*[at("transport-belt", (x, 0), 4) for x in range(3)])
        text = Cm.as_module(R.from_rows(d, (0, 0, 2, 0), catalog=CAT), "Empty", catalog=CAT)
        self.assertFalse([ln for ln in text.splitlines() if ln.strip().startswith("port ")])
        self.assertIn("items unknown", text)


if __name__ == "__main__":
    unittest.main()
