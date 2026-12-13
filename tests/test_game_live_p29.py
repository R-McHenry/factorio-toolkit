"""Gap pass 29 against a private game: a cliff read from the game is the cells it covers (Z1, Z2,
G1), through ``fk.api.terrain_from_game``.

Cliffs of every orientation are made on the planner's lab surface at places the facts were not
read at; the read's cells for each are compared with the cells where the game refuses a belt or
a chest with the cliff standing and allows both without it.

Skipped unless env ``FK_FACTORIO`` names the game's executable and ``FK_LIVE=1``. One server for
the module, in a folder ``tests29-live-*`` under ``C:\\fk\\.game``, stopped in ``tearDownClass``.
"""
import os
import shutil
import tempfile
import time
import unittest

EXE = os.environ.get("FK_FACTORIO")
LIVE = os.environ.get("FK_LIVE") == "1" and bool(EXE) and os.path.exists(EXE or "")

ORIENTATIONS = ("west-to-east", "north-to-south", "east-to-west", "south-to-north",
                "west-to-north", "north-to-east", "east-to-south", "south-to-west",
                "west-to-south", "north-to-west", "east-to-north", "south-to-east",
                "west-to-none", "none-to-east", "east-to-none", "none-to-west",
                "north-to-none", "none-to-south", "south-to-none", "none-to-north")

#: make one cliff at (x, y) in orientation o, and say the cells refused with it and allowed
#: without it (the same measure as tools/read_cliffs.py), then make it again
PROBE = r"""
local s, f = game.get_surface('lab'), game.forces['lab']
local x, y, o = %d, %d, '%s'
local function refused(cx, cy)
  for _, t in ipairs({'transport-belt', 'wooden-chest'}) do
    if not s.can_place_entity{name = t, position = {cx + 0.5, cy + 0.5}, force = f} then return true end
  end
  return false
end
local e = s.create_entity{name = 'cliff', position = {x, y}, cliff_orientation = o}
local got = {}
for cy = y - 8, y + 8 do for cx = x - 8, x + 8 do
  if refused(cx, cy) then got[#got + 1] = {cx, cy} end
end end
e.destroy()
local out = {}
for _, c in ipairs(got) do if not refused(c[1], c[2]) then out[#out + 1] = c[1] .. ',' .. c[2] end end
s.create_entity{name = 'cliff', position = {x, y}, cliff_orientation = o}
rcon.print(table.concat(out, ' '))
"""


@unittest.skipUnless(LIVE, "needs FK_FACTORIO and FK_LIVE=1")
class LiveCliffs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from fk.game.server import game_root
        from fk.planner import game as pgame
        os.makedirs(game_root(), exist_ok=True)
        cls.folder = tempfile.mkdtemp(prefix="tests29-live-", dir=game_root())
        cls.game = pgame.start(cls.folder, factorio=EXE)
        cls.game.lua("local s = game.get_surface('lab') "
                     "s.request_to_generate_chunks({150, -150}, 3) s.force_generate_chunk_requests() "
                     "rcon.print('ok')")
        cls.want = {}                               # orientation -> the cells the game refuses
        for i, o in enumerate(ORIENTATIONS):
            x, y = 110 + 16 * (i % 5), -190 + 16 * (i // 5)
            cls.want[o] = {tuple(int(v) for v in c.split(",")) for c in
                           cls.game.lua(PROBE % (x, y, o)).split()}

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

    def test_Z1_Z2_G1_each_cliff_read_is_the_cells_the_game_refuses(self):
        """Z1 Z2 G1: twenty cliffs, one of each orientation, away from where the facts were
        read: the terrain read holds exactly the cells the game refuses for them, whole cells,
        and more than one cell each."""
        from fk.api import terrain_from_game
        want = set()
        for o, cells in self.want.items():
            self.assertGreater(len(cells), 1, o)
            want |= cells
        t = terrain_from_game(self.game, (95, -205, 195, -110))
        self.assertEqual(set(t.cliffs), want)
        self.assertTrue(all(isinstance(v, int) for c in t.cliffs for v in c))

    def test_Z1_a_cliff_across_the_box_edge_gives_its_cells_inside(self):
        """Z1: the file is over its box: a box that cuts the cliffs gives their cells inside it,
        those of cliffs standing outside that reach in among them."""
        from fk.api import terrain_from_game
        whole = terrain_from_game(self.game, (95, -205, 195, -110))
        part = terrain_from_game(self.game, (112, -192, 140, -170))
        self.assertEqual(set(part.cliffs),
                         {c for c in whole.cliffs if 112 <= c[0] <= 140 and -192 <= c[1] <= -170})
        self.assertTrue(part.cliffs)


if __name__ == "__main__":
    unittest.main()
