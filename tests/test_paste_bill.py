"""A paste says what it lacks (X20, X21), against a fake link.

The game's side of the bill is ``fk/game/lua/bill.lua``, run inside the paste's own call; here
the paste's reply is scripted in the shape that Lua writes (``bill = [{i, q, n, h, t}]``) and the
tests check what the toolkit makes of it: the data a paste returns (``Changed.bill``), the line
``fk paste`` prints and the lines under the action in a play's table.
"""
import contextlib
import io
import os
import shutil
import tempfile
import unittest
from unittest import mock

from fk import cli
from fk.game import link, write as W
from fk.geom import Node
from fk.layout import InstRec, Layout, save
from fk.planner import record as R
from fk.planner.play import play
from tests import _fake_link as F
from tests._fake_planner import FakePlanner
from tests.test_game_read import CAT
from tests.test_game_write import paste_reply

#: what the game answers for a paste of 240 belts, 12 inserters and 3 assembling machines 2 onto
#: a network that holds 100 belts and 40 inserters, with automation-2 not researched
SHORT = [{"i": "transport-belt", "q": "normal", "n": 240, "h": 100},
         {"i": "inserter", "q": "normal", "n": 12, "h": 40},
         {"i": "assembling-machine-2", "q": "normal", "n": 3, "h": 0, "t": "automation-2"},
         {"i": "speed-module", "q": "rare", "n": 6, "h": 2}]
SHORT_LINE = ("paste base: short: transport-belt 240 of 100 held, speed-module@rare 6 of 2 held, "
              "assembling-machine-2 3 of 0 held")
RESEARCH_LINE = "paste base: needs research: assembling-machine-2 (automation-2)"
ENOUGH = [{"i": "transport-belt", "q": "normal", "n": 1, "h": 100},
          {"i": "wooden-chest", "q": "normal", "n": 1, "h": 1}]


def two(name="base"):
    """A layout of a chest and a belt (the reply says what the game counted for it)."""
    lay = Layout(name=name, node=Node(name), insts={"s": InstRec("s", "S", 0, 0)})
    return lay.with_entities(add=[lay.entity("s/c", "wooden-chest", 0, 0, None, ()),
                                  lay.entity("s/b", "transport-belt", 1, 0, 4, ())])


