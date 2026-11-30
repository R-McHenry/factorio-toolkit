"""fkcore.spider and the fk-spider mod (4.0.36): the robots' body. The game side was measured on a
copy of the swarm's starter map and on the lab (docs/RELEASE-4.0.md, 4.0.36); these tests hold
the pure parts: the verbs' words, the Lua they send, the lines they print, and the sim's mod list."""
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fkcore import kickoff_setup, link, sim, spider  # noqa: E402

MOD_DIR = os.path.join(os.path.dirname(os.path.abspath(spider.__file__)), "mods", "fk-spider")


class ParseTest(unittest.TestCase):
    def test_go(self):
        fn, a, loc = spider.parse("go", ["s1", "10,-4.5", "20,0", "--wait", "30"])
        self.assertEqual(fn, "go")
        self.assertEqual(a, {"unit": "s1", "points": [[10.0, -4.5], [20.0, 0.0]], "path": False})
        self.assertEqual(loc["wait"], 30.0)
        fn, a, _ = spider.parse("go", ["s1", "5,5", "--path"])
        self.assertTrue(a["path"])
        with self.assertRaises(spider.SpiderError):
            spider.parse("go", ["s1", "5,5", "6,6", "--path"])     # the pathfinder lays the way
        with self.assertRaises(spider.SpiderError):
            spider.parse("go", ["s1", "five,5"])

    def test_requests_and_trash(self):
        fn, a, _ = spider.parse("request", ["s1", "medium-electric-pole=20", "inserter=10:10",
                                            "-coal", "--trash-unrequested", "on"])
        self.assertEqual(fn, "requests")
        self.assertEqual(a["items"], [{"item": "medium-electric-pole", "min": 20},
                                      {"item": "inserter", "min": 10, "max": 10},
                                      {"item": "coal", "drop": True}])
        self.assertTrue(a["trash_unrequested"])
        fn, a, _ = spider.parse("trash", ["s1", "wood", "stone"])
        self.assertEqual(a["items"], [{"item": "wood", "min": 0, "max": 0},
                                      {"item": "stone", "min": 0, "max": 0}])
        for bad in (["s1", "coal=5:2"], ["s1", "coal"], ["s1"]):
            with self.assertRaises(spider.SpiderError):
                spider.parse("request", bad)

    def test_hands(self):
        fn, a, _ = spider.parse("take", ["s1", "8,8", "construction-robot", "10"])
        self.assertEqual(a, {"unit": "s1", "x": 8.0, "y": 8.0, "item": "construction-robot",
                             "count": 10})
        fn, a, _ = spider.parse("put", ["s1", "0,0", "coal", "5", "--inventory", "chest", "--trash",
                                        "--entity", "wooden-chest"])
        self.assertEqual((a["inventory"], a["trash"], a["entity"]), ("chest", True, "wooden-chest"))
        for bad in (["s1", "8,8", "coal", "0"], ["s1", "8,8", "coal"]):
            with self.assertRaises(spider.SpiderError):
                spider.parse("take", bad)
        with self.assertRaises(spider.SpiderError):
            spider.parse("take", ["s1", "8,8", "coal", "1", "--trash"])   # put's flag

    def test_place_clear_ride(self):
        _, a, _ = spider.parse("place", ["s1", "roboport", "0,8", "--dir", "e"])
        self.assertEqual((a["item"], a["x"], a["y"], a["direction"]), ("roboport", 0.0, 8.0, 4))
        _, a, _ = spider.parse("clear", ["s1", "0,8", "--radius", "4"])
        self.assertEqual((a["x"], a["y"], a["radius"]), (0.0, 8.0, 4.0))
        _, a, _ = spider.parse("clear", ["s1"])
        self.assertNotIn("x", a)
        _, a, _ = spider.parse("board", ["s1", "30.5,-10.5"])
        self.assertEqual((a["x"], a["y"]), (30.5, -10.5))
        _, a, _ = spider.parse("launch", ["30.5,-10.5", "ride"])
        self.assertEqual((a["platform"], a["surface"]), ("ride", "nauvis"))
        _, a, _ = spider.parse("drop", ["ride", "0,0", "--with", "construction-robot=10,roboport=1"])
        self.assertEqual(a["with"], [{"item": "construction-robot", "count": 10},
                                     {"item": "roboport", "count": 1}])
        self.assertEqual(a["spiders"], 1)
        _, a, _ = spider.parse("deploy", ["vulcanus", "0,0", "--label", "v1"])
        self.assertEqual((a["surface"], a["label"]), ("vulcanus", "v1"))
        _, a, _ = spider.parse("grant", ["40,40", "--surface", "lab", "--force", "lab"])
        self.assertEqual((a["surface"], a["force"]), ("lab", "lab"))
        with self.assertRaises(spider.SpiderError):
            spider.parse("fly", [])

    def test_research_keeper(self):
        self.assertEqual(spider.parse("research", ["mining-productivity,steel-plate-productivity", "--min", "5"])[:2],
                         ("research", {"techs": ["mining-productivity", "steel-plate-productivity"], "min": 5}))
        self.assertEqual(spider.parse("research", ["--off"])[:2], ("research", {"off": True}))
        self.assertEqual(spider.parse("research", [])[:2], ("research", {}))
        for bad in (["--min", "9"], ["x", "--off"]):
            with self.assertRaises(spider.SpiderError):
                spider.parse("research", bad)
        out = spider.lines("research", {"ok": True, "keep": ["mining-productivity"], "min": 4,
                                         "queue": ["mining-productivity-3"], "current": "mining-productivity-3",
                                         "level": 5, "added": []})
        self.assertIn("keeps mining-productivity with at least 4 queued", out[0])

    def test_json_flag_is_local(self):
        fn, a, loc = spider.parse("state", ["s1", "--json"])
        self.assertEqual((fn, a, loc["json"]), ("state", {"unit": "s1"}, True))


