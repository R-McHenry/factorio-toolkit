"""4.0.16: stock and material cost in the ordinary output (fkcore.material, fkcore.buildstock):
a build says its bill and the stock before it routes and again once covered, a paste says its
bill against the network's stock, and fk material turns a bill into plates and shares."""
import contextlib
import io
import json
import os
import shutil
import tempfile
import time
import unittest

from fkcore import apply as applymod, material
from fkcore import build as B, buildrun
from fkcore.catalog import Catalog

CAT = Catalog.load()

SHOP_FK = """\
fein = Chest<requester, item=iron-plate, rate=1/s> @(0, 5)
gear = Assembler<recipe=iron-gear-wheel>          @(3, 1)
gb   = Chest<provider>                            @(8, 0)
net in:  fein -> gear
net out: gear -> gb
"""
SHOP_SURFACE = """\
surface  mall
mode     lab
terrain  none
catalog  base
place gear = shop origin 0,0 rot 0 box 0,0 29,19
"""


def shop_build(game):
    """The shop's build: its stock said before the route and after the last cover."""
    d = B.read_surface(game, "mall", cat=CAT,
                       unread={"hand": "fast-inserter", "pole": "medium-electric-pole"})
    d = B.stop_on(d, "invariant")
    d = B.read_terrain(d, "none")
    d = B.elaborate(d)
    d = B.size(d)
    d = B.place(d)
    d = B.stock(d, "before_route")
    d = B.route(d, only="stale", effort="normal", ug=["yellow"])
    d = B.tier(d, "minimize", allow=["yellow"])
    d = B.cover_robots(d, "logistic")
    d = B.cover_power(d, pole="medium-electric-pole")
    d = B.stock(d, "after_cover")
    d = B.floorplan(d)
    d = B.checks(d)
    d = B.report_bom(d)
    return B.write_layout(d)



class FakeRcon:
    def __init__(self, reply):
        self.reply = reply
        self.sent = []

    def lua(self, body):
        self.sent.append(body)
        return json.dumps(self.reply)


class RawTest(unittest.TestCase):
    def test_items_go_down_their_recipes_to_plates(self):
        self.assertEqual(material.raw(CAT, "transport-belt"), {"iron-plate": 1.5})
        self.assertEqual(material.raw(CAT, "fast-inserter"),
                         {"iron-plate": 8.0, "copper-plate": 4.5})
        self.assertEqual(material.raw(CAT, "steel-chest"), {"steel-plate": 8.0})
        self.assertEqual(material.raw(CAT, "iron-ore"), {"iron-ore": 1.0})   # mined, not crushed

    def test_groups_are_what_the_item_places(self):
        self.assertEqual(material.group_of(CAT, "underground-belt"), "belts")
        self.assertEqual(material.group_of(CAT, "long-handed-inserter"), "inserters")
        self.assertEqual(material.group_of(CAT, "passive-provider-chest"), "chests")
        self.assertEqual(material.group_of(CAT, "iron-gear-wheel"), "iron-gear-wheel")
        self.assertEqual(material.item_of(CAT, "straight-rail"), "rail")


