"""A forced paste in a real game (X10, X12, R2; pass 35): the planner's lab surface has no ground
until something asks for it. Not forced, a paste there, a layout's or one entity's, pastes
nothing and generates nothing (the chunk is still not generated after); forced, it pastes
everything.

Skipped unless env ``FK_FACTORIO`` names the game's executable and ``FK_LIVE=1``. One server for
the module, stopped in ``tearDownClass``; about 15 s.
"""
import os
import shutil
import tempfile
import time
import unittest

EXE = os.environ.get("FK_FACTORIO")
LIVE = os.environ.get("FK_LIVE") == "1" and bool(EXE) and os.path.exists(EXE or "")


@unittest.skipUnless(LIVE, "a real game: set FK_FACTORIO to factorio.exe and FK_LIVE=1")
class LiveForce(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from fk.facts.catalog import Catalog
        from fk.game.server import game_root
        from fk.planner import game as pgame
        cls.cat = Catalog.load()
        os.makedirs(game_root(), exist_ok=True)
        cls.folder = tempfile.mkdtemp(prefix="tests35-live-", dir=game_root())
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

    def generated(self, cell) -> bool:
        x, y = cell
        return self.game.lua(f"rcon.print(tostring(game.get_surface('lab').is_chunk_generated("
                             f"{{{x // 32}, {y // 32}}})))").strip() == "true"

    def count(self, box) -> int:
        x0, y0, x1, y1 = box
        return int(self.game.lua(
            f"rcon.print(game.get_surface('lab').count_entities_filtered{{area = {{{{{x0}, {y0}}}, "
            f"{{{x1 + 1}, {y1 + 1}}}}}}})").strip())

    def lay(self, name):
        from tests.test_game_live import layout
        return layout(name, ("s/c", "wooden-chest", 0, 0, None, ()),
                      ("s/i", "inserter", 1, 0, 4, ()), ("s/f", "stone-furnace", 3, 0, None, ()))

    def check_paste(self, at, ghosts):
        from fk.game import write as W
        cell = (at[0], at[1])
        box = (at[0] - 1, at[1] - 1, at[0] + 5, at[1] + 2)
        self.assertFalse(self.generated(cell), "the ground must start ungenerated")
        ch = W.paste(self.game, self.lay("held"), at, name="held", ghosts=ghosts or None,
                     catalog=self.cat)
        self.assertEqual(ch.pasted, ())
        self.assertEqual([f.code for f in ch.findings], ["paste-ungenerated"])
        self.assertFalse(ch.findings[0].warning)
        self.assertFalse(self.generated(cell), "a paste not forced generated ground")
        self.assertEqual(self.count(box), 0)
        print(f"\n  not forced (ghosts={ghosts}): {ch.findings[0].text()}")
        ch = W.paste(self.game, self.lay("forced"), at, name="forced", ghosts=ghosts or None,
                     forced=True, catalog=self.cat)
        self.assertEqual([f for f in ch.findings if not f.warning], [], ch.lines)
        self.assertEqual(sorted(r[1] for r in ch.pasted),
                         ["inserter", "stone-furnace", "wooden-chest"])
        self.assertTrue(self.generated(cell))
        self.assertEqual(self.count(box), 3)
        print(f"  forced (ghosts={ghosts}): {len(ch.pasted)} pasted; {'; '.join(ch.lines)}")

    def test_X10_R2_a_free_paste_onto_ungenerated_ground_needs_force(self):
        self.check_paste((0, 3000, 0), ghosts=False)

    def test_X10_R2_a_ghost_paste_onto_ungenerated_ground_needs_force(self):
        self.check_paste((200, 3000, 0), ghosts=True)

    def test_X12_R2_an_entity_pasted_onto_ungenerated_ground_needs_force(self):
        from fk.game import write as W
        cell = (400, 3000)
        self.assertFalse(self.generated(cell))
        ch = W.paste_entity(self.game, "wooden-chest", cell, catalog=self.cat)
        self.assertEqual(ch.pasted, ())
        self.assertEqual([f.code for f in ch.findings], ["paste-refused"])
        self.assertIn("not generated", ch.findings[0].msg)
        self.assertFalse(self.generated(cell), "an entity pasted not forced generated ground")
        self.assertEqual(self.count((cell[0], cell[1], cell[0], cell[1])), 0)
        print(f"\n  entity not forced: {ch.findings[0].text()}")
        ch = W.paste_entity(self.game, "wooden-chest", cell, forced=True, catalog=self.cat)
        self.assertEqual(ch.findings, ())
        self.assertEqual(ch.pasted[0][:2], (cell, "wooden-chest"))
        self.assertTrue(self.generated(cell))
        self.assertEqual(self.count((cell[0], cell[1], cell[0], cell[1])), 1)
        print("  entity forced: pasted")


if __name__ == "__main__":
    unittest.main()
