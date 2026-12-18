"""A later layout that upgrades in place (SPEC: X10, X11, X17, K16, K19; B18 for the planner's api).

A paste of assembling-machine-2 where a paste pasted assembling-machine-1 (a red belt where a
yellow one stood) pastes no ghost and orders nothing out: the game marks the old one for upgrade
and robots swap it. So the old one is not "dropped" by the new layout (``decon --dropped`` and
``remove --dropped`` leave it to the swap), and ``built:NAME`` of such a paste holds once the
upgrades are done, not at once. Repro: the story's ``repro/upgrade/plan.txt``.
"""
import os
import unittest

import fk.api as api
from fk.game import record as REC, write as W
from fk.game.swaps import upgrades_in_place
from fk.game.write import Changed
from fk.geom import Node
from fk.layout import InstRec, Layout, save as save_layout
from fk.planner import conditions as C
from fk.planner.play import Play, play
from fk.report import Misuse
from tests import _fake_link as F
from tests._fake_planner import FakePlanner
from tests.test_game_read import CAT, at

M = 3600
AM1, AM2 = "assembling-machine-1", "assembling-machine-2"
GEAR = (("recipe", "iron-gear-wheel"),)
INSTS = {"s": InstRec("s", "S", 0, 0)}


def L(*rows, name="b"):
    lay = Layout(name=name, node=Node(name or "x"))
    return lay.with_entities(add=[lay.entity(*r) for r in rows])


def pasted(by, tick, *rows):
    return Changed(call="paste", tick=tick, pasted=tuple(rows), by=by)


class Swaps(unittest.TestCase):
    def test_X10_a_tier_of_one_group_and_box_swaps_in_place(self):
        for a, b in ((AM1, AM2), (AM2, "assembling-machine-3"),
                     ("transport-belt", "fast-transport-belt"),
                     ("underground-belt", "fast-underground-belt"), ("splitter", "fast-splitter"),
                     ("inserter", "fast-inserter"), ("wooden-chest", "iron-chest"),
                     ("stone-furnace", "steel-furnace")):
            self.assertTrue(upgrades_in_place(a, b, CAT), (a, b))
            self.assertTrue(upgrades_in_place(b, a), (b, a))

    def test_X10_another_kind_box_or_group_is_no_swap(self):
        for a, b in (("transport-belt", "underground-belt"), ("transport-belt", "splitter"),
                     ("inserter", "long-handed-inserter"), ("wooden-chest", "stone-furnace"),
                     ("stone-furnace", "electric-furnace"), (AM1, AM1), (AM1, "no-such-thing")):
            self.assertFalse(upgrades_in_place(a, b, CAT), (a, b))


class RecordTakesTheSwap(unittest.TestCase):
    def test_X17_a_row_upgraded_in_place_is_taken_over_by_the_new_one(self):
        rec = REC.update(REC.Record(), pasted("a", 1, ((0, 0), AM1, "m"),
                                              ((5, 0), "wooden-chest", "c")))
        rec = REC.update(rec, pasted("b", 2, ((0, 0), AM2, "m")))
        self.assertIsNone(rec.at((0, 0), AM1))
        self.assertEqual(rec.at((0, 0), AM2).by, "b")
        self.assertIsNotNone(rec.at((5, 0), "wooden-chest"))

    def test_X17_another_name_on_the_cell_keeps_its_row(self):
        rec = REC.update(REC.Record(), pasted("a", 1, ((0, 0), "transport-belt", "~n/b")))
        rec = REC.update(rec, pasted("b", 2, ((0, 0), "underground-belt", "~n/u")))
        self.assertIsNotNone(rec.at((0, 0), "transport-belt"))

    def test_X11_an_entity_the_layout_upgrades_in_place_is_not_dropped(self):
        rec = REC.Record((REC.Row((0, 0), AM1, "m", None, "a", 1),
                          REC.Row((4, 0), "transport-belt", "~n/b", "n", "a", 1),
                          REC.Row((5, 0), "wooden-chest", "c", None, "a", 1)))
        b = L(("m", AM2, 0, 0, None, GEAR), ("~n/b", "fast-transport-belt", 4, 0, 0, ()))
        self.assertEqual([(r.cell, r.name) for r in REC.dropped(rec, b, of="a")],
                         [((5, 0), "wooden-chest")])

    def test_X11_an_entity_replaced_by_another_kind_is_still_dropped(self):
        rec = REC.Record((REC.Row((4, 0), "transport-belt", "~n/b", "n", "a", 1),))
        b = L(("~n/u", "underground-belt", 4, 0, 0, (("ug", "in"),)))
        self.assertEqual([(r.cell, r.name) for r in REC.dropped(rec, b, of="a")],
                         [((4, 0), "transport-belt")])