class LuaTest(unittest.TestCase):
    def test_one_safe_line_through_the_remote_interface(self):
        for verb, rest in (("state", ["s1"]), ("go", ["s1", "1,2"]), ("take", ["s1", "1,2", "coal", "3"]),
                           ("drop", ["ride", "0,0"]), ("list", [])):
            fn, a, _ = spider.parse(verb, rest)
            text = spider.lua_call(fn, a)
            link.assert_safe(text)                         # nothing registered over RCON
            self.assertNotIn("\n", text)
            self.assertIn(f"remote.call('fk-spider', '{fn}', ", text)
            self.assertIn("remote.interfaces['fk-spider']", text)
            # the arguments travel as one JSON string the mod decodes
            payload = text.split(f"'{fn}', ", 1)[1].rsplit(")) end", 1)[0]
            self.assertEqual(json.loads(json.loads(payload)), a)

    def test_the_kit_step(self):
        text = kickoff_setup.LUA_SPIDER % kickoff_setup.q({"x": 14, "y": 4, "surface": 1,
                                                           "label": "kit-spider"})
        link.assert_safe(text)
        self.assertIn("remote.interfaces['fk-spider']", text)
        self.assertIn("count_entities_filtered{name = 'fk-spider'}", text)   # one free unit only


class LinesTest(unittest.TestCase):
    UNIT = {"name": "kit-spider", "surface": "nauvis", "position": {"x": 14, "y": 4.5},
            "health": 1000, "moving": False, "destinations": {}, "free_slots": 28,
            "cargo": {"construction-robot": 10, "roboport": 1}, "trash": {},
            "requests": [{"item": "wood", "min": 0, "max": 0}], "logistics": False,
            "robots": {"available": 10, "all": 10, "radius": 15, "charging": 0},
            "power": {"generator_kw": 750, "roboport_mj": 7.5, "roboport_max_mj": 35}}

    def test_state(self):
        out = spider.lines("state", {"ok": True, "unit": self.UNIT})
        self.assertEqual(out[0], "kit-spider: nauvis 14,4.5, standing, health 1000")
        self.assertEqual(out[1], "  cargo (28 slots free): 10 construction-robot, 1 roboport")
        self.assertIn("robots: 10 of 10 free, construction radius 15", out[2])
        self.assertIn("generator 750 kW, roboport buffer 7.5 of 35 MJ", out[3])
        self.assertIn("wood=trash", out[4])
        self.assertIn("research fk-spider", out[4])          # requests wait for vehicle logistics

    def test_failures_and_empty_tables(self):
        self.assertEqual(spider.lines("take", {"ok": False, "why": "too far"}),
                         ["spider take: too far"])
        self.assertEqual(spider.lines("list", {"ok": True, "units": {}}), ["no spiders in this game"])
        out = spider.lines("clear", {"ok": True, "ordered": 2, "by": {"cliff": 2},
                                     "cliff_explosives": 0})
        self.assertIn("cliff-explosives", out[1])
        self.assertEqual(spider.lines("landed", {"ok": True, "landed": {}, "paths": {}}),
                         ["landed: none yet"])


