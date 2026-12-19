"""A forced paste (X10, X12, K15, R2; pass 35): ground is generated only when asked.

Offline, against the fake link: ``forced`` reaches the Lua text of a paste, a layout's and one
entity's; the paste Lua generates chunks only under ``FORCED``; a paste the game holds back
(ungenerated ground, not forced) pastes nothing and carries the error finding
``paste-ungenerated`` naming the chunks; one entity on ungenerated ground is ``paste-refused``
saying so; the plan word ``force`` and the command's ``--force`` reach ``forced``. Live:
tests/test_game_live_p35.py.
"""
import re
import unittest

from fk.game import write as W, link
from tests import _fake_link as F
from tests.test_game_write import GameCase, L, two, paste_reply
from tests.test_game_read import CAT
from tests.test_planner_play import PerformCase, BASE


def held(*chunks):
    return {"built": 0, "revived": 0, "failed": 0, "filled": 0, "marked": [], "refused": [],
            "unbuilt": [], "cliffs": [], "landfill": [], "ungenerated": len(chunks),
            "chunks": [list(c) for c in chunks], "held": True}


class ForcedLuaTest(GameCase):
    def test_X10_forced_reaches_the_paste_lua(self):
        for forced, want in ((False, "local FORCED = false"), (True, "local FORCED = true")):
            g = self.game()
            W.paste(g, two(), (10, 0, 0), forced=forced, catalog=CAT)
            self.assertIn(want, g.sent_of("paste")[-1])

    def test_X10_the_default_is_not_forced(self):
        g = self.game()
        W.paste(g, two(), catalog=CAT)
        self.assertIn("local FORCED = false", g.sent_of("paste")[-1])

    def test_X10_the_paste_lua_generates_only_when_forced_and_returns_before_the_import(self):
        text = link.lua_text("paste", SURFACE="'s'", FORCE="'f'", FREE="true", FORCED="false",
                             BP="'x'", AX=0, AY=0, X0=0, Y0=0, X1=1, Y1=1, ALSO="{}",
                             BILL=link.lua_text("bill"))
        gen = text.index("request_to_generate_chunks")
        hold = text.index("not FORCED")
        self.assertLess(hold, gen)                                  # held before any request
        self.assertLess(hold, text.index("import_stack"))           # and before anything is pasted
        self.assertNotIn("request_to_generate_chunks", text[:hold])

    def test_X12_forced_reaches_the_lua_of_one_entitys_paste(self):
        for forced, want in ((False, "local FORCED = false"), (True, "local FORCED = true")):
            g = self.game(free=True)
            W.paste_entity(g, "wooden-chest", (0, 0), forced=forced, catalog=CAT)
            code = g.sent_of("paste_entity")[-1]
            self.assertIn(want, code)
            self.assertLess(code.index("not FORCED"), code.index("request_to_generate_chunks"))


class HeldPasteTest(GameCase):
    def test_X10_R2_a_paste_onto_ungenerated_ground_pastes_nothing_and_says_so(self):
        g = self.game(free=True, replies={"paste": held((0, 0), (-1, 0))})
        ch = W.paste(g, two(), (10, 0, 0), name="p", catalog=CAT)
        self.assertEqual((ch.pasted, ch.removed, ch.ordered, ch.upgrading), ((), (), (), ()))
        self.assertEqual([f.code for f in ch.findings], ["paste-ungenerated"])
        f = ch.findings[0]
        self.assertFalse(f.warning)                                 # an error: the verdict counts it
        self.assertEqual(f.where, "p")
        self.assertIn("2 chunks", f.msg)
        self.assertIn("0,0 (tiles 0,0 to 31,31)", f.msg)
        self.assertIn("-1,0 (tiles -32,0 to -1,31)", f.msg)
        self.assertIn("nothing pasted, nothing generated", f.msg)
        self.assertIn("force", f.msg)
        row = self.last_log(g)
        self.assertEqual(row["call"], "paste")

    def test_X17_a_held_paste_leaves_the_record_alone(self):
        from fk.game import record as REC
        g = self.game(free=True, replies={"paste": held((0, 0))})
        W.paste(g, two(), catalog=CAT)
        self.assertEqual(REC.load(g.folder).rows, ())

    def test_X10_a_held_paste_clears_a_staged_blueprint(self):
        sim = F.storage_sim()
        g = self.game(free=True, replies={"paste": held((0, 0)), "other": sim})
        rows = [(f"s/c{i}", "wooden-chest", i, 0, None, ()) for i in range(400)]
        W.paste(g, L(*rows), catalog=CAT)
        self.assertIsNone(sim.state["bp"])

    def test_X10_a_forced_paste_that_still_misses_ground_is_reported_as_before(self):
        g = self.game(free=True, replies={"paste": paste_reply(ungenerated=1)})
        ch = W.paste(g, two(), forced=True, catalog=CAT)
        self.assertIn("paste-ungenerated", [f.code for f in ch.findings])
        self.assertTrue(ch.pasted)


class HeldEntityTest(GameCase):
    def test_X12_R2_an_entity_on_ungenerated_ground_is_refused_so(self):
        g = self.game(free=True, replies={"paste_entity": {"ok": False, "refused": True,
                                                     "ungenerated": True}})
        ch = W.paste_entity(g, "wooden-chest", (40, 70), catalog=CAT)
        self.assertEqual(ch.pasted, ())
        self.assertEqual([f.code for f in ch.findings], ["paste-refused"])
        self.assertFalse(ch.findings[0].warning)
        self.assertIn("not generated", ch.findings[0].msg)
        self.assertIn("chunk 1,2", ch.findings[0].msg)
        self.assertEqual(g.sent_of("other"), [])                    # no why call needed


class ForceWordTest(PerformCase):
    def test_K15_K17_the_plan_word_force_and_the_command_flag_reach_the_paste(self):
        for words, want in (("paste base.fkp @0,0", "false"), ("paste base.fkp @0,0 force", "true"),
                            ("paste base.fkp @0,0 ghosts --force", "true")):
            g = self.game()
            self.layout(g, "base.fkp", BASE)
            self.do(g, words)
            self.assertIn(f"local FORCED = {want}", self.lua_of(g, "paste"), words)

    def test_K15_K17_the_paste_of_an_entity_takes_force_beside_its_cell_and_direction(self):
        for words, want in (("paste iron-chest @1,1", "false"),
                            ("paste iron-chest @1,1 force", "true"),
                            ("paste inserter @1,1 4 --force", "true")):
            g = self.game()
            self.do(g, words)
            code = self.lua_of(g, "paste_entity")
            self.assertIn(f"local FORCED = {want}", code, words)
            if "inserter" in words:
                self.assertIsNotNone(re.search(r"direction = 4\b", code), code)


if __name__ == "__main__":
    unittest.main()
