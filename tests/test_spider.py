"""fkcore.spider (4.0.39): the robots' body, a vanilla spidertron driven with no mod, and the
research keeper on fk's side (fkcore.research_keep). The game side was measured on a copy of the
swarm's save (docs/RELEASE-4.0.md, 4.0.39); these tests hold the pure parts: the verbs' words, the
Lua they send, the lines they print, the keeper's file, and the hook in a play's minute."""
import json
import os
import re
import sys
import tempfile
import shutil
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fkcore import kickoff_setup, link, research_keep, sim, spider  # noqa: E402


class ParseTest(unittest.TestCase):
    def test_go(self):
        fn, a, loc = spider.parse("go", ["s1", "10,-4.5", "20,0", "--wait", "30"])
        self.assertEqual((fn, a), ("go", {"unit": "s1", "points": [[10.0, -4.5], [20.0, 0.0]]}))
        self.assertEqual(loc["wait"], 30.0)
        for bad in (["s1"], ["s1", "x,y"], ["s1", "1,1", "--path"]):
            with self.assertRaises(spider.SpiderError):
                spider.parse("go", bad)

    def test_requests_and_trash(self):
        fn, a, _ = spider.parse("request", ["s1", "iron-plate=50", "coal=10:20", "-wood",
                                            "--trash-unrequested", "on"])
        self.assertEqual(fn, "requests")
        self.assertEqual(a["items"], [{"item": "iron-plate", "min": 50}, {"item": "coal", "min": 10, "max": 20},
                                      {"item": "wood", "drop": True}])
        self.assertTrue(a["trash_unrequested"])
        fn, a, _ = spider.parse("trash", ["s1", "stone"])
        self.assertEqual(a["items"], [{"item": "stone", "min": 0, "max": 0}])
        with self.assertRaises(spider.SpiderError):
            spider.parse("request", ["s1", "coal=5:2"])

    def test_no_hands(self):
        # 4.0.39: the spider moves nothing by hand; its robots do
        for verb in ("take", "put", "place", "install", "landed"):
            self.assertNotIn(verb, spider.VERBS)
            with self.assertRaises(spider.SpiderError):
                spider.parse(verb, [])

    def test_area_ride_and_grant(self):
        self.assertEqual(spider.parse("clear", ["s1", "3,4", "--radius", "6"])[:2],
                         ("clear", {"unit": "s1", "x": 3.0, "y": 4.0, "radius": 6.0}))
        self.assertEqual(spider.parse("empty", ["s1"])[:2], ("empty", {"unit": "s1"}))
        self.assertEqual(spider.parse("equip", ["s1"])[:2], ("equip", {"unit": "s1"}))
        self.assertEqual(spider.parse("board", ["s1", "5,5"])[:2], ("board", {"unit": "s1", "x": 5.0, "y": 5.0}))
        self.assertEqual(spider.parse("launch", ["5,5", "ride"])[1]["platform"], "ride")
        a = spider.parse("drop", ["ride", "0,8", "--with", "roboport=1,construction-robot=20"])[1]
        self.assertEqual(a["with"], [{"item": "roboport", "count": 1}, {"item": "construction-robot", "count": 20}])
        self.assertEqual(spider.parse("deploy", ["vulcanus", "0,8", "--label", "v1"])[1]["label"], "v1")
        a = spider.parse("grant", ["14,4", "--label", "kit-spider", "--robots", "10"])[1]
        self.assertEqual((a["label"], a["robots"], a["surface"]), ("kit-spider", 10, "nauvis"))
        self.assertEqual(spider.parse("pods", [])[:2], ("pods", {}))

    def test_research_keeper_words(self):
        self.assertEqual(spider.parse("research", ["mining-productivity,steel-plate-productivity", "--min", "5"])[:2],
                         ("research", {"techs": ["mining-productivity", "steel-plate-productivity"], "min": 5}))
        self.assertEqual(spider.parse("research", ["--off"])[:2], ("research", {"off": True}))
        self.assertEqual(spider.parse("research", [])[:2], ("research", {}))
        for bad in (["--min", "9"], ["x", "--off"]):
            with self.assertRaises(spider.SpiderError):
                spider.parse("research", bad)

    def test_json_flag_is_local(self):
        fn, a, loc = spider.parse("state", ["s1", "--json"])
        self.assertEqual((fn, a, loc["json"]), ("state", {"unit": "s1"}, True))


class LuaTest(unittest.TestCase):
    def test_every_verb_is_a_function_and_safe(self):
        with open(spider.LIB, encoding="utf-8") as fh:
            lib = fh.read()
        self.assertNotIn("remote.", lib)
        self.assertNotIn("storage", re.sub(r"--[^\n]*", "", lib))   # nothing kept in the save
        samples = {"state": ["s"], "stop": ["s"], "equip": ["s"], "go": ["s", "1,1"],
                   "request": ["s", "a=1"], "trash": ["s", "a"], "clear": ["s"], "empty": ["s"],
                   "board": ["s", "1,1"], "launch": ["1,1", "p"], "drop": ["p", "1,1"],
                   "deploy": ["n", "1,1"], "grant": ["1,1"]}
        for verb in spider.VERBS:
            if verb == "research":
                continue
            fn, a, _ = spider.parse(verb, samples.get(verb, []))
            self.assertIn(f"function I.{fn}(", lib, fn)
            text = spider.lua_call(fn, a)
            link.assert_safe(text)                         # nothing registered over RCON
            self.assertIn(f"pcall(I.{fn}, ", text)
            payload = text.rsplit("helpers.json_to_table(", 1)[1].split("))\n", 1)[0]
            self.assertEqual(json.loads(json.loads(payload)), a)

    def test_the_kit_step(self):
        class R:
            def __init__(self, stands):
                self.sent, self.stands = [], stands

            def lua(self, text):
                self.sent.append(text)
                if "count_entities_filtered" in text and "pcall" not in text:
                    return str(self.stands)
                return json.dumps({"ok": True, "robots": 10,
                                   "unit": {"position": {"x": 14, "y": 4}}})
        r = R(0)
        self.assertEqual(kickoff_setup.spider_step(r), "kit-spider at 14,4 with 10 construction robots")
        self.assertIn('\\"robots\\":10', r.sent[1])
        link.assert_safe(r.sent[1])
        r = R(1)
        self.assertIn("already", kickoff_setup.spider_step(r))
        self.assertEqual(len(r.sent), 1)                   # one free unit only


