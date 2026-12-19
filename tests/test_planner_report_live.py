"""What a running game and a play report, on one real planner (K32-K37).

- K32: the alerts are read from what stands, and ``fk alerts`` prints each kind with its names and
  cells.
- K33: a play's rows hold the electric networks' power, the pollution and the evolution.
- K34: the conditions on robots, free stock, a machine's finished crafts and a spidertron.
- K35: a research queue skips what is researched and takes a name without its level as its next
  level.
- K36: a play in a process of its own: status, a second play refused, stop.
- K37: the table of a play that has not ended.

One kickoff planner for the class, about 40 s: skipped unless env ``FK_FACTORIO`` names the
game's executable and ``FK_LIVE=1``. The commands are the ones a player types.
"""
import contextlib
import io
import os
import shutil
import tempfile
import time
import unittest

from fk import cli
from fk.planner import game as pgame
from fk.planner import record as prec

EXE = os.environ.get("FK_FACTORIO", "")
LIVE = bool(os.environ.get("FK_LIVE")) and os.path.exists(EXE)
SPIDER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                      "fk", "library", "spider.lua")

# what the alerts are read from: a machine no pole reaches, a burner with no fuel, a lab, a ghost
# far from every roboport and a ghost whose item no network holds
MADE = (
    "local s, f = game.surfaces.nauvis, 'player' "
    "local a = s.create_entity{name = 'assembling-machine-1', position = {40.5, 40.5}, force = f} "
    "a.set_recipe('iron-gear-wheel') "
    "s.create_entity{name = 'burner-mining-drill', position = {46, 40}, force = f} "
    "s.create_entity{name = 'lab', position = {30.5, 30.5}, force = f} "
    "s.create_entity{name = 'entity-ghost', inner_name = 'iron-chest', "
    "position = {150.5, 150.5}, force = f} "
    "s.create_entity{name = 'entity-ghost', inner_name = 'laser-turret', "
    "position = {10.5, 2.5}, force = f} rcon.print('made')")

PLAN = """[
  when robots construction idle >= 1 and free transport-belt >= 100 and finished @40,40 >= 0
  warn "stock and robots"
  when alert no-fuel burner-mining-drill
  warn "the drill has no fuel"
  when arrived kit-spider
  warn "the spider is there"
]
end +2m
"""