class ModTest(unittest.TestCase):
    def test_the_mod_is_whole(self):
        with open(os.path.join(MOD_DIR, "info.json"), encoding="utf-8") as fh:
            info = json.load(fh)
        self.assertEqual(info["name"], "fk-spider")
        self.assertEqual(info["factorio_version"], "2.1")
        for f in ("data.lua", "control.lua", os.path.join("locale", "en", "fk-spider.cfg")):
            self.assertTrue(os.path.exists(os.path.join(MOD_DIR, f)), f)
        with open(os.path.join(MOD_DIR, "control.lua"), encoding="utf-8") as fh:
            control = fh.read()
        # every verb the toolkit sends is a function of the interface
        for verb in spider.VERBS:
            fn, _a, _ = spider.parse(verb, {
                "state": ["s"], "stop": ["s"], "go": ["s", "1,1"], "request": ["s", "a=1"],
                "trash": ["s", "a"], "take": ["s", "1,1", "a", "1"], "put": ["s", "1,1", "a", "1"],
                "place": ["s", "a", "1,1"], "clear": ["s"], "board": ["s", "1,1"],
                "launch": ["1,1", "p"], "drop": ["p", "1,1"], "deploy": ["n", "1,1"],
                "grant": ["1,1"]}.get(verb, []))
            if fn != "install":
                self.assertIn(f"function I.{fn}(", control, fn)

    def test_the_sims_mod_list(self):
        run = tempfile.mkdtemp(prefix="fkspider-")
        src = tempfile.mkdtemp(prefix="fkspider-mod-")
        self.addCleanup(shutil.rmtree, run, True)
        self.addCleanup(shutil.rmtree, src, True)
        mod = os.path.join(src, "fk-spider")
        shutil.copytree(MOD_DIR, mod)
        s = sim.Sim(run)
        env = {"FK_PACK": ""}
        with mock.patch.dict(os.environ, env):
            os.environ.pop("FK_TOOLKIT_MODS", None)
            self.assertEqual(s._mods(), [])                   # not installed: Factorio's own
            os.makedirs(s.root, exist_ok=True)
            self.assertIn("wrote", spider.install(os.path.join(run, "game"))[0])
            self.assertIn("already", spider.install(os.path.join(run, "game"))[0])
            with mock.patch.object(sim, "toolkit_mod_dir", lambda n: os.path.join(src, n)):
                notes = s._mods()
                notes2 = s._mods()                            # again: the links are taken down
        self.assertEqual(notes, notes2)
        self.assertIn("fk-spider", notes[0])
        mods = os.path.join(s.write, "mods")
        with open(os.path.join(mods, "mod-list.json"), encoding="utf-8") as fh:
            on = {m["name"]: m["enabled"] for m in json.load(fh)["mods"]}
        # the headless default (every bundled mod on) and the spider
        self.assertTrue(all(on[n] for n in sim.BUILT_IN + sim.BUNDLED_21))
        self.assertTrue(on["fk-spider"])
        self.assertTrue(os.path.exists(os.path.join(mods, "fk-spider", "info.json")))
        self.assertTrue(os.path.exists(os.path.join(mod, "info.json")))   # the source stays
        with open(os.path.join(s.root, sim.TOOLKIT_MODS_FILE), "w", encoding="utf-8") as fh:
            fh.write("no-such-mod\n")
        with self.assertRaises(sim.SimError):
            s._mods()

    def test_spider_reads_go_through_a_play(self):
        self.assertTrue(sim.game_reads(["spider", "state", "s1"]))
        self.assertTrue(sim.game_reads(["spider", "list"]))
        self.assertFalse(sim.game_reads(["spider", "go", "s1", "1,1"]))


if __name__ == "__main__":
    unittest.main()
