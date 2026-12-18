"""A paste that turns a piece where it stands (SPEC: X10, K16, K9; pass 45).

The story's defect (g_turned_built): i6 pasted the belt at -5,-18 again facing east where it stood
facing south. The game orders the old belt out and pastes the ghost turned; robots take the one and
build the other, so the same name stands on the same cell again. The built test waited for that
name to leave the cell and never held. Now the paste reports the piece as turned, and the paste
is built once the piece stands facing the paste's way (not a ghost, not ordered out). A built
wait that never holds names what of the paste is not built (K9).
"""
import os
import unittest

from fk.game import write as W
from fk.game.write import Changed
from fk.geom import Node
from fk.layout import InstRec, Layout, save as save_layout
from fk.planner import conditions as C
from fk.planner.play import Play, play, undone_lines, unbuilt
from tests import _fake_link as F
from tests._fake_planner import FakePlanner
from tests.test_game_read import CAT, at

M = 3600
BELT = "fast-transport-belt"
CELL = (-5, -18)
INSTS = {"s": InstRec("s", "S", 0, 0)}
PLAN = "b: paste b.fkp @0,0 ghosts\n[when built b, warn built]"


def L(d, name="b"):
    lay = Layout(name=name, node=Node(name), insts=INSTS)
    return lay.with_entities(add=[lay.entity("s/b", BELT, CELL[0], CELL[1], d, ())])


def turned_paste(a=None):
    """What the paste of the belt turned from south (8) to east (4) changed."""
    return Changed(call="paste", pasted=((CELL, BELT, "s/b"),), ordered=((CELL, BELT),),
                   turned=((CELL, BELT, 8, 4),))


class ThePasteSaysWhatItTurned(unittest.TestCase):
    def game(self, **kw):
        g = F.FakeGame(**kw)
        self.addCleanup(g.cleanup)
        return g

    def reply(self, d_old):
        r = at(BELT, CELL, d_old)
        return {"built": 1, "revived": 0, "failed": 0, "filled": 0,
                "marked": [{"n": BELT, "x": r["x"], "y": r["y"], "d": d_old}]}

    def test_X10_a_piece_pasted_turned_where_it_stands_is_ordered_out_and_listed_turned(self):
        g = self.game(replies={"paste": self.reply(8)})
        ch = W.paste(g, L(4), name="b", catalog=CAT)
        self.assertEqual(ch.ordered, ((CELL, BELT),))
        self.assertEqual(ch.turned, ((CELL, BELT, 8, 4),))
        self.assertTrue(any("turned where it stands" in x for x in ch.lines), ch.lines)
        self.assertEqual(g.log_rows()[-1]["changed"]["turned"], [[list(CELL), BELT, 8, 4]])

    def test_X10_another_piece_ordered_out_is_not_turned(self):
        r = at("wooden-chest", CELL)
        g = self.game(replies={"paste": {"built": 1, "marked": [
            {"n": "wooden-chest", "x": r["x"], "y": r["y"], "d": 0}]}})
        ch = W.paste(g, L(4), name="b", catalog=CAT)
        self.assertEqual(ch.ordered, ((CELL, "wooden-chest"),))
        self.assertEqual(ch.turned, ())


