"""X23: what a play's look reads comes straight from the game's memory, and is what Lua gives.

The offline tests hold ``fk.planner.glance`` with a stand-in for the memory. ``Live`` reads a real
headless game both ways: skipped unless env ``FK_FACTORIO`` names the game's executable and
``FK_LIVE=1`` (Windows, with the symbols shipped beside it); one server for the class, about 20 s.
"""
import contextlib
import os
import shutil
import tempfile
import unittest

from fk.game import memory, memory_map
from fk.planner import conditions as C, glance, play as pplay, record as R
from fk.planner.plan import parse
from tests._fake_planner import FakePlanner

EXE = os.environ.get("FK_FACTORIO")
LIVE = os.name == "nt" and os.environ.get("FK_LIVE") == "1" and bool(EXE) \
    and os.path.exists(EXE or "")


class StandIn(memory.Memory):
    """A memory that answers what it is told to."""

    def __init__(self, game, fail=None):
        self.pid, self.game, self.fail, self.asked = 4, game, fail, []

    @contextlib.contextmanager
    def look(self):
        self.tick = self.game.now
        yield self

    def close(self):
        pass

    def made_used(self, surface, force):
        self.asked.append("flow")
        if self.fail:
            raise self.fail
        return {"iron-plate": 70}, {"iron-ore": 71}

    def networks(self, surface, force):
        self.asked.append("nets")
        return {"iron-plate": 5}, (1, 2), (3, 4)

    def research(self, force):
        return "logistics", 0.5, ("automation",)

    def kills_lost(self, surface, force):
        return {"small-biter": 3}, {"land-mine": 1}


class GlanceTest(unittest.TestCase):
    def game(self, fail=None, **kw):
        g = FakePlanner(**kw)
        self.addCleanup(g.cleanup)
        g.pid = 4
        mem = memory._OPEN[4] = StandIn(g, fail)
        self.addCleanup(memory._OPEN.pop, 4, None)
        return g, mem

    def holds(self, g, text):
        p = pplay.Play(parse("[ when " + text + "\n stop \"x\" ]\n"), 0)
        cond = C.parse_cond(text.split())[0]
        return C.holds(cond, pplay._look_of(g, p, glance.of(g)))[0]

    @unittest.skipUnless(os.name == "nt", "a game's memory is read on Windows")
    def test_X23_a_look_reads_what_its_conditions_ask_and_makes_no_call_to_the_game(self):
        g, mem = self.game()
        self.assertTrue(self.holds(g, "made iron-plate >= 70 and used iron-ore >= 71"))
        self.assertEqual((mem.asked, g.sent), (["flow"], []))
        self.assertTrue(self.holds(g, "have iron-plate >= 5 and robots logistic idle >= 4"))
        self.assertEqual((mem.asked, g.sent), (["flow", "nets"], []))
        self.assertTrue(self.holds(g, "research automation and alert kills >= 3"))
        self.assertFalse(self.holds(g, "alert no-research or alert lost >= 2"))
        self.assertEqual(g.sent, [])

    @unittest.skipUnless(os.name == "nt", "a game's memory is read on Windows")
    def test_X23_K25_what_memory_does_not_hold_is_one_sample(self):
        g, _mem = self.game(alerts=lambda t: {"damaged": {"land-mine": 2}})
        self.assertTrue(self.holds(g, "alert damaged >= 2 and alert damaged land-mine >= 1"))
        self.assertEqual(len(g.samples), 1)

    @unittest.skipUnless(os.name == "nt", "a game's memory is read on Windows")
    def test_X23_a_read_that_fails_is_a_sample_and_the_play_says_why(self):
        g, _mem = self.game(memory.Unreadable("no list at 0x10"), made=lambda t: {"iron-plate": 9})
        self.assertTrue(self.holds(g, "made iron-plate == 9"))
        self.assertIsNone(memory.of(g))
        self.assertEqual(memory.why_not(g), "no list at 0x10")
        said = []
        pplay.play("end 1m\n[ when made iron-plate >= 9\n  warn ok ]\n", g, resume=False,
                   echo=said.append)
        self.assertEqual(len([x for x in said if "through Lua" in x and "no list at 0x10" in x]), 1)

    @unittest.skipUnless(os.name == "nt", "a game's memory is read on Windows")
    def test_X23_figures_that_are_not_the_games_own_send_the_play_to_lua(self):
        g, _mem = self.game(made=lambda t: {"iron-plate": 9})
        said = []
        pplay.play("end 1m\n[ when made iron-plate >= 70\n  warn wrong ]\n", g, resume=False,
                   echo=said.append)
        self.assertNotIn("warning: wrong", said)
        self.assertTrue([x for x in said if "made iron-plate is 70 in memory and 9" in x], said)

    def test_X23_a_game_with_no_process_here_is_read_through_lua(self):
        g = FakePlanner(made=lambda t: {"iron-plate": 9})
        self.addCleanup(g.cleanup)
        self.assertIsNone(memory.of(g))
        self.assertIsInstance(glance.of(g), R.IntervalRow)


