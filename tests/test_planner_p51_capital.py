"""Capital reads in a play's record (K19, pass 51): raw counts of what the force owns, on their
own interval, on the fake planner of ``tests._fake_planner``."""
import json
import os
import unittest

import fk.api
from fk.planner import capital as CAP, record as R
from fk.planner.play import play
from tests._fake_planner import FakePlanner

M = 3600

KEYS = {"tick", "since", "seconds", "machines", "units", "infra", "items", "robots",
        "research"}
MACHINE_KEYS = {"name", "recipe", "energy", "count", "speed", "crafts", "run_s", "status",
                "modules"}


def reply(t):
    """A raw capital reply: two gear assemblers making 1 craft a second each (unit 7 only from
    the second minute on), a drill, a chest and a belt."""
    crafters = [[1, 5, t // 60, 0.75]]
    if t >= M:
        crafters.append([1, 7, (t - M) // 60, 0.75])
    return {"crafters": crafters,
            "groups": [{"name": "assembling-machine-2", "recipe": "iron-gear-wheel",
                        "energy": 0.5, "count": len(crafters), "status": {"working": len(crafters)},
                        "modules": []}],
            "units": [{"name": "electric-mining-drill", "type": "mining-drill", "count": 1,
                       "status": {"working": 1}, "modules": {"speed-module": 3}}],
            "infra": {"wooden-chest": 1, "inserter": 2},
            "items": {"chests": {"wooden-chest": {"iron-gear-wheel": t // 60}}, "belts": [],
                      "inputs": {"iron-plate": 4}, "outputs": [], "hands": {"iron-plate": 1},
                      "cargo": [], "ground": [], "other": []},
            "air": [], "ports": {"construction-robot": 10},
            "research": {"researched": ["b", "a"], "current": "", "progress": 0}}


def game(**kw):
    g = FakePlanner(capital=reply, **kw)
    g.states["start"] = 0
    return g


class CapitalShapeTest(unittest.TestCase):
    def setUp(self):
        self.g = game()
        self.addCleanup(self.g.cleanup)

    def test_K19_a_play_records_a_capital_read_at_start_each_minute_and_at_the_end(self):
        rec = play("end 3m\nwarn x", self.g)
        self.assertEqual([r["tick"] for r in rec.capital], [0, M, 2 * M, 3 * M])
        first, second = rec.capital[0], rec.capital[1]
        self.assertEqual(set(first), KEYS)
        self.assertEqual((first["since"], first["seconds"]), (None, None))
        self.assertIsNone(first["machines"][0]["crafts"])
        self.assertEqual((second["since"], second["seconds"]), (0, 60.0))
        m = second["machines"][0]
        self.assertEqual(set(m), MACHINE_KEYS)
        self.assertEqual((m["name"], m["recipe"], m["count"], m["speed"]),
                         ("assembling-machine-2", "iron-gear-wheel", 2, 0.75))
        # unit 5 made 60 since the last read; unit 7 is new and counts all its own (0)
        self.assertEqual(m["crafts"], 60)
        self.assertEqual(m["run_s"], 40.0)          # 60 crafts x 0.5 s / 0.75
        third = rec.capital[2]["machines"][0]
        self.assertEqual(third["crafts"], 120)
        self.assertEqual(rec.capital[2]["units"][0]["status"], {"working": 1})
        items = second["items"]
        self.assertEqual(list(items), list(CAP.PLACES))
        self.assertEqual(items["chests"], {"wooden-chest": {"iron-gear-wheel": 60}})
        self.assertEqual((items["belts"], items["hands"]), ({}, {"iron-plate": 1}))
        self.assertEqual(second["robots"], {"air": {}, "ports": {"construction-robot": 10}})
        self.assertEqual(second["research"], {"researched": ["a", "b"], "current": None,
                                              "progress": 0.0})

    def test_K19_run_s_is_capped_per_entity_at_the_seconds_between(self):
        g = game()
        g.capital_of = lambda t: dict(reply(t), crafters=[[1, 5, t // 6, 0.75]])   # 10/s
        rec = play("end 1m\nwarn x", g)
        self.assertEqual(rec.capital[1]["machines"][0]["run_s"], 60.0)

    def test_K19_the_capital_interval_is_a_play_option_and_0_is_none(self):
        rec = play("end 2m\nwarn x", self.g, capital=1800)
        self.assertEqual([r["tick"] for r in rec.capital], [0, 1800, M, 5400, 2 * M])
        g = game()
        rec = play("end 2m\nwarn x", g, capital=0)
        self.assertEqual((rec.capital, g.capitals), ((), []))

    def test_K19_with_capital_reads_off_a_play_is_the_play_it_was(self):
        a, b = game(), game()
        ra = play("end 3m\n[at 1m, a: game x=1]", a, capital=0)
        rb = play("end 3m\n[at 1m, a: game x=1]", b)
        self.assertEqual(a.runs, b.runs)
        self.assertEqual((ra.actions, ra.intervals, ra.views), (rb.actions, rb.intervals, rb.views))
        self.assertEqual([r for r in R.to_rows(rb) if r["row"] != "capital"], R.to_rows(ra))

    def test_K22_capital_rows_go_to_the_file_and_back_and_the_accessor_reads_them(self):
        path = os.path.join(self.g.folder, "play.jsonl")
        rec = play("end 2m\nwarn x", self.g, record=path)
        with open(path, encoding="utf-8") as f:
            kinds = [json.loads(x)["row"] for x in f]
        self.assertEqual(kinds.count("capital"), 3)
        back = R.load(path)
        self.assertEqual(back.capital, rec.capital)
        self.assertEqual(fk.api.capital_reads(path), list(rec.capital))
        self.assertEqual(fk.api.capital_reads(rec)[0]["tick"], 0)

    def test_K19_a_capital_read_that_fails_is_said_and_the_play_goes_on(self):
        g = game()
        g.capital_of = lambda t: (_ for _ in ()).throw(ValueError("boom"))
        said = []
        rec = play("end 1m\nwarn x", g, echo=said.append)
        self.assertEqual(rec.capital, ())
        self.assertTrue(any("capital read" in s and "boom" in s for s in said), said)
        self.assertEqual(len(rec.intervals), 2)

    def test_K20_the_capital_lua_names_no_item_and_only_reads(self):
        text = CAP.lua("lab", "lab")
        for name in ("iron", "copper", "plate", "gear"):
            self.assertNotIn(name, text)
        for write in ("script.on_", "commands.add", ".destroy", "create_entity", "insert(",
                      "storage", "set_recipe"):
            self.assertNotIn(write, text)


if __name__ == "__main__":
    unittest.main()
