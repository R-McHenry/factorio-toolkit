"""A planner begun fresh from a kit kickoff (K10, X14, X15).

``fk.planner.game.start(folder, kickoff=True | SEED)`` makes a new nauvis from map-gen settings
and a seed with nothing researched (the ``fk-fresh`` scenario), keeps it as save state ``bare``,
sets the kit up on it with one generic Lua call (``fk/library/kit/kickoff.lua``) and keeps the
result as save state ``start``, where a plan's ``from start`` begins.

The offline tests check the files and the calls around the game. ``LiveKickoff`` starts a real
headless game: skipped unless env ``FK_FACTORIO`` names the game's executable and
``FK_LIVE=1``; one server for the class, about 60 s.
"""
import json
import os
import re
import shutil
import tempfile
import time
import unittest

from fk.game import link
from fk.planner import game as pgame
from fk.report import Misuse
from tests._fake_link import FakeGame

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HANDLER = re.compile(r"script\s*\.\s*(on_\w+)|commands\s*\.\s*add_command")
EXE = os.environ.get("FK_FACTORIO")
LIVE = os.environ.get("FK_LIVE") == "1" and bool(EXE) and os.path.exists(EXE or "")
NO_GAME = os.path.join(ROOT, "no-such-factorio.exe")


def _text(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


class KitFiles(unittest.TestCase):

    def test_K10_X15_the_kit_registers_nothing_and_keeps_nothing_in_storage(self):
        text = _text(pgame.KIT_LUA)
        self.assertIsNone(HANDLER.search(text))
        self.assertNotIn("storage.", text)
        self.assertEqual(link.assert_safe(text), text)
        self.assertNotIn("\n", link.lua_one_line(text))

    def test_K10_X15_the_fresh_scenario_registers_nothing(self):
        d = os.path.join(ROOT, "fk", "planner", "scenario", pgame.FRESH_SCENARIO)
        self.assertTrue(os.path.exists(os.path.join(d, "description.json")))
        for f in os.listdir(d):
            if f.endswith(".lua"):
                self.assertIsNone(HANDLER.search(_text(os.path.join(d, f))), f)

    def test_K10_the_map_gen_seed_is_the_files_unless_one_is_given(self):
        own = json.loads(_text(pgame.KIT_MAP_GEN))["seed"]
        self.assertEqual(pgame.kickoff_map_gen()["seed"], own)
        self.assertEqual(pgame.kickoff_map_gen(True)["seed"], own)
        self.assertEqual(pgame.kickoff_map_gen(12)["seed"], 12)
        self.assertEqual(pgame.kickoff_map_gen(5, {"seed": 1, "width": 0}), {"seed": 5, "width": 0})
        for bad in (-1, 2 ** 32, "12", 1.5, False):
            with self.assertRaises(Misuse, msg=repr(bad)):
                pgame.kickoff_map_gen(bad)


class RunKit(unittest.TestCase):

    def test_K10_X14_the_kit_is_one_generic_lua_call_and_its_report_is_read(self):
        rep = {"ok": True, "failed": {}, "short": {}, "built": 16, "robots": 100}
        g = FakeGame(replies={"other": rep})
        self.addCleanup(g._tmp.cleanup)
        got = pgame.run_kit(g)
        self.assertEqual(got, dict(rep, failed=[], short=[]))
        sent = [c for c in g.sent if "kit-spider" in c]
        self.assertEqual(len(sent), 1)
        self.assertEqual(sent[0], _text(pgame.KIT_LUA))      # the link makes it one line

    def test_K10_a_kit_that_prints_no_report_says_so(self):
        g = FakeGame(replies={"other": "oops"})
        self.addCleanup(g._tmp.cleanup)
        got = pgame.run_kit(g)
        self.assertFalse(got["ok"])
        self.assertIn("no report", got["why"])

    def test_K10_another_kit_file_is_run_in_its_place(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        kit = os.path.join(tmp, "my_kit.lua")
        with open(kit, "w", encoding="utf-8") as f:
            f.write("-- my kit\nrcon.print('{\"ok\": true, \"failed\": []}')\n")
        g = FakeGame(replies={"other": {"ok": True, "failed": []}})
        self.addCleanup(g._tmp.cleanup)
        self.assertTrue(pgame.run_kit(g, kit)["ok"])
        self.assertTrue(any("rcon.print('{" in c for c in g.sent))
        self.assertFalse(any("kit-spider" in c for c in g.sent))


class StartRefusals(unittest.TestCase):
    """What ``start(kickoff=...)`` refuses before any game is started."""

    def setUp(self):
        self.folder = tempfile.mkdtemp(prefix="fk-kickoff-")
        self.addCleanup(shutil.rmtree, self.folder, True)

    def test_K10_a_kickoff_and_a_map_file_are_not_both_given(self):
        with self.assertRaises(Misuse):
            pgame.start(self.folder, kickoff=True, map_file="map.zip", factorio=NO_GAME)

    def test_K10_a_kickoff_needs_a_folder_whose_start_was_not_made_otherwise(self):
        saves = os.path.join(self.folder, "planner", "write", "saves")
        os.makedirs(saves)
        open(os.path.join(saves, "start.zip"), "wb").close()
        with self.assertRaises(Misuse) as cm:
            pgame.start(self.folder, kickoff=True, factorio=NO_GAME)
        self.assertIn("not a kickoff", str(cm.exception))

    def test_K10_the_world_file_names_the_surface_and_force(self):
        self.assertIsNone(pgame.read_world(self.folder))
        os.makedirs(os.path.join(self.folder, "planner"))
        with open(os.path.join(self.folder, "planner", "world.json"), "w") as f:
            json.dump({"surface": "nauvis", "force": "player", "kickoff": {"seed": 3}}, f)
        self.assertEqual(pgame.read_world(self.folder)["surface"], "nauvis")

    def test_K10_seed_and_kit_go_with_kickoff_in_the_command(self):
        import contextlib
        import io
        from fk import cli
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            code = cli.main(["sim", "start", "--seed", "3", "--folder", self.folder])
        self.assertEqual(code, cli.MISUSE)
        self.assertIsNone(pgame.running(self.folder))


@unittest.skipUnless(LIVE, "a real game: set FK_FACTORIO to factorio.exe and FK_LIVE=1")
class LiveKickoff(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        from fk.game.server import game_root
        os.makedirs(game_root(), exist_ok=True)
        cls.folder = tempfile.mkdtemp(prefix="tests-kickoff-", dir=game_root())
        cls.game = pgame.start(cls.folder, kickoff=True, factorio=EXE)

    @classmethod
    def tearDownClass(cls):
        try:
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

    def lua(self, code):
        return self.game.lua(code).strip()

    def test_K10_the_kit_is_set_up_with_nothing_failed(self):
        rep = self.game.kickoff_report
        self.assertTrue(rep["ok"], rep)
        self.assertEqual(rep["failed"], [])
        self.assertEqual(rep["short"], [])
        self.assertEqual((rep["built"], rep["robots"], rep["oil_wells"], rep["chests"]),
                         (16, 100, 3, 6))
        self.assertEqual(rep["spider"]["robots"], 10)

    def test_K10_a_fresh_nauvis_with_only_the_kits_research(self):
        self.assertEqual((self.game.surface, self.game.force), ("nauvis", "player"))
        got = json.loads(self.lua(
            "local f = game.forces.player local on = {} "
            "for n, t in pairs(f.technologies) do if t.researched then on[#on + 1] = n end end "
            "table.sort(on) rcon.print(helpers.table_to_json({on = on, "
            "seed = game.get_surface('nauvis').map_gen_settings.seed, "
            "paused = game.tick_paused}))"))
        self.assertEqual(got["on"], ["electronics", "steam-power", "worker-robots-speed-1",
                                     "worker-robots-storage-1"])
        self.assertEqual(got["seed"], pgame.kickoff_map_gen()["seed"])
        self.assertTrue(got["paused"])

    def test_K10_the_robots_are_in_the_roboport_and_the_spiders_trunk(self):
        got = json.loads(self.lua(
            "local s = game.get_surface('nauvis') local p = s.find_entity('roboport', {8, 8}) "
            "local inv = p.get_inventory(defines.inventory.roboport_robot) "
            "local sp = s.find_entities_filtered{name = 'spidertron'}[1] "
            "rcon.print(helpers.table_to_json({c = inv.get_item_count('construction-robot'), "
            "l = inv.get_item_count('logistic-robot'), label = sp.entity_label, "
            "t = sp.get_inventory(defines.inventory.spider_trunk).get_item_count("
            "'construction-robot')}))"))
        self.assertEqual(got, {"c": 40, "l": 50, "label": "kit-spider", "t": 10})

    def test_K10_K12_bare_and_start_are_save_states(self):
        self.assertIn("bare", self.game.saves())
        self.assertIn("start", self.game.saves())

    def test_K10_the_kit_refuses_a_map_where_it_stands(self):
        rep = pgame.run_kit(self.game)
        self.assertFalse(rep["ok"])
        self.assertIn("already", rep["why"])

    def test_K10_K8_a_play_from_start_is_built_by_the_kits_robots(self):
        from fk.planner.play import play
        tmp = tempfile.mkdtemp(dir=self.folder)
        with open(os.path.join(tmp, "belts.fkp"), "w", encoding="utf-8") as f:
            f.write("fkp 3 belts\n" + "".join(f"e b{i} transport-belt {i},0 E\n"
                                              for i in range(6)))
        rec = play("from start\nend 5m\n[ a: paste belts.fkp @0,26 ghosts\n  when built:a\n"
                   "  stop \"built\" ]\n", self.game, base_dir=tmp, folder=self.folder,
                   resume=False)
        self.addCleanup(self.game.load, "start")        # the other tests read the kit as set up
        self.assertEqual(list(rec.undone), [])
        self.assertLess(rec.ended, 2 * 3600)


if __name__ == "__main__":
    unittest.main()
