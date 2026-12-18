"""The one record of what the toolkit's writes pasted in a game (X17).

Each entity's key, its net, and the paste or call that pasted it, kept with the game folder; the
only source for "this is the toolkit's"; it informs and removes nothing. ``dropped`` is what the
record has that a layout no longer holds (X11 ``--dropped``).
"""
import os
import tempfile
import unittest

from fk.game import record as REC
from fk.game.write import Changed
from fk.layout import Layout
from fk.geom import Node


def L(*rows, name="t"):
    lay = Layout(name=name, node=Node(name or "x"))
    return lay.with_entities(add=[lay.entity(*r) for r in rows])


def pasted(by, tick, *rows, removed=()):
    return Changed(call="paste", tick=tick, pasted=tuple(rows), removed=tuple(removed), by=by)


class RecordTest(unittest.TestCase):
    def test_X17_a_write_adds_a_row_with_key_net_and_what_pasted_it(self):
        rec = REC.update(REC.Record(), pasted("base", 7, ((0, 0), "wooden-chest", "smelt/c"),
                                            ((1, 0), "transport-belt", "~iron/b1")))
        chest = rec.at((0, 0), "wooden-chest")
        self.assertEqual((chest.key, chest.net, chest.by, chest.tick), ("smelt/c", None, "base", 7))
        belt = rec.at((1, 0), "transport-belt")
        self.assertEqual((belt.key, belt.net), ("~iron/b1", "iron"))

    def test_X17_L2_a_row_is_one_cell_and_name_a_later_write_takes_it_over(self):
        rec = REC.update(REC.Record(), pasted("a", 1, ((0, 0), "wooden-chest", "a/c")))
        rec = REC.update(rec, pasted("b", 2, ((0, 0), "wooden-chest", "b/c"),
                                   ((0, 0), "iron-chest", "b/i")))
        self.assertEqual(len(rec.rows), 2)
        self.assertEqual(rec.at((0, 0), "wooden-chest").by, "b")
        self.assertEqual(rec.at((0, 0), "iron-chest").key, "b/i")

    def test_X17_a_removal_drops_its_row(self):
        rec = REC.update(REC.Record(), pasted("a", 1, ((0, 0), "wooden-chest", "a/c"),
                                            ((2, 0), "wooden-chest", "a/d")))
        rec = REC.update(rec, Changed(call="remove", tick=3, removed=(((2, 0), "wooden-chest"),)))
        self.assertEqual(rec.keys(), ("a/c",))
        self.assertIsNone(rec.at((2, 0), "wooden-chest"))

    def test_X17_a_write_that_pastes_nothing_leaves_the_record_as_it_was(self):
        rec = REC.update(REC.Record(), pasted("a", 1, ((0, 0), "wooden-chest", "a/c")))
        same = REC.update(rec, Changed(call="turn", tick=4,
                                       changed=(((0, 0), "wooden-chest", "direction", 0, 4),)))
        self.assertEqual(same.rows, rec.rows)

    def test_X17_kept_with_the_game_folder_and_read_back_the_same(self):
        rec = REC.update(REC.Record(), pasted("a", 1, ((3, 1), "wooden-chest", "a/c"),
                                            ((0, 0), "transport-belt", "~n/b")))
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(REC.load(d).rows, ())          # none yet: empty
            REC.save(rec, d)
            self.assertTrue(os.path.exists(os.path.join(d, REC.FILE)))
            back = REC.load(d)
        self.assertEqual(set(back.rows), set(rec.rows))