@unittest.skipUnless(LIVE, "a real game: set FK_FACTORIO to factorio.exe and FK_LIVE=1")
class LiveReport(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        from fk.game.server import game_root
        os.makedirs(game_root(), exist_ok=True)
        cls.folder = tempfile.mkdtemp(prefix="tests-report-", dir=game_root())
        cls.game = pgame.start(cls.folder, kickoff=True, factorio=EXE)
        assert cls.game.lua(MADE).strip() == "made"

    @classmethod
    def tearDownClass(cls):
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                cli.main(["sim", "stop", "--folder", cls.folder])       # a play, if one runs
            if pgame.running(cls.folder) is not None:
                pgame.attach(cls.folder, factorio=EXE).stop()
        finally:
            gone = pgame.running(cls.folder) is None
            for _ in range(20 if gone else 0):
                shutil.rmtree(cls.folder, ignore_errors=True)
                if not os.path.exists(cls.folder):
                    break
                time.sleep(0.25)
            assert gone, f"the planner of {cls.folder} still runs"

    def fk(self, *words):
        """An fk command on the class's folder: its exit code and what it printed."""
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            try:
                code = cli.main(list(words) + ["--folder", self.folder])
            except SystemExit as e:
                code = e.code
        return code, out.getvalue()

    def plan(self, name, text):
        path = os.path.join(self.folder, name + ".plan")
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path

    def test_K32_the_alerts_are_read_from_what_stands(self):
        code, out = self.fk("alerts", "--sim")
        self.assertEqual(code, cli.FOUND, out)
        for part in ("no-power", "assembling-machine-1 1 @40,40", "lab 1 @30,30",
                     "no-fuel 1", "burner-mining-drill 1 @46,40",
                     "out-of-reach 1", "iron-chest 1 @150,150",
                     "no-material 1", "laser-turret 1 @11,3", "no-research 1"):
            self.assertIn(part, out)

    def test_K33_a_plays_rows_hold_power_pollution_and_evolution(self):
        code, out = self.fk("sim", "run", "2m", "--record", "two")
        self.assertEqual(code, cli.OK, out)
        rec = prec.load(os.path.join(self.folder, "plays", "two.jsonl"))
        row = rec.intervals[-1]
        self.assertTrue(row.power, row)
        net = next(iter(row.power.values()))
        self.assertGreater(net["made"], 0)                 # the kit's solar panels
        self.assertTrue(0 <= net["met"] <= 1, net)
        self.assertIsInstance(row.pollution, float)
        self.assertTrue(0 <= row.evolution <= 1, row.evolution)
        code, out = self.fk("sim", "table", "two", "--items", "power,pollution,evolution")
        self.assertEqual(code, cli.OK, out)
        for word in ("power made", "power used", "met", "pollution", "evolution"):
            self.assertIn(word, out.splitlines()[0])

    def test_K34_conditions_on_robots_free_stock_crafts_and_a_spidertron(self):
        code, out = self.fk("game", "--sim", "--file", SPIDER, "go", "40,4")
        self.assertIn('"ok":true', out)
        code, out = self.fk("game", "--sim", "--file", SPIDER, "state")
        self.assertIn('"arrived":false', out)
        code, out = self.fk("sim", "play", self.plan("cond", PLAN))
        self.assertEqual(code, cli.OK, out)
        for said in ("stock and robots", "the drill has no fuel", "the spider is there"):
            self.assertIn(f'warn "{said}"', out)
        code, out = self.fk("game", "--sim", "--file", SPIDER, "state")
        self.assertIn('"arrived":true', out)

    def test_K35_a_research_queue_skips_the_researched_and_takes_the_next_level(self):
        self.addCleanup(self.game.lua, "local f = game.forces.player f.reset() "
                        "f.research_queue = {} rcon.print('ok')")
        self.assertEqual(self.game.lua(
            "local f = game.forces.player f.research_all_technologies() "
            "rcon.print(tostring(f.technologies['automation'].researched))").strip(), "true")
        code, out = self.fk("research", "--sim", "automation", "mining-productivity")
        self.assertEqual(code, cli.OK, out)
        self.assertNotIn("research-refused", out)
        self.assertIn("automation", out)                    # said, and skipped
        queue = self.game.lua(
            "local q = {} for _, t in pairs(game.forces.player.research_queue) do "
            "q[#q + 1] = t.name end rcon.print(table.concat(q, ','))").strip()
        self.assertTrue(queue.startswith("mining-productivity"), queue)
        self.assertNotIn("automation", queue)

    def test_K36_K37_a_play_in_a_process_of_its_own(self):
        code, out = self.fk("sim", "run", "300h", "--background", "--record", "long")
        self.assertEqual(code, cli.OK, out)
        self.assertIn("started in the background", out)
        record = os.path.join(self.folder, "plays", "long.jsonl")
        for _ in range(80):                                 # until it has kept its first rows
            code, out = self.fk("sim", "status")
            if "running" in out.splitlines()[0] and os.path.exists(record):
                break
            time.sleep(0.25)
        self.assertIn("running", out.splitlines()[0], out)
        code, out = self.fk("sim", "run", "1m", "--background")
        self.assertEqual(code, cli.MISUSE, out)
        self.assertIn("a play already runs", out)
        code, out = self.fk("sim", "load", "start")
        self.assertEqual(code, cli.MISUSE, out)
        code, out = self.fk("alerts", "--sim")              # a view beside the play
        self.assertIn("no-fuel", out)
        code, out = self.fk("sim", "table", "long", "--items", "power")     # K37
        self.assertEqual(code, cli.OK, out)
        self.assertIn("has not ended", out)
        code, out = self.fk("sim", "stop")
        self.assertEqual(code, cli.OK, out)
        self.assertIn("stopped by `fk sim stop`", out)
        self.assertIsNotNone(pgame.running(self.folder))    # the planner stays up
        code, out = self.fk("sim", "read", "--all")
        self.assertIn("play: from tick", out)


if __name__ == "__main__":
    unittest.main()