class DeconLeavesTheSwap(unittest.TestCase):
    def game(self, **kw):
        g = F.FakeGame(**kw)
        self.addCleanup(g.cleanup)
        return g

    def test_X11_decon_and_remove_dropped_leave_what_the_layout_upgrades(self):
        for fn in (W.decon, W.remove):
            g = self.game()
            REC.save(REC.Record((REC.Row((0, 0), AM1, "m", None, "a", 1),
                                 REC.Row((5, 0), "wooden-chest", "c", None, "a", 1))), g.folder)
            fn(g, dropped_from=L(("m", AM2, 0, 0, None, GEAR)), of="a", catalog=CAT)
            self.assertEqual(F.ops_in(g.sent_of("remove")[-1]),
                             {"entities": [{"name": "wooden-chest", "x": 5, "y": 0}]}, fn)


class PasteSaysWhatItMarked(unittest.TestCase):
    def game(self, **kw):
        g = F.FakeGame(**kw)
        self.addCleanup(g.cleanup)
        return g

    def reply(self):
        r = at(AM1, (0, 0))
        return {"built": 0, "revived": 0, "failed": 0, "filled": 0, "marked": [],
                "upgrading": [{"n": AM1, "x": r["x"], "y": r["y"], "d": 0, "to": AM2}]}

    def test_X10_a_ghost_paste_lists_what_it_marked_for_upgrade(self):
        g = self.game(replies={"paste": self.reply()})
        ch = W.paste(g, L(("m", AM2, 0, 0, None, GEAR)), catalog=CAT)
        self.assertEqual(ch.upgrading, (((0, 0), AM1, AM2),))
        self.assertEqual((ch.ordered, ch.removed), ((), ()))
        self.assertTrue(any("marked for upgrade" in x for x in ch.lines))
        self.assertEqual(g.log_rows()[-1]["changed"]["upgrading"], [[[0, 0], AM1, AM2]])

    def test_X10_a_free_paste_swaps_at_once_and_lists_nothing_waiting(self):
        g = self.game(free=True, replies={"paste": self.reply()})
        ch = W.paste(g, L(("m", AM2, 0, 0, None, GEAR)), catalog=CAT)
        self.assertEqual(ch.upgrading, ())

    def test_X10_the_paste_lua_reports_only_its_own_marks(self):
        g = self.game(replies={"paste": self.reply()})
        W.paste(g, L(("m", AM2, 0, 0, None, GEAR)), catalog=CAT)
        code = g.sent_of("paste")[-1]
        self.assertIn("to_be_upgraded = true", code)
        self.assertIn("before[e.unit_number]", code)
        self.assertIn("res.upgrading", code)


class BuiltWaitsForTheUpgrade(unittest.TestCase):
    def drive(self, gone_at):
        """A play of ``b: paste`` that marked AM1 at 0,0 for upgrade; the old machine stands
        until ``gone_at``."""
        p = Play("b: paste b.fkp @0,0 ghosts\n[when built b, warn built]", 0)
        acted = []

        def act(a):
            acted.append((now[0], a.text))
            return Changed(call="paste", pasted=(((0, 0), AM2, "m"),),
                           upgrading=(((0, 0), AM1, AM2),))

        def read():
            old = now[0] < gone_at
            return C.Look(standing_cells=frozenset({((0, 0), AM1 if old else AM2)}))
        now = [0]
        for t in range(0, 10 * M, 600):
            now[0] = t
            if p.look(t, read, act):
                break
        return p, acted

    def test_K16_built_holds_once_the_old_name_is_gone_from_its_cell(self):
        p, acted = self.drive(3 * M)
        self.assertEqual([t for t, x in acted if x == "warn built"], [3 * M])

    def test_K16_K18_the_paste_row_says_when_its_upgrades_were_done(self):
        p, _a = self.drive(2 * M)
        self.assertEqual(p.actions[0].built, 2 * M)

    def test_K16_what_waits_on_an_upgrade_is_read_at_each_look(self):
        p = Play("b: paste b.fkp @0,0 ghosts\n[when built b, warn built]", 0)
        p.look(0, lambda: C.Look(standing_cells=frozenset({((0, 0), AM1)})),
               lambda a: Changed(call="paste", pasted=(((0, 0), AM2, "m"),),
                                 upgrading=(((0, 0), AM1, AM2),)))
        self.assertIn(((0, 0), AM1), p.pending_built())

    def test_K8_a_checkpoint_keeps_what_a_paste_marked(self):
        p = Play("b: paste b.fkp @0,0 ghosts\n[when built b, warn built]", 0)
        p.look(0, lambda: C.Look(standing_cells=frozenset({((0, 0), AM1)})),
               lambda a: Changed(call="paste", pasted=(((0, 0), AM2, "m"),),
                                 upgrading=(((0, 0), AM1, AM2),)))
        q = Play("b: paste b.fkp @0,0 ghosts\n[when built b, warn built]", 0)
        q.restore(p.snapshot())
        self.assertEqual(q.names["b"].upgrading, frozenset({((0, 0), AM1)}))