class SentenceTest(unittest.TestCase):
    BILL = {"transport-belt": 618, "fast-inserter": 26, "passive-provider-chest": 11}

    def test_the_share_sentence(self):
        text = material.share_text(material.breakdown(CAT, self.BILL), "the paste")
        self.assertTrue(text.startswith("the paste is 1,190 iron plates: 78% in belts, "
                                        "17% in inserters, 5% in chests"), text)
        self.assertIn("88 steel plates", text)

    def test_stock_is_said_in_what_it_holds(self):
        st = {"transport-belt": 700, "iron-plate": 500}
        text = material.stock_share_text(material.breakdown(CAT, st))
        self.assertEqual(text, "the network holds 1,550 iron plates' worth: 68% of it as belts, "
                               "32% as iron-plate")

    def test_bill_against_stock_says_need_have_and_short(self):
        st = material.Stock({"transport-belt": 700, "fast-inserter": 20}, 600, 1, "live")
        self.assertEqual(material.bill_text(self.BILL, st),
                         "bill[transport-belt=618/700 fast-inserter=26/20(-6) "
                         "passive-provider-chest=11/0(-11)]")
        self.assertEqual(material.short_text(self.BILL, st),
                         "short[passive-provider-chest=11 fast-inserter=6] 17 stay ghosts until "
                         "made or brought")
        ok = material.Stock({"transport-belt": 700, "fast-inserter": 30,
                             "passive-provider-chest": 11}, 600, 1, "live")
        self.assertIn("covers all 3 kinds read; the thinnest is passive-provider-chest (11 for "
                      "11, +0)", material.short_text(self.BILL, ok))

    def test_a_partial_read_says_what_it_did_not_read(self):
        st = material.Stock({"transport-belt": 700}, 600, 1, "out/avail.json", 60, partial=True)
        self.assertIn("fast-inserter=26/?", material.bill_text(self.BILL, st))
        self.assertNotIn("fast-inserter", material.short_text(self.BILL, st).split("]")[0])

    def test_made_shares(self):
        made = {"iron-plate": 24000, "transport-belt": 3000, "iron-gear-wheel": 5000,
                "inserter": 400}
        got = material.made_text(CAT, made, "1h00m")
        self.assertTrue(got[0].startswith("of the 24,000 iron plates made by 1h00m, 19% went "
                                          "into belts, 7% into inserters"), got)


class StockFileTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fkmat-")

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_none_then_saved_then_its_age(self):
        self.assertIsNone(material.last_stock(self.dir))
        material.save_stock(self.dir, material.Stock({"inserter": 5}, 1200, 1, "live"))
        st = material.last_stock(self.dir, now=time.time() + 600)
        self.assertEqual((st.get("inserter"), st.tick, st.partial), (5, 1200, False))
        self.assertIn("10 min old (out/stock.json, tick 1200)", st.where())

    def test_avail_json_is_a_partial_read(self):
        os.makedirs(os.path.join(self.dir, "out"))
        with open(os.path.join(self.dir, "out", "avail.json"), "w") as fh:
            json.dump({"tick": 9, "entities": [{"entity": "inserter", "item": "inserter",
                                                "stock": 7}]}, fh)
        st = material.last_stock(self.dir)
        self.assertTrue(st.partial)
        self.assertEqual(st.get("inserter"), 7)
        self.assertFalse(st.has("pipe"))


class PasteTest(unittest.TestCase):
    REPLY = {"tick": 3600, "networks": 1, "stock": {"transport-belt": 40, "inserter": 9},
             "ghosts": {"transport-belt": 50, "inserter": 4}, "upgrades": {"fast-inserter": 2}}

    def test_area_bill_reads_ghosts_upgrades_and_stock(self):
        bill, st = material.read_area_bill(FakeRcon(self.REPLY), "player", "nauvis",
                                           (0, 0, 10, 10))
        self.assertEqual(bill, {"transport-belt": 50, "inserter": 4, "fast-inserter": 2})
        self.assertEqual((st.get("transport-belt"), st.tick, st.source), (40, 3600, "live"))

    def test_an_apply_report_says_its_stock_after_its_head(self):
        rep = applymod.ApplyReport("nauvis", "player", False, (0, 0, 10, 10))
        applymod.area_bill(FakeRcon(self.REPLY), rep, CAT, "nauvis", "player", (0, 0, 10, 10))
        out = rep.lines()
        self.assertTrue(out[1].startswith("  bill[transport-belt=50/40(-10) inserter=4/9 "
                                          "fast-inserter=2/0(-2)] 56 ghosts in 3 kinds against "
                                          "the network now (tick 3600); short[transport-belt=10 "
                                          "fast-inserter=2] 12 stay ghosts"), out[1])
        self.assertTrue(out[2].startswith("  material: what robots build here is "), out[2])

    def test_a_failed_read_is_a_note(self):
        rep = applymod.ApplyReport("nauvis", "player", False, (0, 0, 10, 10))
        applymod.area_bill(FakeRcon({"error": "no force or surface"}), rep, CAT, "nauvis",
                           "player", (0, 0, 10, 10))
        self.assertEqual(rep.stock_lines, [])
        self.assertTrue(rep.notes[0].startswith("stock: not read"))

    def test_the_sim_paste_line_carries_the_stock_lines(self):
        from fkcore.sim import Sim
        rep = applymod.ApplyReport("nauvis", "player", False, (0, 0, 10, 10))
        applymod.area_bill(FakeRcon(self.REPLY), rep, CAT, "nauvis", "player", (0, 0, 10, 10))
        rep.pasted, rep.tick = 54, 3600
        got = Sim._said("base", 60, rep, False, None).split("\n")
        self.assertTrue(got[0].startswith("sim: paste base: 60 rows, 54 new ghosts"))
        self.assertTrue(got[1].startswith("  bill[transport-belt=50/40(-10)"))
        self.assertTrue(got[2].startswith("  material: "))