@unittest.skipUnless(LIVE, "a real game: set FK_FACTORIO to factorio.exe and FK_LIVE=1")
class Live(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from fk.game.server import game_root
        from fk.planner import game as pgame
        os.makedirs(game_root(), exist_ok=True)
        cls.folder = tempfile.mkdtemp(prefix="test-memory-", dir=game_root())
        cls.game = pgame.start(cls.folder, factorio=EXE)

    @classmethod
    def tearDownClass(cls):
        memory.drop(cls.game.pid)
        cls.game.stop()
        shutil.rmtree(cls.folder, ignore_errors=True)

    def test_X23_every_placeable_entity_reads_as_a_reading_has_it(self):
        from fk.game import read as gread
        g = self.game
        # every kind, each way it can face: standing, as a ghost, and ordered out
        made = int(g.lua("""
local s, f = game.get_surface('lab'), game.forces['lab']
local n, x, y, row = 0, -200, -200, 0
s.request_to_generate_chunks({0, 0}, 8) s.force_generate_chunk_requests()
for name, p in pairs(prototypes.entity) do
  if p.items_to_place_this and #p.items_to_place_this > 0 and not name:find('rail') then
    local w = math.max(p.tile_width, p.tile_height) + 1
    for d = 0, 12, 4 do for kind = 1, 3 do
      if x + w > 200 then x = -200 y = y + row row = 0 end
      row = math.max(row, w)
      local a = {name = kind == 2 and 'entity-ghost' or name, position = {x + w / 2, y + w / 2},
        direction = d, force = f}
      if kind == 2 then a.inner_name = name end
      local ok, e = pcall(s.create_entity, a)
      if ok and e then
        n = n + 1
        if kind == 3 then e.order_deconstruction(f) end
      end
      x = x + w
    end end
  end
end
rcon.print(n)""").strip())
        self.assertGreater(made, 900)
        m = memory.of(g)
        self.assertIsNotNone(m, memory.why_not(g))
        rd = gread.read(g)
        lay = rd.layout
        want = {(tuple(lay.xy(e)), e.name, int(lay.dir(e) or 0), rd.seen[k].state)
                for k, e in lay.entities.items()}
        self.assertEqual({s for *_x, s in want}, {"standing", "ghost", "ordered-out"})
        with m.look():
            self.assertEqual(m.everything(g.surface, g.force), want)
            ghosts, standing, facing = m.built_cells(g.surface, g.force,
                                                     {(c, n) for c, n, _d, _s in want})
        self.assertEqual(ghosts, {(c, n) for c, n, _d, s in want if s == "ghost"})
        self.assertEqual(standing, {(c, n) for c, n, _d, s in want if s != "ghost"})
        self.assertEqual(facing, {(c, n, d) for c, n, d, s in want if s == "standing"})

    def test_X23_the_figures_are_the_games_own(self):
        g = self.game
        g.lua("""
local s, f = game.get_surface('lab'), game.forces['lab']
local st = f.get_item_production_statistics(s)
st.on_flow('iron-plate', 70) st.on_flow({name = 'iron-plate', quality = 'rare'}, 7)
st.on_flow('iron-ore', -71)
s.create_entity{name = 'roboport', position = {230, 230}, force = f}.insert('construction-robot')
s.create_entity{name = 'storage-chest', position = {226.5, 230.5}, force = f}.insert{
  name = 'copper-plate', quality = 'epic', count = 12}
f.technologies['mining-productivity-3'].researched = false
f.add_research('mining-productivity-3') f.research_progress = 0.25""")
        g.lua("""local s, f = game.get_surface('lab'), game.forces['lab']
s.create_entity{name = 'wooden-chest', position = {220.5, 230.5}, force = f}.die('enemy')
s.create_entity{name = 'wooden-chest', position = {220.5, 230.5}, force = 'enemy'}.die(f)""")
        g.run_to(g.tick() + 60)
        self.assertIsNotNone(memory.of(g), memory.why_not(g))
        row, got = R.sample(g), glance.of(g)
        self.assertEqual(glance.differs(g, row), "")
        self.assertEqual((row.made["iron-plate"], row.used["iron-ore"]), (77, 71))
        self.assertEqual(got.stock["copper-plate:epic"], 12)
        self.assertGreater(sum(got.robots), 0)
        self.assertEqual((got.alerts.get("lost"), got.alerts.get("kills")),
                         ({"wooden-chest": 1}, {"wooden-chest": 1}))
        self.assertEqual(got.research[0], "mining-productivity-3")
        self.assertEqual(got.ghosts, row.ghosts)
        self.assertEqual(got.stands.get("roboport"), row.stands["roboport"])

    def test_X23_a_game_that_runs_while_it_is_read_is_no_answer(self):
        m = memory.of(self.game)
        with self.assertRaises(memory.Moved):
            with m.look():
                self.game.run_to(self.game.tick() + 5)

    def test_X23_a_build_with_no_symbols_has_no_table(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe = os.path.join(tmp, "factorio.exe")
            with open(EXE, "rb") as f, open(exe, "wb") as out:
                out.write(f.read(4096))
            with self.assertRaises(memory_map.Unmapped):
                memory_map.derive(exe)


if __name__ == "__main__":
    unittest.main()