class DroppedTest(unittest.TestCase):
    def setUp(self):
        rec = REC.update(REC.Record(), pasted("stage1", 1, ((0, 0), "wooden-chest", "s/a"),
                                            ((1, 0), "wooden-chest", "s/b"),
                                            ((2, 0), "wooden-chest", "s/c")))
        rec = REC.update(rec, pasted("stage1-east", 2, ((9, 0), "wooden-chest", "e/a")))
        self.rec = REC.update(rec, pasted("other", 3, ((5, 5), "iron-chest", "o/a")))

    def cells(self, rows):
        return sorted((r.cell, r.name) for r in rows)

    def test_X11_X17_dropped_is_what_pastes_of_this_layout_pasted_and_it_no_longer_holds(self):
        lay = L(("s/a", "wooden-chest", 0, 0, None, ()), ("s/c", "wooden-chest", 2, 0, None, ()),
                name="stage1")
        self.assertEqual(self.cells(REC.dropped(self.rec, lay)), [((1, 0), "wooden-chest")])

    def test_X11_a_layout_with_no_name_drops_from_every_row(self):
        lay = L(("s/a", "wooden-chest", 0, 0, None, ()), name="")
        self.assertEqual(self.cells(REC.dropped(self.rec, lay)),
                         [((1, 0), "wooden-chest"), ((2, 0), "wooden-chest"),
                          ((5, 5), "iron-chest"), ((9, 0), "wooden-chest")])

    def test_X11_of_keeps_to_the_pastes_whose_name_starts_with_it(self):
        lay = L(("s/a", "wooden-chest", 0, 0, None, ()), name="")
        self.assertEqual(self.cells(REC.dropped(self.rec, lay, of="stage1")),
                         [((1, 0), "wooden-chest"), ((2, 0), "wooden-chest"),
                          ((9, 0), "wooden-chest")])

    def test_X11_G17_the_layout_is_read_where_it_was_pasted(self):
        lay = L(("s/a", "wooden-chest", -10, 0, None, ()), ("s/b", "wooden-chest", -9, 0, None, ()),
                ("s/c", "wooden-chest", -8, 0, None, ()), name="stage1")
        self.assertEqual(REC.dropped(self.rec, lay, at=(10, 0, 0)), ())

    def test_X17_the_record_informs_dropped_removes_nothing_from_it(self):
        before = self.rec.rows
        REC.dropped(self.rec, L(name="stage1"))
        self.assertEqual(self.rec.rows, before)


class SurfacesTest(unittest.TestCase):
    """X17, K26: a row carries its surface; a write keeps to its own surface's rows and a reader
    asks for one surface's. Rows written before rows carried a surface count on any."""

    def setUp(self):
        self.rec = REC.update(REC.Record(), pasted("ground", 1, ((0, 0), "assembling-machine-1",
                                                               "g/a")), "nauvis")
        self.rec = REC.update(self.rec, pasted("deck", 2, ((0, 0), "assembling-machine-1", "d/a")),
                              "platform-1")

    def test_X17_K26_the_same_cell_and_name_on_two_surfaces_are_two_rows(self):
        self.assertEqual(len(self.rec.rows), 2)
        self.assertEqual(self.rec.on("nauvis").at((0, 0), "assembling-machine-1").by, "ground")
        self.assertEqual(self.rec.on("platform-1").at((0, 0), "assembling-machine-1").by, "deck")

    def test_X17_K26_a_removal_drops_only_its_own_surfaces_row(self):
        rec = REC.update(self.rec, Changed(call="remove", tick=3,
                                           removed=(((0, 0), "assembling-machine-1"),)),
                         "platform-1")
        self.assertEqual([(r.surface, r.by) for r in rec.rows], [("nauvis", "ground")])

    def test_X17_K26_an_upgrade_renames_only_its_own_surfaces_row(self):
        rec = REC.renamed(self.rec, (0, 0), "assembling-machine-1", "assembling-machine-2", 5,
                          "platform-1")
        self.assertEqual(rec.on("platform-1").at((0, 0), "assembling-machine-2").by, "deck")
        self.assertIsNotNone(rec.on("nauvis").at((0, 0), "assembling-machine-1"))

    def test_X11_K26_dropped_reads_only_its_own_surface(self):
        lay = L(name="deck")
        got = REC.dropped(self.rec, lay, surface="platform-1")
        self.assertEqual([(r.surface, r.by) for r in got], [("platform-1", "deck")])
        self.assertEqual(REC.dropped(self.rec, L(name="ground"), surface="platform-1"), ())

    def test_X17_K26_kept_and_read_back_with_surfaces_and_an_old_row_counts_on_any(self):
        with tempfile.TemporaryDirectory() as d:
            REC.save(self.rec, d)
            with open(os.path.join(d, REC.FILE), "a", encoding="utf-8") as f:
                f.write('{"by": "old", "cell": [5, 5], "key": "o/c", "name": "wooden-chest", '
                        '"net": null, "tick": 0}\n')
            back = REC.load(d)
        self.assertEqual({(r.surface, r.by) for r in back.rows},
                         {("nauvis", "ground"), ("platform-1", "deck"), (None, "old")})
        self.assertIsNotNone(back.on("platform-1").at((5, 5), "wooden-chest"))
        self.assertIsNotNone(back.on("nauvis").at((5, 5), "wooden-chest"))
        self.assertEqual(back.on("platform-1").at((0, 0), "assembling-machine-1").by, "deck")


if __name__ == "__main__":
    unittest.main()
