"""The upgrade call keeps the record (X13, X17): an ordered upgrade moves the entity's row to
the new name, keeping its key, net and the paste that pasted it."""
import unittest

from fk.game import write as W, record as REC
from tests.test_game_write import GameCase


class TestUpgradeRecord(GameCase):

    def test_X13_X17_an_upgrade_moves_the_row_to_the_new_name(self):
        g = self.game(tick=250)
        REC.save(REC.Record((REC.Row((1, 0), "transport-belt", "~n/b", "n", "stage1", 10),
                             REC.Row((0, 0), "wooden-chest", "s/c", None, "stage1", 10))),
                 g.folder)
        ch = W.upgrade(g, (1, 0), "transport-belt", "fast-transport-belt")
        self.assertEqual(ch.findings, ())
        rec = REC.load(g.folder)
        self.assertIsNone(rec.at((1, 0), "transport-belt"))
        r = rec.at((1, 0), "fast-transport-belt")
        self.assertEqual((r.key, r.net, r.by, r.tick), ("~n/b", "n", "stage1", 250))
        self.assertIsNotNone(rec.at((0, 0), "wooden-chest"))          # the rest untouched
        self.assertEqual(len(rec.rows), 2)

    def test_X13_X17_a_refused_upgrade_leaves_the_record(self):
        g = self.game(replies={"edit": [{"r": "refused", "old": None}]})
        rows = (REC.Row((1, 0), "transport-belt", "~n/b", "n", "stage1", 10),)
        REC.save(REC.Record(rows), g.folder)
        ch = W.upgrade(g, (1, 0), "transport-belt", "fast-transport-belt")
        self.assertEqual([f.code for f in ch.findings], ["upgrade-refused"])
        self.assertEqual(REC.load(g.folder).rows, rows)

    def test_X17_an_upgrade_of_what_the_record_lacks_adds_no_row(self):
        g = self.game()
        W.upgrade(g, (1, 0), "transport-belt", "fast-transport-belt")
        self.assertEqual(REC.load(g.folder).rows, ())


if __name__ == "__main__":
    unittest.main()