class BuiltReadsTheDirection(unittest.TestCase):
    def look(self, *, ghost, old, new):
        """The belt's cell: the ghost turned (``ghost``), the old one ordered out (``old``), the
        new one standing turned (``new``)."""
        g = frozenset({(CELL, BELT)}) if ghost else frozenset()
        st = frozenset({(CELL, BELT)}) if (old or new) else frozenset()
        fa = frozenset({(CELL, BELT, 4)}) if new else frozenset()
        return C.Look(ghost_cells=g, standing_cells=st, standing_facing=fa)

    def test_K16_a_turned_piece_is_built_once_it_stands_turned(self):
        p = Play(PLAN, 0)
        acted = []

        def act(a):
            acted.append((now[0], a.text))
            return turned_paste()
        now = [0]
        for t in range(0, 10 * M, 600):
            now[0] = t
            before = t < 3 * M
            if p.look(t, lambda: self.look(ghost=before, old=before, new=not before), act):
                break
        self.assertEqual([t for t, x in acted if x == "warn built"], [3 * M])
        self.assertEqual(p.actions[0].built, 3 * M)

    def test_K16_the_same_name_on_the_cell_facing_the_old_way_is_not_built(self):
        s = Play(PLAN, 0).names["b"]
        s.pasted, s.ordered, s.turned = (frozenset({(CELL, BELT)}), frozenset({(CELL, BELT)}),
                                       frozenset({(CELL, BELT, 4)}))
        # the old belt taken, the ghost gone, but the belt standing faces the old way
        lk = C.Look(standing_cells=frozenset({(CELL, BELT)}),
                    standing_facing=frozenset({(CELL, BELT, 8)}))
        self.assertEqual(unbuilt(s, lk), (("turned", CELL, BELT),))
        # the old belt still ordered out under the ghost
        lk = C.Look(ghost_cells=frozenset({(CELL, BELT)}), standing_cells=frozenset({(CELL, BELT)}))
        self.assertEqual(unbuilt(s, lk), (("ghost", CELL, BELT), ("turned", CELL, BELT)))
        lk = C.Look(standing_cells=frozenset({(CELL, BELT)}),
                    standing_facing=frozenset({(CELL, BELT, 4)}))
        self.assertEqual(unbuilt(s, lk), ())

    def test_K16_something_else_ordered_out_still_waits_for_its_name_to_go(self):
        s = Play(PLAN, 0).names["b"]
        s.pasted, s.ordered, s.turned = (frozenset({(CELL, BELT)}),
                                       frozenset({(CELL, BELT), ((0, 0), "wooden-chest")}),
                                       frozenset({(CELL, BELT, 4)}))
        lk = C.Look(standing_cells=frozenset({(CELL, BELT), ((0, 0), "wooden-chest")}),
                    standing_facing=frozenset({(CELL, BELT, 4), ((0, 0), "wooden-chest", 0)}))
        self.assertEqual(unbuilt(s, lk), (("ordered out", (0, 0), "wooden-chest"),))

    def test_K16_the_turned_cell_is_read_while_the_paste_is_pending(self):
        p = Play(PLAN, 0)
        p.look(0, lambda: self.look(ghost=True, old=True, new=False), turned_paste)
        self.assertIn((CELL, BELT), p.pending_built())

    def test_K8_a_checkpoint_keeps_what_a_paste_turned(self):
        p = Play(PLAN, 0)
        p.look(0, lambda: self.look(ghost=True, old=True, new=False), turned_paste)
        q = Play(PLAN, 0)
        q.restore(p.snapshot())
        self.assertEqual(q.names["b"].turned, frozenset({(CELL, BELT, 4)}))

    def test_K9_a_built_wait_that_never_holds_names_what_is_not_built(self):
        p = Play(PLAN, 0)
        for t in (0, 600):
            p.look(t, lambda: self.look(ghost=True, old=True, new=False), turned_paste)
        lines = undone_lines(p)
        self.assertEqual(len(lines), 2, lines)          # the when, and the warn waiting on it
        self.assertIn("b not built: 1 ghost, 1 turned piece not yet standing turned", lines[0])
        self.assertIn(f"{BELT} at -5,-18 (ghost)", lines[0])


class ThePlayOnAFakePlanner(unittest.TestCase):
    """The repro's plan: a pastes the belt facing south; b (ghosts) pastes it facing east; the old
    belt is ordered out under the ghost until robots swap them at 2 minutes."""

    def test_X10_K16_the_turned_paste_is_built_when_the_belt_stands_turned(self):
        def dump(t):
            if t < 2 * M:
                return F.dump(at(BELT, CELL, 8, dec=True), at(BELT, CELL, 4, g=True), tick=t)
            return F.dump(at(BELT, CELL, 4), tick=t)
        old = at(BELT, CELL, 8)
        free = {"built": 1, "revived": 1, "failed": 0, "filled": 0, "marked": []}
        marks = dict(free, revived=0, marked=[{"n": BELT, "x": old["x"], "y": old["y"], "d": 8}])
        g = FakePlanner(dump=dump, replies={"paste": F.Queue([free, marks])})
        g.states["start"] = 0
        self.addCleanup(g.cleanup)
        save_layout(L(8, "a"), os.path.join(g.folder, "a.fkp"), CAT)
        save_layout(L(4, "b"), os.path.join(g.folder, "b.fkp"), CAT)
        text = ("from start\n[ a: paste a.fkp @0,0\n  b: paste b.fkp @0,0 ghosts\n"
                "  when built:b\n  stop \"look\" ]")
        rec = play(text, g, base_dir=g.folder)
        rows = {r.name: r for r in rec.actions if r.name}
        self.assertEqual(rows["b"].changed.turned, ((CELL, BELT, 8, 4),))
        self.assertGreaterEqual(rows["b"].built, 2 * M)
        self.assertLess(rows["b"].built, 3 * M)
        self.assertEqual(rec.undone, ())


if __name__ == "__main__":
    unittest.main()