class PasteBill(unittest.TestCase):
    def game(self, cls=F.FakeGame, **kw):
        g = cls(**kw)
        self.addCleanup(g.cleanup)
        return g

    def test_X20_a_paste_of_ghosts_returns_its_bill_and_its_lines_name_what_is_short(self):
        g = self.game(replies={"paste": paste_reply(bill=SHORT)})
        ch = W.paste(g, two(), catalog=CAT)
        self.assertEqual(ch.bill, (("assembling-machine-2", 3, 0, "automation-2"),
                                   ("inserter", 12, 40, ""),
                                   ("speed-module@rare", 6, 2, ""),
                                   ("transport-belt", 240, 100, "")))
        self.assertEqual([r[0] for r in ch.short],
                         ["assembling-machine-2", "speed-module@rare", "transport-belt"])
        self.assertEqual(ch.lines[-2:], (SHORT_LINE, RESEARCH_LINE))
        # information, not a refusal: no finding, everything pasted, the bill in the log (X16)
        self.assertEqual((ch.findings, len(ch.pasted)), ((), 2))
        self.assertEqual(g.log_rows()[-1]["changed"]["bill"][0],
                         ["assembling-machine-2", 3, 0, "automation-2"])

    def test_X20_a_paste_that_lacks_nothing_has_no_such_line(self):
        g = self.game(replies={"paste": paste_reply(bill=ENOUGH)})
        ch = W.paste(g, two(), catalog=CAT)
        self.assertEqual(ch.bill, (("transport-belt", 1, 100, ""), ("wooden-chest", 1, 1, "")))
        self.assertEqual((ch.short, ch.lines),
                         ((), ("paste base: 2 ghosts built over 2 entities",)))

    def test_X20_X15_the_bill_is_counted_in_the_pastes_own_call(self):
        g = self.game(replies={"paste": paste_reply(bill=SHORT)})
        W.paste(g, two(), catalog=CAT)
        calls = [c for c in g.sent if F.kind_of(c) not in ("tick",)]
        self.assertEqual([F.kind_of(c) for c in calls], ["paste"])
        self.assertIn("res.bill = bill_rows()", calls[0])
        self.assertIn("f.logistic_networks[s.name]", calls[0])
        self.assertNotIn("storage.", calls[0].replace("storage.fk_bp = nil", ""))
        link.assert_safe(calls[0])
        # a bill the game could not read is a warning, and the paste stands
        g2 = self.game(replies={"paste": paste_reply(bill_err="no such filter")})
        ch = W.paste(g2, two(), catalog=CAT)
        self.assertEqual([(f.code, f.warning) for f in ch.findings], [("paste-bill", True)])
        self.assertEqual((ch.bill, len(ch.pasted)), ((), 2))

    def test_X20_where_building_is_free_a_paste_has_no_bill(self):
        g = self.game(free=True, replies={"paste": paste_reply(revived=2)})
        ch = W.paste(g, two(), catalog=CAT)
        self.assertIn("local FREE = true", g.sent_of("paste")[-1])
        self.assertIn("if not FREE then local okb", g.sent_of("paste")[-1])
        self.assertEqual((ch.bill, ch.lines), ((), ("paste base: 2 ghosts built over 2 entities",)))

    def test_X20_fk_paste_prints_what_is_short_and_a_plays_table_shows_it(self):
        tmp = tempfile.mkdtemp(prefix="fk-paste-bill-")
        self.addCleanup(shutil.rmtree, tmp, True)
        save(two(), os.path.join(tmp, "base.fkp"), CAT)
        # the command (K17): the lines the paste returned, printed
        g = self.game(replies={"paste": paste_reply(bill=SHORT)})
        out = io.StringIO()
        with mock.patch("fk.cli._game", return_value=g), contextlib.redirect_stdout(out):
            code = cli.main(["paste", os.path.join(tmp, "base.fkp"), "@0,0"])
        self.assertEqual(code, cli.OK)
        self.assertEqual(out.getvalue().splitlines()[-2:], [SHORT_LINE, RESEARCH_LINE])
        # the planner with `ghosts`: the action's lines in the play's table (K27), from the record
        p = self.game(FakePlanner, replies={"paste": paste_reply(bill=SHORT)})
        rec = play("p: paste base.fkp @0,0 ghosts\nend +10s", p, base_dir=tmp, capital=0)
        self.assertEqual(rec.actions[0].changed.short[0], ("assembling-machine-2", 3, 0,
                                                           "automation-2"))
        for record in (rec, R.from_rows(R.to_rows(rec))):
            lines = R.table(record)
            k = lines.index("  0h00m00s paste base.fkp @0,0 ghosts")
            self.assertEqual(lines[k + 2:k + 4], ("      " + SHORT_LINE.replace("base", "p"),
                                                   "      " + RESEARCH_LINE.replace("base", "p")))
        # the planner without `ghosts` builds at once: nothing short, nothing printed
        q = self.game(FakePlanner, replies={"paste": paste_reply(revived=2)})
        rec = play("p: paste base.fkp @0,0\nend +10s", q, base_dir=tmp, capital=0)
        self.assertFalse(any("short" in x or "needs research" in x for x in R.table(rec)))

    def test_X21_one_entity_pasted_as_a_ghost_returns_and_says_the_same(self):
        bill = [{"i": "assembling-machine-2", "q": "normal", "n": 1, "h": 0, "t": "automation-2"}]
        g = self.game(replies={"paste_entity": {"ok": True, "bill": bill}})
        ch = W.paste_entity(g, "assembling-machine-2", (4, 4), catalog=CAT)
        self.assertEqual(ch.bill, (("assembling-machine-2", 1, 0, "automation-2"),))
        self.assertEqual(ch.lines, (
            "paste assembling-machine-2: short: assembling-machine-2 1 of 0 held",
            "paste assembling-machine-2: needs research: assembling-machine-2 (automation-2)"))
        sent = g.sent_of("paste_entity")[-1]
        self.assertIn("bill_ghost(e)", sent)
        self.assertEqual(len([c for c in g.sent if F.kind_of(c) != "tick"]), 1)
        # an inserter the network holds: no line; built at once: no bill asked of the reply
        g2 = self.game(replies={"paste_entity": {"ok": True, "bill": [
            {"i": "inserter", "q": "normal", "n": 1, "h": 50}]}})
        ch = W.paste_entity(g2, "inserter", (0, 0), catalog=CAT)
        self.assertEqual((ch.bill, ch.lines), ((("inserter", 1, 50, ""),), ()))


if __name__ == "__main__":
    unittest.main()
