"""A paste that turns a belt where it stands, in a real game (X10, K16; pass 45).

A belt pasted facing north, then pasted again facing east with ghosts: the game (2.1, the paste's
superforced blueprint) orders the old belt out and pastes the ghost turned; robots take the one and
build the other. The paste lists the belt as turned, and ``when built`` holds once the belt
stands facing east (before pass 45 it waited for ever: the same name stood on the cell again).
A second test measures what the game does with a blueprint over a turned belt in each build
mode, and prints it.

Skipped unless env ``FK_FACTORIO`` names the game's executable and ``FK_LIVE=1``. One server for
the module, stopped in ``tearDownClass``; about 20 s.
"""
import os
import shutil
import tempfile
import time
import unittest

EXE = os.environ.get("FK_FACTORIO")
LIVE = os.environ.get("FK_LIVE") == "1" and bool(EXE) and os.path.exists(EXE or "")
BELT = "fast-transport-belt"


@unittest.skipUnless(LIVE, "a real game: set FK_FACTORIO to factorio.exe and FK_LIVE=1")
class LiveTurned(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from fk.facts.catalog import Catalog
        from fk.game.server import game_root
        from fk.planner import game as pgame
        cls.cat = Catalog.load()
        os.makedirs(game_root(), exist_ok=True)
        cls.folder = tempfile.mkdtemp(prefix="tests45-live-", dir=game_root())
        cls.game = pgame.start(cls.folder, factorio=EXE)       # stops what it started on failure

    @classmethod
    def tearDownClass(cls):
        from fk.planner import game as pgame
        try:
            cls.game.stop()
        finally:
            gone = pgame.running(cls.folder) is None
            for _ in range(20 if gone else 0):
                shutil.rmtree(cls.folder, ignore_errors=True)
                if not os.path.exists(cls.folder):
                    break
                time.sleep(0.25)
            assert gone, f"the planner of {cls.folder} still runs"

    def read(self, box):
        from fk.game import read as gread
        return gread.read(self.game, box, catalog=self.cat)

    def test_X10_K16_a_belt_pasted_again_turned_is_built_once_robots_turn_it(self):
        from tests.test_game_live import layout
        from fk.game import write as gwrite
        from fk.layout import save
        from fk.planner import play as pplay
        gwrite.lua(self.game, """
local s, f = game.get_surface('lab'), game.forces['lab']
s.request_to_generate_chunks({16, 16}, 1) s.force_generate_chunk_requests()
local r = s.create_entity{name = 'roboport', position = {20, 20}, force = f}
s.create_entity{name = 'electric-energy-interface', position = {24, 20}, force = f}
s.create_entity{name = 'medium-electric-pole', position = {22, 22}, force = f}
local c = s.create_entity{name = 'storage-chest', position = {18, 22}, force = f}
r.insert{name = 'construction-robot', count = 10}
c.insert{name = 'fast-transport-belt', count = 5}
rcon.print('ok')""")
        save(layout("ta", ("s/b", BELT, 10, 10, 0, ())), os.path.join(self.folder, "ta.fkp"),
             self.cat)
        save(layout("tb", ("s/b", BELT, 10, 10, 4, ())), os.path.join(self.folder, "tb.fkp"),
             self.cat)
        lines = []
        rec = pplay.play("[ a: paste ta.fkp @0,0 force\n  b: paste tb.fkp @0,0 ghosts\n"
                         "  when built:b\n  stop \"built\" ]\n"
                         "[ at +10m\n  stop \"not built in 10 minutes\" ]",
                         self.game, base_dir=self.folder, echo=lines.append)
        rows = {r.name: r for r in rec.actions if r.name}
        b = rows["b"]
        print(f"\n  paste b: ordered {list(b.changed.ordered)}, turned {list(b.changed.turned)}")
        print("  " + "\n  ".join(b.changed.lines))
        self.assertEqual(b.changed.ordered, (((10, 10), BELT),))
        self.assertEqual(b.changed.turned, (((10, 10), BELT, 0, 4),))
        self.assertIsNotNone(b.built, rec.undone)
        print(f"  b done at tick {b.done}, built at tick {b.built} "
              f"({(b.built - b.done) / 60:.1f} s later); undone: {list(rec.undone)}")
        self.assertGreater(b.built, b.done)
        # what is left undone is the 10-minute guard only, not the built wait
        self.assertFalse([u for u in rec.undone if "built:b" in u or "stop \"built\"" in u],
                         rec.undone)
        rd = self.read((9, 9, 11, 11))
        got = [(k, rd.seen[k].state, rd.layout.dir(e)) for k, e in rd.layout.entities.items()]
        print(f"  the belt after: {got}")
        self.assertEqual([(s, d) for _k, s, d in got], [("standing", 4)])

    def test_X10_what_the_game_does_with_a_blueprint_over_a_turned_belt(self):
        """A measurement: a belt facing north, a blueprint of it facing east built over it in
        each build mode; what stands after (name, direction, ordered out) and what ghost."""
        out = self.game.lua("""
local s, f = game.get_surface('lab'), game.forces['lab']
s.request_to_generate_chunks({48, 48}, 1) s.force_generate_chunk_requests()
local res = {}
for i, mode in ipairs({'normal', 'forced', 'superforced'}) do
  local x, y = 40 + i * 3, 40
  s.create_entity{name = 'fast-transport-belt', position = {x + 0.5, y + 0.5}, direction = 0, force = f}
  local inv = game.create_inventory(1)
  inv.insert{name = 'blueprint'}
  inv[1].set_blueprint_entities{{entity_number = 1, name = 'fast-transport-belt',
    position = {0.5, 0.5}, direction = 4}}
  local ghosts = inv[1].build_blueprint{surface = s, force = f, position = {x + 0.5, y + 0.5},
    build_mode = defines.build_mode[mode]}
  inv.destroy()
  local row = {mode = mode, ghosts = #ghosts}
  for _, e in pairs(s.find_entities_filtered{position = {x + 0.5, y + 0.5}}) do
    if e.type == 'entity-ghost' then row.ghost_dir = e.direction
    else row.dir, row.decon, row.up = e.direction, e.to_be_deconstructed(), e.to_be_upgraded() end
  end
  res[#res + 1] = row
end
rcon.print(helpers.table_to_json(res))""").strip()
        import json
        rows = {r["mode"]: r for r in json.loads(out)}
        print(f"\n  a blueprint of the belt facing east over it facing north: {out}")
        sf = rows["superforced"]
        self.assertEqual((sf["dir"], sf["decon"], sf.get("ghost_dir")), (0, True, 4))


if __name__ == "__main__":
    unittest.main()
