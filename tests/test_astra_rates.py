"""Astra conditional projections and lane invariants."""
from pathlib import Path
import tempfile
import unittest

from fk.api import elaborate, rate_plan
from fk.game.swarm import obligations
from fk.layout import dumps, loads, InvariantError
from fk.report import Misuse
from tests.test_layout import CAT, lay
from tests.test_planner_p34_rate_plan import OVERBUILT, plan


class Conditional(unittest.TestCase):
    def test_X3_loom(self):
        from fk.game.reading import Seen, Reading
        from fk.game.inspection import closed_lanes
        l = lay(("link/a","transport-belt",19,5,12),
                ("link/b","underground-belt",18,5,0,{"ug":"in"}))
        r = Reading((15,0,21,8),0,"lab",l,
                    {"link/a":Seen(holds=(("lane2","logistic-science-pack",4),)), "link/b":Seen()})
        row, = closed_lanes(r)
        self.assertEqual((row["lane"],row["underground"]), ("R",(18,5)))
        self.assertEqual(row["held"],(("logistic-science-pack",4),))

    def test_K19_robot_cadence(self):
        from unittest.mock import patch
        from tests._fake_planner import FakePlanner
        from fk.planner.play import play
        samples = []
        with tempfile.TemporaryDirectory() as d:
            a = play("end 21s", FakePlanner(d),capital=0)
            with patch("fk.game.swarm.sample",side_effect=lambda g:g.tick()):
                b = play("end 21s", FakePlanner(d),capital=0,robot_ticks=300,on_robots=samples.append)
        self.assertEqual(samples,[0,300,600,900,1200,1260])
        self.assertEqual(a,b)

    def test_K37_record_preflight(self):
        from fk.cli import cmd_sim
        with tempfile.TemporaryDirectory() as folder:
            for ext in (".log",".jsonl"):
                p = Path(folder)/("trial"+ext)
                p.write_text("reserved")
                with self.assertRaisesRegex(Misuse,"already exists"):
                    cmd_sim(["run","1s","--folder",folder,"--record",
                             str(Path(folder)/"trial.jsonl"),"--new-record"])
                self.assertEqual(p.read_text(),"reserved")
                p.unlink()

    def test_I1_shared_hand(self):
        def make(name, net):
            return lay(("~plates/i2",name,0,0,4,{"net":net}),nets=("plates","circuits"))
        attr = "plates+circuits"
        x = loads(dumps(make("fast-inserter",attr),CAT))
        self.assertEqual(x.entities["~plates/i2"].attr("net"),attr)
        for name, net in [("transport-belt",attr),("inserter","plates|circuits"),
                          ("inserter","plates+missing"),("inserter","plates+")]:
            with self.assertRaises(InvariantError):
                dumps(make(name,net),CAT)

    def test_K24_finite(self):
        source = OVERBUILT.replace("RATE","1")
        key = ("s.take","iron-plate")
        _, base = plan(source)
        self.assertIsNone(base.depletion({key:20})[key])
        self.assertAlmostEqual(base.depletion({key:20},{key:1})[key],20)
        _, limited = plan(source,refill={key:1})
        self.assertAlmostEqual(limited.short[0][2],.5)
        self.assertEqual(limited.supplies[0][-1],1)
        with self.assertRaises(Misuse):
            plan(source,refill={key:-1})

    def test_K24_terminal_rates(self):
        for name, item in [("roboport","construction-robot"),("lab","automation-science-pack")]:
            with tempfile.TemporaryDirectory() as folder:
                p = Path(folder)
                (p/"entity.ent").write_text(name+" 0,0\n")
                (p/"t.fk").write_text(f'''import Chest from "machines.fk"
module Terminal box (-2,-2) (2,2) {{
  m = Literal<file="entity.ent"> @(0,0)
  port feed: in {item} @cells box (-1,-1) (1,1)
}}
stock = Chest @(0,0)
target = Terminal @(7,0)
net supply: stock.take -> target.feed rate=0.5/s
''')
                d = elaborate(str(p/"t.fk"))
                self.assertTrue(rate_plan(d).not_planned)
                result = rate_plan(d,terminal_rates={"target.feed":{item:.3}})
                self.assertFalse(result.not_planned)
                self.assertAlmostEqual(result.supplies[0][2],.3)
                self.assertAlmostEqual(result.demands[0][-1],.3)
                with self.assertRaises(Misuse):
                    rate_plan(d,terminal_rates={"target.feed":{"wrong":1}})

    def test_X1_X20_overlapping_networks(self):
        jobs = [dict(count=1,networks=[2,3]),dict(count=2,networks=[3,2]),dict(count=1,networks=[])]
        self.assertEqual(obligations(dict(item="pipe",jobs=jobs)),{(2,3):3,():1})
