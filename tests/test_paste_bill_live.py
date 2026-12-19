"""A paste says what it lacks, against a private game (X20, X21).

The game is a planner begun fresh from a kickoff (K10): a new nauvis with the kit in six storage
chests of one roboport's network, and nothing researched but the kit's four technologies. One
layout is pasted with ``ghosts``: five assembling machines 1 (the kit holds three), two
assembling machines 2 with two speed modules ordered into each (the kit holds neither) and ten
transport belts (the kit holds 200). Its bill is read beside what ``have`` reads of the same
items (K16: the sample of ``fk.planner.record``).

Skipped unless env ``FK_FACTORIO`` names the game's executable and ``FK_LIVE=1``. One server for
the class, in a folder of its own under the repo's ``.game``, stopped in ``tearDownClass``; about
10 s.
"""
import json
import os
import shutil
import tempfile
import time
import unittest

EXE = os.environ.get("FK_FACTORIO")
LIVE = os.environ.get("FK_LIVE") == "1" and bool(EXE) and os.path.exists(EXE or "")

AT = (30, 30, 0)                    # clear ground south-east of the kit
#: two speed modules into an assembling machine's module slots, as a blueprint orders them
MODULES = json.dumps([{"id": {"name": "speed-module"}, "items": {"in_inventory": [
    {"inventory": 4, "stack": 0}, {"inventory": 4, "stack": 1}]}}])


def plant():
    from fk.geom import Node
    from fk.layout import InstRec, Layout
    lay = Layout(name="plant", node=Node("plant"), insts={"s": InstRec("s", "S", 0, 0)})
    rows = [lay.entity(f"s/a{i}", "assembling-machine-1", 3 * i, 0, None, ()) for i in range(5)]
    rows += [lay.entity(f"s/b{i}", "assembling-machine-2", 3 * i, 4, None, (("items", MODULES),))
             for i in range(2)]
    rows += [lay.entity(f"s/t{i}", "transport-belt", i, 8, 4, ()) for i in range(10)]
    return lay.with_entities(add=rows)


@unittest.skipUnless(LIVE, "needs FK_FACTORIO and FK_LIVE=1")
class LivePasteBill(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from fk.facts.catalog import Catalog
        from fk.game import write as gwrite
        from fk.game.server import game_root
        from fk.planner import game as pgame
        from fk.planner.record import sample
        cls.cat = Catalog.load()
        os.makedirs(game_root(), exist_ok=True)
        cls.folder = tempfile.mkdtemp(prefix="tests-paste-bill-", dir=game_root())
        cls.game = pgame.start(cls.folder, kickoff=True, factorio=EXE)  # stops itself on failure
        try:
            cls.have = sample(cls.game).stock                   # what `have ITEM` reads (K16)
            cls.paste = gwrite.paste(cls.game, plant(), AT, name="plant", ghosts=True,
                                     forced=True, catalog=cls.cat)
        except BaseException:
            cls.tearDownClass()
            raise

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

    def test_X20_a_paste_with_ghosts_is_short_of_what_the_kit_does_not_hold(self):
        """X20: each item robots must bring, with the count the network holds (the kit's), and
        for a short item the force cannot make yet the technology that unlocks it; the modules
        the paste orders into its ghosts are on the bill."""
        ch = self.paste
        self.assertEqual([f.text() for f in ch.findings], [])
        self.assertEqual(len(ch.pasted), 17)
        self.assertEqual(ch.bill, (("assembling-machine-1", 5, 3, "automation"),
                                   ("assembling-machine-2", 2, 0, "automation-2"),
                                   ("speed-module", 4, 0, "speed-module"),
                                   ("transport-belt", 10, 200, "")))
        for item, _need, held, _tech in ch.bill:
            self.assertEqual(held, self.have.get(item, 0), item)
        self.assertEqual(ch.lines[1:], (
            "paste plant: short: speed-module 4 of 0 held, assembling-machine-1 5 of 3 held, "
            "assembling-machine-2 2 of 0 held",
            "paste plant: needs research: speed-module (speed-module), "
            "assembling-machine-1 (automation), assembling-machine-2 (automation-2)"))
        print("\n" + "\n".join(ch.lines))

    def test_X20_a_paste_that_builds_at_once_has_no_bill(self):
        from fk.game import write as gwrite
        ch = gwrite.paste(self.game, plant(), (AT[0], AT[1] + 30, 0), name="free", forced=True,
                          catalog=self.cat)
        self.assertEqual(len(ch.pasted), 17)
        self.assertEqual((ch.bill, ch.lines), ((), ("paste free: 17 ghosts built over 17 entities",)))

    def test_X21_one_entity_pasted_as_a_ghost_says_the_same(self):
        """X21: on a game where nothing is free (the same game through a handle that is not
        free) one entity pasted is a ghost, and its bill is its one item."""
        from fk.game import write as gwrite
        from fk.game.game import Game
        g = self.game
        live = Game(g.rcon, g.folder, g.surface, g.force, kind="live", free=False)
        ch = gwrite.paste_entity(live, "assembling-machine-2", (AT[0] + 30, AT[1]), forced=True,
                                 catalog=self.cat)
        self.assertEqual(ch.bill, (("assembling-machine-2", 1, 0, "automation-2"),))
        self.assertEqual(ch.lines, (
            "paste assembling-machine-2: short: assembling-machine-2 1 of 0 held",
            "paste assembling-machine-2: needs research: assembling-machine-2 (automation-2)"))
        ch = gwrite.paste_entity(live, "inserter", (AT[0] + 34, AT[1]), forced=True,
                                 catalog=self.cat)
        self.assertEqual((ch.bill, ch.lines), ((("inserter", 1, 50, ""),), ()))
        # the kit's inserters are of normal quality: a rare one is another item, and none is held
        ch = gwrite.paste_entity(live, "inserter", (AT[0] + 36, AT[1]), attrs={"quality": "rare"},
                                 forced=True, catalog=self.cat)
        self.assertEqual(ch.bill, (("inserter@rare", 1, 0, ""),))
        self.assertEqual(ch.lines, ("paste inserter: short: inserter@rare 1 of 0 held",))


if __name__ == "__main__":
    unittest.main()