class ThePlanOfTheRepro(unittest.TestCase):
    """The story's plan on a fake planner: a pastes AM1; b (ghosts) only marks it for upgrade; the
    robots swap it at 2 minutes; `decon --dropped b` then orders nothing out."""

    def test_X11_K16_the_machine_is_upgraded_not_taken_away(self):
        r = at(AM1, (0, 0))

        def dump(t):
            name = AM1 if t < 2 * M else AM2
            return F.dump(at(name, (0, 0), bp={"recipe": "iron-gear-wheel"}), tick=t)
        free = {"built": 1, "revived": 1, "failed": 0, "filled": 0, "marked": []}
        marks = dict(free, upgrading=[{"n": AM1, "x": r["x"], "y": r["y"], "d": 0, "to": AM2}])
        g = FakePlanner(dump=dump, replies={"paste": F.Queue([free, marks])})
        g.states["start"] = 0
        self.addCleanup(g.cleanup)
        for n, name in (("a.fkp", AM1), ("b.fkp", AM2)):
            lay = Layout(name=n[0], node=Node("x"), insts=INSTS)
            lay = lay.with_entities(add=[lay.entity("s/m", name, 0, 0, None, GEAR)])
            save_layout(lay, os.path.join(g.folder, n), CAT)
        text = ("from start\n[ a: paste a.fkp @0,0\n  b: paste b.fkp @0,0 ghosts\n"
                "  when built:b\n  d: decon --dropped b.fkp @0,0\n  stop \"look\" ]")
        rec = play(text, g, base_dir=g.folder)
        rows = {r.name: r for r in rec.actions if r.name}
        self.assertEqual(rows["b"].built, 2 * M)
        self.assertEqual(rows["d"].started, 2 * M)
        ops = F.ops_in(g.sent_of("remove")[-1])
        self.assertNotIn(AM1, [e["name"] for e in ops["entities"]])
        self.assertEqual(REC.load(g.folder).at((0, 0), AM2).by, "b")
        self.assertIsNone(REC.load(g.folder).at((0, 0), AM1))


class PlannerApi(unittest.TestCase):
    """B18: a script plays a plan and reads its record through fk.api alone."""

    def test_B18_the_planner_names_are_in_the_api(self):
        for n in ("start_planner", "attach_planner", "parse_plan", "read_plan", "play",
                  "read_record", "compare_plays", "record_table", "Plan", "PlanError",
                  "PlannerGame", "PlayRecord", "ActionRow", "IntervalRow", "ViewRow",
                  "PlayComparison"):
            self.assertIn(n, api.__all__, n)

    def test_K19_the_interval_is_a_parameter(self):
        g = FakePlanner()
        g.states["start"] = 0
        self.addCleanup(g.cleanup)
        rec = api.play(api.parse_plan("end 1m\nwarn x"), g, interval=600)
        self.assertEqual([r.tick for r in rec.intervals], [t * 600 for t in range(7)])

    def test_K19_the_default_interval_is_a_game_minute(self):
        g = FakePlanner()
        self.addCleanup(g.cleanup)
        rec = api.play("end 3m\nwarn x", g)
        self.assertEqual([r.tick for r in rec.intervals], [0, M, 2 * M, 3 * M])

    def test_K19_an_interval_below_one_tick_is_a_misuse(self):
        g = FakePlanner()
        self.addCleanup(g.cleanup)
        with self.assertRaises(Misuse):
            api.play("end 1m\nwarn x", g, interval=0)

    def test_K22_a_saved_record_reads_back_through_the_api(self):
        g = FakePlanner()
        self.addCleanup(g.cleanup)
        path = os.path.join(g.folder, "record.json")
        rec = api.play("end 2m\nwarn x", g, record=path, interval=1800)
        back = api.read_record(path)
        self.assertEqual([r.tick for r in back.intervals], [r.tick for r in rec.intervals])
        self.assertEqual(api.compare_plays(rec, back).findings, ())
        self.assertTrue(api.record_table(back))

    def test_K5_read_plan_refuses_a_wait_nothing_waits_on(self):
        g = FakePlanner()
        self.addCleanup(g.cleanup)
        path = os.path.join(g.folder, "p.txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write("when made plate >= 1\n")
        with self.assertRaises(api.PlanError):
            api.read_plan(path)


if __name__ == "__main__":
    unittest.main()
