"""Writing a game (X10-X16, X18) against a fake link that keeps the Lua it is sent and answers
with scripted JSON in the shapes of ``fk/game/lua/*.lua``.

Every test's game is checked at the end for X15: no Lua it was sent registers a handler, a
command or an interface, and nothing is left in ``storage``.
"""
import dataclasses
import json
import os
import re
import unittest

from fk.game import write as W, record as REC, compare as Cm, read as R, link
from fk.game.write import Changed
from fk.geom import Node, boundary
from fk.layout import Layout, WireRec
from fk.layout import blueprint as BP
from fk.report import Misuse
from tests import _fake_link as F
from tests.test_game_read import at, CAT


def L(*rows, wires=(), name="base"):
    lay = Layout(name=name, node=Node(name or "x"), wires=tuple(wires))
    return lay.with_entities(add=[lay.entity(*r) for r in rows])


def two(name="base"):
    return L(("s/c", "wooden-chest", 0, 0, None, ()), ("~n/b", "transport-belt", 1, 0, 4, ()),
             name=name)


def paste_reply(*marked, **more):
    r = {"built": 2, "revived": 0, "failed": 0, "filled": 0, "marked": list(marked)}
    r.update(more)
    return r


class GameCase(unittest.TestCase):
    """Makes fake games and checks X15 on each of them at the end."""

    def game(self, **kw):
        g = F.FakeGame(**kw)
        self.addCleanup(self._x15, g)
        self.addCleanup(g.cleanup)
        return g

    def _x15(self, g):
        for code in g.sent:
            link.assert_safe(code)
            for bad in ("script.on_", "commands.add_command", "remote.add_interface",
                        "script.register"):
                self.assertNotIn(bad, code)
        sim = g.replies.get("other")
        if hasattr(sim, "state"):
            self.assertIsNone(sim.state["bp"], "the blueprint was left in storage")

    def last_log(self, g):
        rows = g.log_rows()
        self.assertTrue(rows, "nothing logged")
        return rows[-1]


# -- X10 the paste ------------------------------------------------------------------------------------

