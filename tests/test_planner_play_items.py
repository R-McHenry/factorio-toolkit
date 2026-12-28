"""What a play of the kit kickoff needs (Rory, 12-14): the spider and space platforms by library
Lua with words (X14), `have` from the logistic networks (K16), alerts (K25), writes on another
surface with foundation under a platform paste (K26), turrets and landmines in the library.

The offline tests check the words, the reads and the Lua sent. ``Live`` plays on a real headless
game begun from the kickoff: skipped unless env ``FK_FACTORIO`` names the game's executable and
``FK_LIVE=1``; one server for the class, about 60 s.
"""
import json
import os
import re
import shutil
import tempfile
import time
import unittest

from fk.game import link, write as gwrite
from fk.planner import play as pplay
from fk.planner.plan import Action
from fk.layout import load as load_layout
from tests._fake_link import FakeGame
from tests._fake_planner import FakePlanner

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(ROOT, "fk", "library")
HANDLER = re.compile(r"script\s*\.\s*(on_\w+)|commands\s*\.\s*add_command")
EXE = os.environ.get("FK_FACTORIO")
LIVE = os.environ.get("FK_LIVE") == "1" and bool(EXE) and os.path.exists(EXE or "")
M = 3600


def _text(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


class LuaWords(unittest.TestCase):

    def test_X14_the_words_after_a_file_reach_it_as_ARGS(self):
        line = pplay.lua_args(["go", "120,-40", "unit=kit-spider", "iron-plate=50:100"])
        m = re.fullmatch(r"local ARGS = helpers\.json_to_table\('(.*)'\)", line)
        self.assertIsNotNone(m, line)
        self.assertEqual(json.loads(m.group(1)), {"words": ["go", "120,-40"],
                                                  "kv": {"unit": "kit-spider",
                                                         "iron-plate": "50:100"}})

    def test_X14_a_file_with_words_is_sent_with_ARGS_first(self):
        g = FakeGame(replies={"other": '{"ok": true}'})
        self.addCleanup(g._tmp.cleanup)
        pplay.perform(g, Action("game", ("--file", "spider.lua", "state")), base_dir=g.folder)
        sent = [c for c in g.sent if "spider" in c][0]
        self.assertTrue(sent.startswith("local ARGS = helpers.json_to_table("), sent[:80])
        self.assertIn(_text(os.path.join(LIB, "spider.lua")), sent)

    def test_X14_a_file_with_no_words_gets_an_empty_ARGS(self):
        g = FakeGame(replies={"other": '{"ok": true}'})
        self.addCleanup(g._tmp.cleanup)
        pplay.perform(g, Action("game", ("--file", "spider.lua")), base_dir=g.folder)
        sent = [c for c in g.sent if "spider" in c][0]
        self.assertTrue(sent.startswith(pplay.lua_args([]) + "\n"), sent[:80])

    def test_X14_a_name_the_plans_folder_lacks_is_the_librarys(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        self.assertEqual(pplay.lua_file(tmp, "spider.lua"), os.path.join(LIB, "spider.lua"))
        own = os.path.join(tmp, "spider.lua")
        with open(own, "w") as f:
            f.write("rcon.print('mine')")
        self.assertEqual(pplay.lua_file(tmp, "spider.lua"), own)
        self.assertEqual(pplay.lua_file(tmp, "none.lua"), os.path.join(tmp, "none.lua"))

    def test_X15_the_library_lua_registers_nothing_and_keeps_nothing(self):
        for name in ("spider.lua", "platform.lua"):
            text = _text(os.path.join(LIB, name))
            self.assertIsNone(HANDLER.search(text), name)
            self.assertNotIn("storage.", text, name)
            self.assertEqual(link.assert_safe(text), text)
        text = _text(os.path.join(ROOT, "fk", "game", "lua", "foundation.lua"))
        self.assertIsNone(HANDLER.search(text))


class OnSurface(unittest.TestCase):

    def test_K26_on_surface_is_taken_off_the_words_of_a_place_write(self):
        self.assertEqual(pplay.split_on("paste", ["a.fkp", "@0,0", "ghosts", "on", "platform-1"]),
                         (["a.fkp", "@0,0", "ghosts"], "platform-1"))
        self.assertEqual(pplay.split_on("paste", ["a.fkp", "@0,0"]), (["a.fkp", "@0,0"], None))
        # a generic call's words are its own; research is the force's
        self.assertEqual(pplay.split_on("game", ["--file", "x.lua", "on", "p"]),
                         (["--file", "x.lua", "on", "p"], None))
        self.assertEqual(pplay.split_on("research", ["on", "p"]), (["on", "p"], None))

    def test_K26_a_write_on_a_surface_acts_there_and_the_game_keeps_its_own(self):
        g = FakeGame(replies={"other": "{}"})
        self.addCleanup(g._tmp.cleanup)
        other = pplay.on_surface(g, "vulcanus")
        self.assertEqual((other.surface, g.surface), ("vulcanus", "nauvis"))
        self.assertIs(pplay.on_surface(g, None), g)

    def test_K26_K16_what_was_pasted_elsewhere_is_read_there_for_built(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        with open(os.path.join(tmp, "a.fkp"), "w") as f:
            f.write("fkp 3 a\ne c assembling-machine-1 0,0\n")
        g = FakePlanner(replies={"paste": {"built": 1, "revived": 0, "failed": 0, "filled": 0,
                                           "marked": [], "refused": [], "unbuilt": [],
                                           "cliffs": [], "landfill": []},
                                 "other": lambda code: '{"platform": true, "ghosts": 9}'
                                 if "space-platform-foundation" in code else ""})
        self.addCleanup(g.cleanup)
        surfaces = []
        real = pplay._look_of

        def look_of(game, p, row):
            import fk.game.read as gread
            keep = gread.read

            def read(gm, box, **kw):
                surfaces.append(gm.surface)
                return keep(gm, box, **kw)
            gread.read = read
            try:
                return real(game, p, row)
            finally:
                gread.read = keep
        pplay._look_of = look_of
        self.addCleanup(setattr, pplay, "_look_of", real)
        pplay.play("end 1m\n[ a: paste a.fkp @6,0 ghosts on platform-1\n  when built:a\n"
                   "  stop \"x\" ]\n", g, base_dir=tmp, resume=False)
        self.assertIn("platform-1", surfaces)


class PlatformFoundation(unittest.TestCase):

    def test_K26_a_paste_on_a_platform_sends_its_cells_for_foundation_first(self):
        replies = {"other": lambda code: json.dumps(
            {"platform": True, "had": 0, "pasted": 0, "ghosts": 9, "island": []}
            if "space-platform-foundation" in code else {}),
            "paste": {"built": 1, "revived": 0, "failed": 0, "filled": 0, "marked": [],
                      "refused": [], "unbuilt": [], "cliffs": [], "landfill": []}}
        g = FakeGame(replies=replies, surface="platform-1")
        self.addCleanup(g._tmp.cleanup)
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        p = os.path.join(tmp, "a.fkp")
        with open(p, "w") as f:
            f.write("fkp 3 a\ne c assembling-machine-1 0,0\n")
        ch = gwrite.paste(g, load_layout(p), (6, 0, 0), ghosts=True)
        sent = [c for c in g.sent if c.startswith("-- Foundation under a paste")]
        self.assertEqual(len(sent), 1)
        # X20: the foundation ghosts are on the bill the paste's own call counts
        self.assertIn("pairs({['space-platform-foundation'] = 9})", g.sent_of("paste")[-1])
        runs = json.loads(re.search(r"helpers\.json_to_table\('(.*?)'\)", sent[0]).group(1))
        self.assertEqual(runs, [[-1, 5, 7], [0, 5, 7], [1, 5, 7]])
        self.assertLess(g.sent.index(sent[0]),
                        min(i for i, c in enumerate(g.sent) if "-- A paste (X10)" in c))
        self.assertIn("paste a: foundation under 9 cells as ghosts, for the hub to build",
                      ch.lines)

    def test_K26_an_island_is_a_warning_that_names_its_cells(self):
        replies = {"other": lambda code: json.dumps(
            {"platform": True, "had": 0, "pasted": 0, "ghosts": 0, "island": [[29, 29], [30, 29]]}
            if "space-platform-foundation" in code else {}),
            "paste": {"built": 0, "revived": 0, "failed": 0, "filled": 0, "marked": [],
                      "refused": [], "unbuilt": [], "cliffs": [], "landfill": []}}
        g = FakeGame(replies=replies, surface="platform-1")
        self.addCleanup(g._tmp.cleanup)
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        p = os.path.join(tmp, "a.fkp")
        with open(p, "w") as f:
            f.write("fkp 3 a\ne c assembling-machine-1 0,0\n")
        ch = gwrite.paste(g, load_layout(p), (30, 30, 0), ghosts=True)
        f = [x for x in ch.findings if x.code == "platform-island"]
        self.assertTrue(f and f[0].warning)
        self.assertIn("29,29", f[0].text())

    def test_K26_no_foundation_call_on_a_planet(self):
        g = FakeGame(replies={"paste": {"built": 1, "revived": 0, "failed": 0, "filled": 0,
                                        "marked": [], "refused": [], "unbuilt": [], "cliffs": [],
                                        "landfill": []}})
        self.addCleanup(g._tmp.cleanup)
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        p = os.path.join(tmp, "a.fkp")
        with open(p, "w") as f:
            f.write("fkp 3 a\ne c assembling-machine-1 0,0\n")
        gwrite.paste(g, load_layout(p), (6, 0, 0), ghosts=True)
        self.assertFalse(any("space-platform-foundation" in c for c in g.sent))


class HaveAndAlertsInAPlay(unittest.TestCase):

    def test_K16_K25_have_and_alert_wait_on_what_the_game_reads(self):
        g = FakePlanner(stock=lambda t: {"land-mine": 60 if t >= 2 * M else 0},
                        alerts=lambda t: {"lost": {"land-mine": 2} if t >= 3 * M else {}})
        self.addCleanup(g.cleanup)
        rec = pplay.play("end 10m\n[ when have land-mine >= 50\n  warn stocked\n"
                         "  when alert lost land-mine >= 1\n  stop \"lost\" ]\n", g,
                         resume=False)
        self.assertEqual(rec.ended, 3 * M)
        self.assertEqual(rec.intervals[-1].stock, {"land-mine": 60})


class Defence(unittest.TestCase):

    def test_the_defence_modules_lay_their_turrets_and_mines(self):
        from fk import api
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        p = os.path.join(tmp, "wall.fk")
        with open(p, "w") as f:
            f.write('import GunTurret, LaserTurret, LandMine, MineStrip, MineBand from '
                    '"defence.fk"\nbox (0, 0) (30, 12)\nt0 = GunTurret @(2, 2)\n'
                    't1 = LaserTurret @(6, 2)\none = LandMine @(14, 1)\ns = MineStrip @(0, 5)\n'
                    'b = MineBand @(16, 6)\n')
        d = api.elaborate(p)
        names = [e.name for e in d.layout.entities.values()]
        self.assertEqual((names.count("gun-turret"), names.count("laser-turret"),
                          names.count("land-mine")), (1, 1, 1 + 8 + 23))


@unittest.skipUnless(LIVE, "a real game: set FK_FACTORIO to factorio.exe and FK_LIVE=1")
class Live(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        from fk.game.server import game_root
        from fk.planner import game as pgame
        os.makedirs(game_root(), exist_ok=True)
        cls.folder = tempfile.mkdtemp(prefix="tests-play-items-", dir=game_root())
        cls.game = pgame.start(cls.folder, kickoff=True, factorio=EXE)

    @classmethod
    def tearDownClass(cls):
        from fk.planner import game as pgame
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

    def setUp(self):
        self.game.load("start")
        self.dir = tempfile.mkdtemp(dir=self.folder)

    def write(self, name, text):
        with open(os.path.join(self.dir, name), "w", encoding="utf-8") as f:
            f.write(text)

    def call(self, name, *words):
        r = pplay.perform(self.game, Action("game", ("--file", name) + words), base_dir=self.dir)
        return json.loads(r.lines[-1])

    def test_X14_the_spider_walks_where_a_plan_line_sends_it(self):
        self.assertEqual(self.call("spider.lua", "state")["unit"]["position"], {"x": 14, "y": 4})
        self.assertTrue(self.call("spider.lua", "go", "60,30")["ok"])
        self.game.run_to(self.game.tick() + 40 * 60)
        p = self.call("spider.lua", "state")["unit"]["position"]
        self.assertLess(abs(p["x"] - 60) + abs(p["y"] - 30), 4, p)
        self.assertFalse(self.call("spider.lua", "bogus")["ok"])

    def test_K16_K25_have_and_alerts_from_the_game(self):
        from fk.planner import record as R
        r = R.sample(self.game)
        self.assertEqual(r.stock.get("iron-plate"), 200)
        self.game.lua("local s = game.get_surface('nauvis') "
                      "s.find_entity('medium-electric-pole', {21.5, 17.5}).die('enemy') "
                      "s.create_entity{name = 'entity-ghost', inner_name = 'assembling-machine-2', "
                      "position = {30.5, 30.5}, force = 'player'} "
                      "s.create_entity{name = 'gun-turret', position = {34, 34}, force = 'player'} "
                      "rcon.print('ok')")
        self.game.run_to(self.game.tick() + 60)     # kill counts land once the game has run
        a = R.sample(self.game).alerts
        self.assertEqual((a["lost"], a["no-material"], a["no-ammo"]),
                         ({"medium-electric-pole": 1}, {"assembling-machine-2": 1},
                          {"gun-turret": 1}))

    def silo(self):
        """Test setup, not a toolkit action: a powered rocket silo by the kit, its parts done."""
        self.game.lua("local s = game.get_surface('nauvis') local f = game.forces.player "
                      "for _, e in pairs(s.find_entities_filtered{area = {{-14, -6}, {-4, 6}}, "
                      "type = {'tree', 'simple-entity'}}) do e.destroy() end "
                      "local silo = s.create_entity{name = 'rocket-silo', position = {-9, 0}, "
                      "force = f} for _, p in ipairs{{-3.5, 0.5}, {1.5, 4.5}, {5.5, 9.5}} do "
                      "s.create_entity{name = 'medium-electric-pole', position = p, force = f} "
                      "end silo.rocket_parts = 50 rcon.print('ok')")
        self.write("pack.lua", "game.get_surface('nauvis').find_entity('rocket-silo', {-9, 0})"
                   ".get_inventory(defines.inventory.rocket_silo_attached_cargo_unit).insert{"
                   "name = 'space-platform-starter-pack', count = 1} rcon.print('pack')")

    def test_K26_a_platform_is_set_up_only_by_a_rocket_with_its_starter_pack(self):
        self.silo()
        got = self.call("platform.lua", "create", "name=p1")
        self.assertTrue(got["ok"])
        self.assertNotIn("hub", got["platform"])             # asked for: nothing made, free
        self.assertIn("not ready", self.call("platform.lua", "launch", "name=p1", "x=-9",
                                             "y=0")["why"])
        self.game.run_to(self.game.tick() + 90 * 60)
        self.assertIn("holds no", self.call("platform.lua", "launch", "name=p1", "x=-9",
                                            "y=0")["why"])
        pplay.perform(self.game, Action("game", ("--file", "pack.lua")), base_dir=self.dir)
        got = self.call("platform.lua", "launch", "name=p1", "x=-9", "y=0")
        self.assertTrue(got["ok"], got)
        self.assertEqual(got["platform"]["surface"], "platform-1")
        self.assertEqual(self.game.lua(
            "rcon.print(game.get_surface('nauvis').find_entity('rocket-silo', {-9, 0})"
            ".rocket_parts)").strip(), "0")                    # the rocket is spent

    def test_K26_a_platform_paste_pastes_foundation_and_is_built_from_the_hub(self):
        self.silo()
        self.write("asm.fkp", "fkp 3 asm\ne a assembling-machine-1 0,0\n")
        self.write("give.lua", "game.forces.player.platforms[1].hub.get_inventory("
                   "defines.inventory.hub_main).insert{name = 'assembling-machine-1', count = 1} "
                   "rcon.print('given')")
        rec = pplay.play("end 5m\n[ game --file platform.lua create name=p1\n  at +90s\n"
                         "  game --file pack.lua\n"
                         "  game --file platform.lua launch name=p1 x=-9 y=0\n"
                         "  a: paste asm.fkp @6,0 ghosts on platform-1\n"
                         "  game --file give.lua\n  when built:a\n  stop \"built\" ]\n",
                         self.game, base_dir=self.dir, folder=self.folder, resume=False)
        self.assertEqual(list(rec.undone), [])
        paste = [r for r in rec.actions if r.name == "a"][0]
        self.assertIn("paste a: foundation under 9 cells as ghosts, for the hub to build",
                      paste.changed.lines)
        self.assertIsNotNone(paste.built)


if __name__ == "__main__":
    unittest.main()