class LinesTest(unittest.TestCase):
    UNIT = {"name": "kit-spider", "surface": "nauvis", "position": {"x": 14, "y": 4.5},
            "health": 3000, "moving": False, "destinations": {}, "free_slots": 78,
            "cargo": {"construction-robot": 10, "roboport": 1}, "trash": {}, "ammo": {},
            "requests": [{"item": "wood", "min": 0, "max": 0}], "logistics": True,
            "equipment": {"fission-reactor-equipment": 1, "personal-roboport-equipment": 2},
            "equipment_ghosts": {},
            "robots": {"available": 10, "all": 10, "radius": 15, "charging": 0},
            "power": {"generator_kw": 750, "roboport_mj": 7.5, "roboport_max_mj": 70}}

    def test_state(self):
        out = spider.lines("state", {"ok": True, "unit": self.UNIT})
        self.assertEqual(out[0], "kit-spider: nauvis 14,4.5, standing, health 3000")
        self.assertEqual(out[1], "  cargo (78 slots free): 10 construction-robot, 1 roboport")
        self.assertIn("robots: 10 of 10 free, construction radius 15", out[2])
        self.assertIn("2 personal-roboport-equipment, 1 fission-reactor-equipment", out[3])
        self.assertIn("generator 750 kW, roboport buffer 7.5 of 70 MJ", out[4])
        self.assertEqual(out[5], "  requests: wood=trash")

    def test_failures_and_empty_tables(self):
        self.assertEqual(spider.lines("empty", {"ok": False, "why": "no landed pod"}),
                         ["spider empty: no landed pod"])
        self.assertEqual(spider.lines("list", {"ok": True, "units": {}}), ["no spiders in this game"])
        self.assertEqual(spider.lines("pods", {"ok": True, "pods": {}}), ["no landed pods"])
        out = spider.lines("clear", {"ok": True, "ordered": 2, "by": {"cliff": 2}, "cliff_explosives": 0})
        self.assertIn("cliff-explosives", out[1])
        out = spider.lines("research", {"ok": True, "keep": ["mining-productivity"], "min": 4,
                                        "queue": ["mining-productivity-3"], "current": "mining-productivity-3",
                                        "level": 5, "added": [], "missing": {}})
        self.assertIn("keeps mining-productivity with at least 4 queued", out[0])


class ResearchKeepTest(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="fkkeep-")
        self.addCleanup(shutil.rmtree, self.root, True)

    def test_the_file(self):
        self.assertIsNone(research_keep.load(self.root))
        self.assertIsNone(research_keep.save(self.root, minimum=5))        # no techs: still off
        cfg = research_keep.save(self.root, ["mining-productivity"])
        self.assertEqual(cfg, {"techs": ["mining-productivity"], "min": 4})
        self.assertEqual(research_keep.save(self.root, minimum=6)["min"], 6)
        self.assertEqual(research_keep.load(self.root)["techs"], ["mining-productivity"])
        self.assertIsNone(research_keep.save(self.root, off=True))
        self.assertFalse(os.path.exists(research_keep.path(self.root)))

    def test_the_lua_and_the_minute(self):
        text = research_keep.lua({"techs": ["a", "b"], "min": 3})
        link.assert_safe(text)
        self.assertIn("f.add_research(pick)", text)
        payload = text.split("helpers.json_to_table(", 1)[1].split(")\n", 1)[0]
        self.assertEqual(json.loads(json.loads(payload)), {"techs": ["a", "b"], "min": 3})

        class S:
            root = self.root
            calls = []

            def lua(self, text):
                self.calls.append(text)
                return json.dumps({"ok": True, "added": ["a"], "queue": ["x", "a"]})
        said = []
        s = S()
        self.assertIsNone(research_keep.each_minute(s, said.append))       # off: no game call
        self.assertEqual(s.calls, [])
        research_keep.save(self.root, ["a"], 3)
        research_keep.each_minute(s, said.append)
        self.assertEqual(len(s.calls), 1)
        self.assertEqual(said, ["research keeper: queued a (queue 2)"])
        # a play's minute calls it, and a failure is a line, never a stop
        with mock.patch.object(research_keep, "each_minute", side_effect=link.LinkError("down")):
            said.clear()
            sim._keep_research(s, said.append)
        self.assertEqual(said, ["research keeper: down"])


class SimTest(unittest.TestCase):
    def test_spider_reads_go_through_a_play(self):
        self.assertTrue(sim.game_reads(["spider", "state", "s1"]))
        self.assertTrue(sim.game_reads(["spider", "list"]))
        self.assertTrue(sim.game_reads(["spider", "pods"]))
        self.assertFalse(sim.game_reads(["spider", "go", "s1", "1,1"]))

    def test_no_toolkit_mods(self):
        self.assertFalse(hasattr(sim, "TOOLKIT_MODS"))
        here = os.path.dirname(os.path.abspath(spider.__file__))
        self.assertFalse(os.path.exists(os.path.join(here, "mods", "fk-spider")))


if __name__ == "__main__":
    unittest.main()