class BuildTest(unittest.TestCase):
    """The build says its bill and stock before route, and exactly once covered."""

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fkmatb-")
        for name, text in (("shop.fk", SHOP_FK), ("mall.surface", SHOP_SURFACE)):
            with open(os.path.join(self.dir, name), "w", encoding="utf-8") as fh:
                fh.write(text)

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def build(self):
        said = []
        got = buildrun.call(shop_build, self.dir, echo=said.append, resume=False)
        self.assertEqual(got.code, 0, said)
        return said

    def test_before_route_and_after_cover(self):
        said = self.build()
        at = {k: next(i for i, s in enumerate(said) if s.startswith(k) or k in s[:60])
              for k in ("stock before routing (gear)", "] route(", "] cover_power(",
                        "stock after routing and covering (gear)")}
        self.assertLess(at["stock before routing (gear)"], at["] route("])
        self.assertLess(at["] cover_power("], at["stock after routing and covering (gear)"])
        text = "\n".join(said)
        self.assertIn("3 of them new against the committed layout", text)
        self.assertIn("stock unread", text)
        self.assertIn("Estimate from the netlist: 2 nets", text)
        self.assertIn("material (estimate): what place laid new and every net routed anew "
                      "would be about", text)
        self.assertIn("  routed and covered: ", text)
        self.assertIn("  material: what this build adds is ", text)
        self.assertNotIn("against stock unread; stock unread", text)
        with open(os.path.join(self.dir, "out", "stock.txt"), encoding="utf-8") as fh:
            kept = fh.read()
        self.assertIn("stock before routing (gear)", kept)
        self.assertIn("stock after routing and covering (gear)", kept)

    def test_a_second_build_adds_nothing_and_reads_the_saved_stock(self):
        self.build()
        material.save_stock(self.dir, material.Stock({"inserter": 1, "transport-belt": 100},
                                                     60, 1, "live"))
        text = "\n".join(self.build())
        self.assertIn("0 new against the committed layout", text)
        self.assertIn("  material: the whole layout is ", text)
        self.assertNotIn("stock unread", text.split("stock after")[1].split("\n")[0])


class CommandTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fkmatc-")

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def run_main(self, *argv):
        from fkcore.__main__ import main
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = main(list(argv))
        return code, buf.getvalue()

    def test_a_bill_and_the_saved_stock(self):
        material.save_stock(self.dir, material.Stock({"transport-belt": 700,
                                                      "iron-plate": 500}, 60, 1, "live"))
        code, out = self.run_main("material", self.dir, "--bill",
                                  "transport-belt=618,fast-inserter=26", "--stock")
        self.assertEqual(code, 0)
        self.assertIn("this bill is 1,135 iron plates: 82% in belts, 18% in inserters", out)
        self.assertIn("bill[transport-belt=618/700 fast-inserter=26/0(-26)]", out)
        self.assertIn("short[fast-inserter=26]", out)
        self.assertIn("the network holds 1,550 iron plates' worth: 68% of it as belts", out)


if __name__ == "__main__":
    unittest.main()