class PasteTest(GameCase):
    def sent_blueprint(self, g):
        code = g.sent_of("paste")[-1]
        m = re.search(r"stack\.import_stack\('([^']*)'\)", code)
        text = m.group(1) if m else g.replies["other"].state.get("last")
        return BP.from_blueprint(BP.decode(text), CAT, Node("sent"), owner="?")

    def test_X10_a_paste_pastes_what_the_layout_has_and_nothing_else(self):
        g = self.game()
        ch = W.paste(g, two(), (10, 0, 0), catalog=CAT)
        self.assertEqual(ch.pasted, (((10, 0), "wooden-chest", "s/c"),
                                   ((11, 0), "transport-belt", "~n/b")))
        sent = self.sent_blueprint(g)
        got = sorted((tuple(sent.xy(e)), e.name, sent.dir(e) or 0) for e in sent.entities.values())
        x0, y0 = got[0][0]
        self.assertEqual([((x - x0, y - y0), n, d) for (x, y), n, d in got],
                         [((0, 0), "wooden-chest", 0), ((1, 0), "transport-belt", 4)])
        code = g.sent_of("paste")[-1]
        # superforced over exactly the tiles of the layout's cells
        self.assertIn("defines.build_mode.superforced", code)
        self.assertIn("{{10, 0}, {12, 1}}", code)

    def test_X10_on_a_game_not_free_a_paste_pastes_ghosts_and_orders_out_what_was_there(self):
        g = self.game(free=False, replies={"paste": paste_reply(
            {"n": "iron-chest", "x": 10.5, "y": 0.5, "d": 0})})
        ch = W.paste(g, two(), (10, 0, 0), catalog=CAT)
        self.assertIn("local FREE = false", g.sent_of("paste")[-1])
        self.assertEqual(ch.ordered, (((10, 0), "iron-chest"),))
        self.assertEqual(ch.removed, ())

    def test_X10_on_a_free_game_a_paste_builds_at_once_and_removes_what_stood_there(self):
        g = self.game(free=True, replies={"paste": paste_reply(
            {"n": "iron-chest", "x": 10.5, "y": 0.5, "d": 0})})
        ch = W.paste(g, two(), (10, 0, 0), catalog=CAT)
        self.assertIn("local FREE = true", g.sent_of("paste")[-1])
        self.assertEqual(ch.removed, (((10, 0), "iron-chest"),))
        self.assertEqual(ch.ordered, ())

    def test_X10_on_a_free_game_a_paste_carries_out_the_upgrades_it_would_only_mark(self):
        g = self.game(free=True)
        W.paste(g, two(), catalog=CAT)
        code = g.sent_of("paste")[-1]
        self.assertIn("to_be_upgraded = true", code)
        self.assertIn("apply_upgrade()", code)

    def test_K26_Z9_no_foundation_under_a_collectors_mouth(self):
        from fk.geom import Node
        from fk.layout import Layout
        base = Layout(name="t", node=Node("t"))
        lay = base.with_entities(add=[base.entity("a/c", "asteroid-collector", 0, 0, 0, {}),
                                      base.entity("a/b", "transport-belt", 5, 0, 0, {})])
        self.assertEqual(W._deck(lay, CAT), {(x, y) for x in (-1, 0, 1) for y in (0, 1)} | {(5, 0)})

    def test_K26_Z9_a_collector_read_from_a_file_faces_north_when_none_is_said(self):
        from fk.geom import Node
        from fk.layout import Layout
        base = Layout(name="t", node=Node("t"))
        lay = base.with_entities(add=[base.entity("a/c", "asteroid-collector", 0, 0, None, {})])
        self.assertEqual(W._deck(lay, CAT), {(x, y) for x in (-1, 0, 1) for y in (0, 1)})

    def test_X10_written_with_ghosts_a_paste_pastes_ghosts_even_on_a_free_game(self):
        g = self.game(free=True)
        W.paste(g, two(), ghosts=True, catalog=CAT)
        self.assertIn("local FREE = false", g.sent_of("paste")[-1])

    def test_X10_a_paste_that_builds_at_once_is_refused_on_a_game_that_is_not_free(self):
        g = self.game(free=False)
        with self.assertRaises(Misuse):
            W.paste(g, two(), ghosts=False, catalog=CAT)
        self.assertEqual(g.sent_of("paste"), [])

    def test_X10_X11_a_paste_removes_nothing_for_being_absent_from_the_layout(self):
        g = self.game(free=True)
        W.paste(g, two(), catalog=CAT)
        smaller = L(("s/c", "wooden-chest", 0, 0, None, ()))
        W.paste(g, smaller, catalog=CAT)
        self.assertEqual(g.sent_of("remove"), [])
        self.assertNotIn("destroy", "".join(re.findall(r"find_entities_filtered\{area = a[^}]*\}",
                                                       g.sent_of("paste")[-1])))
        rec = REC.load(g.folder)
        self.assertIsNotNone(rec.at((1, 0), "transport-belt"))      # still the toolkit's

    def test_X10_X17_a_paste_updates_the_record_with_its_name(self):
        g = self.game(free=True, replies={"paste": paste_reply(
            {"n": "iron-chest", "x": 0.5, "y": 0.5, "d": 0})})
        REC.save(REC.Record((REC.Row((0, 0), "iron-chest", "old/i", None, "old", 1),)), g.folder)
        W.paste(g, two(), name="stage1", catalog=CAT)
        rec = REC.load(g.folder)
        self.assertEqual({(r.cell, r.name, r.key, r.by) for r in rec.rows},
                         {((0, 0), "wooden-chest", "s/c", "stage1"),
                          ((1, 0), "transport-belt", "~n/b", "stage1")})

    def test_X10_a_paste_the_game_refuses_pastes_nothing_and_says_why(self):
        g = self.game(replies={"paste": {"err": "import failed 1", "built": 0, "marked": []}})
        ch = W.paste(g, two(), catalog=CAT)
        self.assertEqual(ch.pasted, ())
        self.assertEqual([f.code for f in ch.findings], ["paste-failed"])
        self.assertEqual(REC.load(g.folder).rows, ())

    def test_X10_ghosts_that_would_not_stand_are_a_warning(self):
        g = self.game(free=True, replies={"paste": paste_reply(failed=1)})
        ch = W.paste(g, two(), catalog=CAT)
        f = [f for f in ch.findings if f.code == "revive-failed"]
        self.assertTrue(f and f[0].warning)

    def test_X15_a_long_blueprint_travels_in_pieces_and_is_cleared_from_storage(self):
        rows = [(f"s/c{i}", "wooden-chest", i % 40, i // 40, None, ()) for i in range(600)]
        sim = F.storage_sim()
        g = self.game(free=True, replies={"other": sim})
        W.paste(g, L(*rows), catalog=CAT)
        code = g.sent_of("paste")[-1]
        self.assertIn("stack.import_stack(storage.fk_bp)", code)
        self.assertIn("storage.fk_bp = nil", code)
        self.assertGreater(len([c for c in g.sent if c.startswith("storage.fk_bp = ")]), 2)
        for c in g.sent:
            self.assertLess(len(c), link.CHUNK + 6000)

    def test_X16_a_paste_returns_what_it_changed_and_is_logged_with_its_call_and_tick(self):
        g = self.game(tick=4321)
        ch = W.paste(g, two(), (3, 0, 0), name="p", catalog=CAT)
        self.assertIsInstance(ch, Changed)
        self.assertEqual((ch.call, ch.tick, ch.by), ("paste", 4321, "p"))
        row = self.last_log(g)
        self.assertEqual((row["call"], row["tick"]), ("paste", 4321))
        self.assertEqual(row["args"]["at"], [3, 0, 0])
        self.assertEqual(row["changed"]["pasted"], [[[3, 0], "wooden-chest", "s/c"],
                                                  [[4, 0], "transport-belt", "~n/b"]])

    def test_X10_an_empty_layout_sends_nothing_to_the_game(self):
        g = self.game()
        ch = W.paste(g, L(), catalog=CAT)
        self.assertEqual((ch.pasted, g.sent_of("paste")), ((), []))


# -- X11 removal --------------------------------------------------------------------------------------

def removed(*rows):
    return [{"n": n, "x": x, "y": y, "d": 0, "how": how} for n, x, y, how in rows]


class RemoveTest(GameCase):
    def test_X11_remove_by_area(self):
        g = self.game(free=True, replies={"remove": removed(("wooden-chest", 0.5, 0.5, "destroyed"))})
        ch = W.remove(g, area="0,0,4,2", catalog=CAT)
        code = g.sent_of("remove")[-1]
        self.assertEqual(F.ops_in(code), {"area": True})
        self.assertIn("{{0, 0}, {5, 3}}", code)
        self.assertIn("local FREE, ORDER = true, false", code)
        self.assertEqual(ch.removed, (((0, 0), "wooden-chest"),))

    def test_X11_remove_by_a_list_of_entities_named_by_their_origin_tile(self):
        g = self.game(replies={"remove": removed(("stone-furnace", 3.0, 1.0, "ordered"))})
        ch = W.remove(g, entities=[((3, 1), "stone-furnace"), ((0, 0), "wooden-chest")],
                      catalog=CAT)
        self.assertEqual(F.ops_in(g.sent_of("remove")[-1]),
                         {"entities": [{"name": "stone-furnace", "x": 3, "y": 1},
                                       {"name": "wooden-chest", "x": 0, "y": 0}]})
        self.assertEqual(ch.ordered, (((3, 1), "stone-furnace"),))

    def test_X11_remove_by_a_comparisons_not_in_the_layout_list(self):
        r = R.from_rows(F.dump(at("wooden-chest", (0, 0)), at("iron-chest", (2, 0))), (0, 0, 5, 2),
                        catalog=CAT)
        c = Cm.compare(r, L(("a/c", "wooden-chest", 0, 0, None, ())), catalog=CAT)
        g = self.game()
        W.remove(g, comparison=c, catalog=CAT)
        self.assertEqual(F.ops_in(g.sent_of("remove")[-1]),
                         {"entities": [{"name": "iron-chest", "x": 2, "y": 0}]})

    def test_X11_remove_dropped_takes_what_the_record_has_that_the_layout_dropped(self):
        g = self.game(free=True)
        REC.save(REC.Record((REC.Row((0, 0), "wooden-chest", "s/c", None, "base", 1),
                             REC.Row((1, 0), "transport-belt", "~n/b", "n", "base", 1),
                             REC.Row((7, 7), "iron-chest", "x/i", None, "other", 1))), g.folder)
        W.remove(g, dropped_from=L(("s/c", "wooden-chest", 0, 0, None, ())), catalog=CAT)
        self.assertEqual(F.ops_in(g.sent_of("remove")[-1]),
                         {"entities": [{"name": "transport-belt", "x": 1, "y": 0}]})

    def test_X11_remove_takes_exactly_one_way(self):
        g = self.game()
        with self.assertRaises(Misuse):
            W.remove(g, catalog=CAT)
        with self.assertRaises(Misuse):
            W.remove(g, area="0,0,1,1", entities=[], catalog=CAT)
        self.assertEqual(g.sent, [])

    def test_X11_X17_what_a_remove_destroys_leaves_the_record_and_what_it_orders_out_stays(self):
        g = self.game(replies={"remove": removed(("wooden-chest", 0.5, 0.5, "destroyed"),
                                                 ("transport-belt", 1.5, 0.5, "ordered"))})
        REC.save(REC.Record((REC.Row((0, 0), "wooden-chest", "s/c", None, "base", 1),
                             REC.Row((1, 0), "transport-belt", "~n/b", "n", "base", 1))), g.folder)
        ch = W.remove(g, area="0,0,1,0", catalog=CAT)
        self.assertEqual(ch.removed, (((0, 0), "wooden-chest"),))
        self.assertEqual(ch.ordered, (((1, 0), "transport-belt"),))
        self.assertEqual(REC.load(g.folder).keys(), ("~n/b",))

    def test_X11_an_order_the_game_refuses_is_a_finding(self):
        g = self.game(replies={"remove": removed(("wooden-chest", 0.5, 0.5, "refused"))})
        ch = W.remove(g, entities=[((0, 0), "wooden-chest")], catalog=CAT)
        self.assertEqual([f.code for f in ch.findings], ["remove-refused"])

    def test_X11_decon_orders_out_even_on_a_free_game(self):
        g = self.game(free=True, replies={"remove": removed(("wooden-chest", 0.5, 0.5, "ordered"))})
        ch = W.decon(g, area="0,0,3,3", catalog=CAT)
        self.assertIn("local FREE, ORDER = true, true", g.sent_of("remove")[-1])
        self.assertEqual((ch.call, ch.ordered, ch.removed), ("decon", (((0, 0), "wooden-chest"),), ()))

    def test_X11_an_area_leaves_a_vehicle_and_says_so(self):
        g = self.game(replies={"remove": removed(("wooden-chest", 0.5, 0.5, "ordered"),
                                                 ("spidertron", 1.4, 1.2, "left"))})
        ch = W.decon(g, area="0,0,3,3", catalog=CAT)
        self.assertEqual(ch.ordered, (((0, 0), "wooden-chest"),))
        self.assertEqual([(f.code, f.warning) for f in ch.findings], [("decon-vehicle", True)])

    def test_X11_decon_dropped_orders_out_exactly_what_remove_dropped_would_remove(self):
        g = self.game(free=True)
        REC.save(REC.Record((REC.Row((0, 0), "wooden-chest", "s/c", None, "stage1", 1),
                             REC.Row((1, 0), "transport-belt", "~n/b", "n", "stage1", 1),
                             REC.Row((2, 0), "transport-belt", "~n/c", "n", "stage1b", 1),
                             REC.Row((7, 7), "iron-chest", "x/i", None, "other", 1))), g.folder)
        keep = L(("s/c", "wooden-chest", -10, 0, None, ()), name="")
        W.remove(g, dropped_from=keep, at=(10, 0, 0), of="stage1", catalog=CAT)
        W.decon(g, dropped_from=keep, at=(10, 0, 0), of="stage1", catalog=CAT)
        a, b = g.sent_of("remove")[-2:]
        self.assertEqual(F.ops_in(a), F.ops_in(b))
        self.assertEqual(sorted(e["x"] for e in F.ops_in(a)["entities"]), [1, 2])
        self.assertIn("ORDER = true, false", a)
        self.assertIn("ORDER = true, true", b)


# -- X12 the paste of one entity ---------------------------------------------------------------

class PasteEntityTest(GameCase):
    def test_X12_an_entity_by_name_at_a_cell(self):
        g = self.game(free=True)
        ch = W.paste_entity(g, "assembling-machine-1", (4, 1), 0,
                            attrs={"recipe": "iron-gear-wheel"}, catalog=CAT)
        code = g.sent_of("paste_entity")[-1]
        gx, gy = boundary.to_game((4, 1), (3, 3), 0)
        self.assertIn(f"position = {{{gx}, {gy}}}", code)
        self.assertIn("name = 'assembling-machine-1'", code)
        self.assertIn("spec.recipe = 'iron-gear-wheel'", code)
        self.assertEqual(ch.pasted, (((4, 1), "assembling-machine-1",
                                      "paste/4,1,assembling-machine-1"),))
        self.assertEqual(REC.load(g.folder).at((4, 1), "assembling-machine-1").by, "paste")

    def test_X12_a_pasted_entity_carries_the_layout_key_when_the_layout_has_it(self):
        g = self.game(free=True)
        lay = L(("m/a", "wooden-chest", 0, 0, None, ()))
        ch = W.paste_entity(g, "wooden-chest", (5, 5), layout=lay, at=(5, 5, 0), catalog=CAT)
        self.assertEqual(ch.pasted, (((5, 5), "wooden-chest", "m/a"),))

    def test_X12_an_attribute_pasting_one_entity_does_not_set_is_reported(self):
        g = self.game(free=True)
        ch = W.paste_entity(g, "wooden-chest", (0, 0), attrs={"bar": 3}, catalog=CAT)
        f = [f for f in ch.findings if f.code == "paste-attr"]
        self.assertTrue(f and f[0].warning)

    def test_X12_an_entity_the_game_refuses_pastes_nothing(self):
        g = self.game(replies={"paste_entity": {"ok": False, "err": "blocked"}})
        ch = W.paste_entity(g, "wooden-chest", (0, 0), catalog=CAT)
        self.assertEqual(ch.pasted, ())
        self.assertEqual([f.code for f in ch.findings], ["paste-failed"])
        self.assertEqual(REC.load(g.folder).rows, ())

    def test_X12_Y14_a_pole_pasted_joins_only_the_poles_the_layouts_wires_name(self):
        lay = L(("p/a", "small-electric-pole", 0, 0, None, ()),
                ("p/b", "small-electric-pole", 5, 0, None, ()),
                wires=[WireRec("", "copper", "p/a", "p/b")])
        g = self.game(free=True, dump=F.dump(at("small-electric-pole", (5, 0)),
                                             at("small-electric-pole", (0, 4))))
        ch = W.paste_entity(g, "small-electric-pole", (0, 0), layout=lay, catalog=CAT)
        ops = [o for c in g.sent_of("edit") for o in F.ops_in(c)]
        self.assertEqual([(o["op"], o["name2"], o["x2"], o["y2"]) for o in ops],
                         [("wire", "small-electric-pole", 5, 0)])
        self.assertEqual(len(ch.wires), 1)
        text = "\n".join(ch.lines)
        self.assertIn("0,4 (not joined)", text)
        self.assertIn("5,0 (joined", text)


# -- X13 the free actions, X14 generic Lua -------------------------------------------------------------

class FreeActionsTest(GameCase):
    def edit_game(self, old=None, r="ok"):
        return self.game(replies={"edit": lambda code: [{"r": r, "old": old}
                                                         for _ in F.ops_in(code)]})

    def test_X13_turn(self):
        g = self.edit_game(old=0)
        ch = W.turn(g, (2, 3), "transport-belt", 4)
        self.assertEqual(F.ops_in(g.sent_of("edit")[-1]),
                         [{"op": "turn", "name": "transport-belt", "x": 2, "y": 3, "d": 4}])
        self.assertEqual(ch.changed, (((2, 3), "transport-belt", "direction", 0, 4),))

    def test_X13_set_a_recipe_with_its_quality(self):
        g = self.edit_game(old="iron-gear-wheel")
        ch = W.set_recipe(g, (1, 1), "assembling-machine-1", "copper-cable@rare")
        op = F.ops_in(g.sent_of("edit")[-1])[0]
        self.assertEqual((op["op"], op["recipe"], op["quality"]), ("recipe", "copper-cable", "rare"))
        self.assertEqual(ch.changed, (((1, 1), "assembling-machine-1", "recipe", "iron-gear-wheel",
                                       "copper-cable@rare"),))

    def test_X13_set_a_request(self):
        g = self.edit_game()
        ch = W.set_request(g, (0, 0), "requester-chest", {"coal": 50, "iron-plate@rare": 10})
        op = F.ops_in(g.sent_of("edit")[-1])[0]
        self.assertEqual(op["requests"], [["coal", "normal", 50, None],
                                          ["iron-plate", "rare", 10, None]])
        self.assertEqual(ch.call, "request")

    def test_X13_add_and_cut_a_wire_with_connectors(self):
        g = self.edit_game()
        ch = W.add_wire(g, ((0, 0), "decider-combinator", "out"), ((3, 0), "wooden-chest"), "red")
        op = F.ops_in(g.sent_of("edit")[-1])[0]
        self.assertEqual((op["op"], op["conn"], op["conn2"]),
                         ("wire", "combinator_output_red", "circuit_red"))
        self.assertEqual(ch.wires, (("red", ((0, 0), "decider-combinator"), ((3, 0), "wooden-chest")),))
        ch = W.cut_wire(g, ((0, 0), "small-electric-pole"), ((5, 0), "small-electric-pole"), "copper")
        op = F.ops_in(g.sent_of("edit")[-1])[0]
        self.assertEqual((op["op"], op["conn"]), ("cut", "pole_copper"))
        self.assertEqual(ch.call, "cut")
        with self.assertRaises(Misuse):
            W.add_wire(g, ((0, 0), "a"), ((1, 0), "b"), "blue")

    def test_X13_order_an_upgrade(self):
        g = self.edit_game(old="transport-belt")
        ch = W.upgrade(g, (0, 0), "transport-belt", "fast-transport-belt")
        op = F.ops_in(g.sent_of("edit")[-1])[0]
        self.assertEqual((op["op"], op["to"]), ("upgrade", "fast-transport-belt"))
        self.assertEqual(ch.changed, (((0, 0), "transport-belt", "name", "transport-belt",
                                       "fast-transport-belt"),))

    def test_X13_X16_a_call_the_game_refuses_changes_nothing_and_says_so(self):
        g = self.edit_game(r="gone")
        ch = W.turn(g, (2, 3), "transport-belt", 4)
        self.assertEqual(ch.changed, ())
        self.assertEqual([f.code for f in ch.findings], ["turn-gone"])

    def test_X13_queue_research(self):
        g = self.game(replies={"research": {"added": ["automation", "logistics"],
                                            "failed": ["nope (no such technology)"],
                                            "queue": ["automation", "logistics"]}})
        ch = W.research(g, ("logistics", "nope"))
        self.assertEqual(F.ops_in(g.sent_of("research")[-1]), ["logistics", "nope"])
        self.assertEqual(ch.changed, ((None, "research", "queue", None, "automation"),
                                      (None, "research", "queue", None, "logistics")))
        self.assertEqual([(f.code, f.where) for f in ch.findings], [("research-refused", "nope")])

    def test_X14_generic_lua_is_run_once_and_its_reply_kept(self):
        g = self.game(replies={"other": "42"})
        ch = W.lua(g, "rcon.print(6 * 7)")
        self.assertEqual(g.sent.count("rcon.print(6 * 7)"), 1)
        self.assertEqual((ch.call, ch.lines), ("game", ("42",)))

    def test_X15_lua_that_registers_a_handler_or_a_command_is_refused_before_it_is_sent(self):
        g = F.FakeGame()
        self.addCleanup(g.cleanup)
        for code in ("script.on_event(defines.events.on_tick, function() end)",
                     "commands.add_command('x', '', function() end)",
                     "remote.add_interface('x', {})", "script.on_nth_tick(60, f)"):
            with self.assertRaises(Misuse):
                W.lua(g, code)
        self.assertEqual(g.sent, [])

    def test_X16_every_named_call_is_logged_with_its_call_and_tick(self):
        g = self.game(tick=77, replies={"carry": {"ok": True, "name": "wooden-chest", "asked": 1,
                                                  "stock": 1, "reach": True, "inventory": 1}})
        W.turn(g, (0, 0), "transport-belt", 4)
        W.set_recipe(g, (0, 0), "assembling-machine-1", "iron-gear-wheel")
        W.set_request(g, (0, 0), "requester-chest", {"coal": 1})
        W.add_wire(g, ((0, 0), "wooden-chest"), ((1, 0), "wooden-chest"), "red")
        W.cut_wire(g, ((0, 0), "wooden-chest"), ((1, 0), "wooden-chest"), "red")
        W.upgrade(g, (0, 0), "transport-belt", "fast-transport-belt")
        W.research(g, "automation")
        W.lua(g, "rcon.print(1)")
        W.paste_entity(g, "wooden-chest", (0, 0), catalog=CAT)
        W.remove(g, area="0,0,1,1", catalog=CAT)
        W.decon(g, area="0,0,1,1", catalog=CAT)
        W.carry(g, (0, 0), "coal", 1)
        rows = g.log_rows()
        self.assertEqual([r["call"] for r in rows],
                         ["turn", "recipe", "request", "wire", "cut", "upgrade", "research", "game",
                          "paste", "remove", "decon", "carry"])
        for r in rows:
            self.assertEqual(r["tick"], 77)
            self.assertIn("args", r)
            self.assertIn("changed", r)

    def test_K17_every_write_call_has_its_action_word(self):
        self.assertEqual(set(W.ACTIONS), {"paste", "remove", "decon", "turn", "recipe",
                                          "request", "wire", "cut", "upgrade", "research",
                                          "carry", "game"})
        self.assertNotIn("place", W.ACTIONS)    # X12: one entity is a form of paste


# -- X18 robots carry items ---------------------------------------------------------------------------

def carried(**more):
    r = {"ok": True, "name": "stone-furnace", "x": 1.0, "y": 1.0, "d": 0, "inventory": 1,
         "asked": 5, "room": 50, "stock": 20, "reach": True, "had": 0}
    r.update(more)
    return r


class CarryTest(GameCase):
    def test_X18_the_call_sends_entity_item_count_way_inventory_and_slot(self):
        g = self.game(replies={"carry": carried()})
        W.carry(g, (1, 1), "coal", 5, "in", name="stone-furnace", inventory="fuel", slot=0)
        code = g.sent_of("carry")[-1]
        self.assertIn("local item, n, want, invname, way, slot = 'coal', 5, 'stone-furnace', "
                      "'fuel', 'in', 0", code)
        self.assertIn("local at = {1 + 0.5, 1 + 0.5}", code)

    def test_X18_without_an_inventory_or_slot_the_entity_kind_picks(self):
        g = self.game(replies={"carry": carried()})
        W.carry(g, (1, 1), "coal", 5)
        self.assertIn("= 'coal', 5, nil, nil, 'in', nil", g.sent_of("carry")[-1])

    def test_X18_X16_it_returns_what_it_asked_for_and_what_the_network_holds(self):
        g = self.game(replies={"carry": carried(asked=5, stock=20)})
        ch = W.carry(g, (1, 1), "coal", 5)
        self.assertEqual(ch.changed, (((1, 1), "stone-furnace", "carry in", (5, 20), ("coal", 5)),))
        self.assertEqual(ch.findings, ())
        self.assertEqual(ch.pasted, ())
        self.assertEqual(REC.load(g.folder).rows, ())       # it pastes nothing (X17)
        self.assertEqual(self.last_log(g)["call"], "carry")

    def test_X18_carry_out(self):
        g = self.game(replies={"carry": carried(name="wooden-chest", asked=10, stock=0)})
        ch = W.carry(g, (0, 0), "iron-plate", 10, "out")
        self.assertEqual(ch.changed[0][2], "carry out")
        self.assertEqual(ch.findings, ())      # the network's stock does not hold up an out

    def test_X18_a_short_room_a_short_network_and_no_roboport_are_warnings(self):
        g = self.game(replies={"carry": carried(asked=3, stock=1, reach=False)})
        ch = W.carry(g, (1, 1), "coal", 5)
        self.assertEqual(sorted(f.code for f in ch.findings),
                         ["carry-short", "carry-unreached", "carry-waits"])
        self.assertTrue(all(f.warning for f in ch.findings))
        self.assertEqual(ch.changed[0][3], (3, 1))

    def test_X18_a_request_the_game_refuses_is_a_finding_and_changes_nothing(self):
        g = self.game(replies={"carry": {"ok": False, "why": "nothing of the force stands at 1,1"}})
        ch = W.carry(g, (1, 1), "coal", 5)
        self.assertEqual(ch.changed, ())
        self.assertEqual([f.code for f in ch.findings], ["carry-refused"])
        self.assertIn("nothing of the force", ch.findings[0].msg)

    def test_X18_a_ghost_takes_the_request_on_its_insert_plan(self):
        g = self.game(replies={"carry": carried(ghost=True)})
        ch = W.carry(g, (1, 1), "coal", 5)
        self.assertIn("(ghost)", ch.lines[0])

    def test_X18_a_way_other_than_in_or_out_or_a_count_under_one_is_a_misuse(self):
        g = self.game()
        with self.assertRaises(Misuse):
            W.carry(g, (0, 0), "coal", 5, "sideways")
        with self.assertRaises(Misuse):
            W.carry(g, (0, 0), "coal", 0)
        self.assertEqual(g.sent, [])

    def test_X18_no_paste_makes_a_carry_request(self):
        g = self.game(free=False)
        W.paste(g, two(), catalog=CAT)
        self.assertEqual(g.sent_of("carry"), [])
        for code in g.sent:
            self.assertNotIn("item-request-proxy', position", code)


if __name__ == "__main__":
    unittest.main()
