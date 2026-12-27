"""A fast belt pasted over a yellow one on a free game keeps what both hold, in a tunnel too (X10).

The paste only marks the standing pieces; on a free game it upgrades them itself. Upgrading an
underground pair one end at a time (a fast replace) dropped what was in the tunnel.

Skipped unless env ``FK_FACTORIO`` names the game's executable and ``FK_LIVE=1``.
"""
import os
import shutil
import tempfile
import unittest

EXE = os.environ.get("FK_FACTORIO")
LIVE = os.environ.get("FK_LIVE") == "1" and bool(EXE) and os.path.exists(EXE or "")

COUNT = """
local n, names = 0, {}
for _, e in pairs(game.get_surface('lab').find_entities_filtered{area = {{8, 8}, {18, 12}},
    type = {'transport-belt', 'underground-belt'}}) do
  for i = 1, e.get_max_transport_line_index() do n = n + #e.get_transport_line(i) end
  names[#names + 1] = e.name
end
table.sort(names)
rcon.print(n .. ' ' .. table.concat(names, ' '))"""


@unittest.skipUnless(LIVE, "a real game: set FK_FACTORIO to factorio.exe and FK_LIVE=1")
class LivePasteUpgrade(unittest.TestCase):
    def test_X10_a_free_paste_over_a_yellow_tunnel_keeps_its_items(self):
        from fk.facts.catalog import Catalog
        from fk.game import write as gwrite
        from fk.game.server import game_root
        from fk.planner import game as pgame
        from tests.test_game_live import layout

        def line(name, tier):
            return layout(name, ("s/b", tier + "transport-belt", 10, 10, 4, ()),
                          ("s/i", tier + "underground-belt", 11, 10, 4, (("ug", "in"),)),
                          ("s/o", tier + "underground-belt", 15, 10, 4, (("ug", "out"),)))

        os.makedirs(game_root(), exist_ok=True)
        folder = tempfile.mkdtemp(prefix="tests-up-live-", dir=game_root())
        game = pgame.start(folder, factorio=EXE)
        try:
            cat = Catalog.load()
            gwrite.lua(game, "local s = game.get_surface('lab') s.request_to_generate_chunks("
                             "{0, 0}, 1) s.force_generate_chunk_requests() rcon.print('ok')")
            gwrite.paste(game, line("slow", ""), catalog=cat, forced=True)
            gwrite.lua(game, """
for _, e in pairs(game.get_surface('lab').find_entities_filtered{area = {{8, 8}, {18, 12}},
    type = {'transport-belt', 'underground-belt'}}) do
  for i = 1, e.get_max_transport_line_index() do
    e.get_transport_line(i).insert_at_back({name = 'coal'})
  end
end
rcon.print('ok')""")
            held = game.lua(COUNT).split()[0]
            gwrite.paste(game, line("fast", "fast-"), catalog=cat)
            after = game.lua(COUNT).split()
            self.assertEqual(after[1:], ["fast-transport-belt", "fast-underground-belt",
                                         "fast-underground-belt"])
            self.assertGreater(int(held), 0)
            self.assertEqual(after[0], held)
        finally:
            game.stop()
            shutil.rmtree(folder, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
