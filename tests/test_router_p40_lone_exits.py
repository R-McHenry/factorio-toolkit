"""Two lone underground exits must not pair (F1, H1; router pass 40).

The game links an underground end with the first end of its name on its axis along its tunnel
side within its reach; two exits whose tunnels meet (back to back, nothing between) it links by
turning one round as it builds them (``carriers._pair_undergrounds``' ``facing``). A lane stop
(pass 38) is a lone exit, so two of them, or a stop and another lone exit, back to back break
one of them.

The design: pass 38's processing unit line (``tests/_pass18kit.PU``), whose ``out`` net starts
with a lane stop at (10, 29) heading east, plus a player's lone exit at (8, 29) heading west:
an exit there would have its tunnel meet the stop's.
"""
import unittest

from tests import _pass18kit as K

LONE = "underground-belt 0,0 W ug=out\n"


def _design():
    K.ENTS["lone.ent"] = LONE
    return K.made(K.PU + 'x = Literal<file="ents/lone.ent"> @(8, 29)\n')


def _moved(layout, ents):
    """``ents`` (route pieces of another design's layout) as pieces of ``layout``'s node."""
    import dataclasses
    from fk.geom.transform import Piece
    out = []
    for e in ents:
        x, y = e.piece.xy(e.piece._node)
        out.append(dataclasses.replace(e, piece=Piece(x, y, e.piece.dir(e.piece._node),
                                                      layout.node)))
    return out


def setUpModule():
    K.force_all()


def tearDownModule():
    K.force_clear()


class Judge(unittest.TestCase):
    """The judge reads a turned pair as the game builds it."""

    def test_F1_two_lone_exits_back_to_back_are_a_finding_and_not_connected(self):
        """The plain line's routed layout (stop at 10,29 heading east) with the player's exit
        at 8,29 heading west: ``ug-turned`` names both, and ``out`` is not connected."""
        from fk.judge import calls as judgecalls
        from tests._judgekit import cat
        d0, t0 = K.made(K.PU)
        r0, j0 = K.at_round(d0, t0, 2)
        self.assertTrue(j0.verdict.complete, j0.lines)
        d, t = _design()
        from fk.router.standing import standing_layout
        stand = standing_layout(d)
        placed = [e for e in r0.layout.entities.values() if e.owner.startswith("~")]
        lay = stand.with_entities(add=_moved(stand, placed))
        j = judgecalls.judge(d, lay, t, catalog=cat())
        turned = [f for f in j.findings if f.code == "ug-turned"]
        self.assertEqual(len(turned), 1, [f.text() for f in j.findings])
        self.assertIn("x/1", turned[0].msg)
        self.assertIn("~out/u0", turned[0].msg)
        self.assertEqual(turned[0].where, "out")
        self.assertFalse(j.of("out").connected)
        self.assertFalse(j.verdict.complete)

    def test_F1_net_met_reads_it_too(self):
        """The router's own test of a net (``net_met``) reads the turned pair: not met."""
        from fk.judge import calls as judgecalls
        from tests._judgekit import cat
        d0, t0 = K.made(K.PU)
        r0, _j0 = K.at_round(d0, t0, 2)
        d, t = _design()
        from fk.router.standing import standing_layout
        stand = standing_layout(d)
        lay = stand.with_entities(add=_moved(
            stand, [e for e in r0.layout.entities.values() if e.owner.startswith("~")]))
        self.assertFalse(judgecalls.net_met(d, lay, t, "out", catalog=cat()))


class Router(unittest.TestCase):
    """The router never places a lone exit where the game would link it with another end."""

    @classmethod
    def setUpClass(cls):
        cls.d, cls.t = _design()
        cls.r, cls.j = K.at_round(cls.d, cls.t, 2)

    def test_F1_no_turned_pair_in_the_routed_layout(self):
        """No ``ug-turned`` finding: the stop heading east is not offered beside the player's
        exit (the only stop that passes ``out``'s lane heads east, so the route has none)."""
        self.assertEqual([f.text() for f in self.j.findings if f.code == "ug-turned"], [])
        lay = self.r.layout
        for e in lay.entities.values():
            if e.owner == "~out" and e.name.endswith("underground-belt") and e.attr("ug") == "out":
                self.assertNotEqual((lay.xy(e), lay.dir(e)), ((10, 29), 4))

    def test_F1_turned_at_reads_the_game_rule(self):
        """``lanesearch._turned_at``: an end behind the tile whose tunnel faces it, within the
        longest jump, any tier; an end facing away, or past the jump, is no link."""
        from fk.router.search import lanesearch as ls
        from fk.router.search import route

        class Tree:
            costs = {"max_ug": 5}

            def __init__(self, ends):
                sp = route.Spans({0: set(), 1: set()}, ends=ends)
                for t, (_n, h, _u) in ends.items():
                    sp[h % 2].add(t)
                self.grid = type("G", (), {"spans": sp})()
        e = 1                                   # heading east
        self.assertTrue(ls._turned_at(Tree({(8, 0): ("underground-belt", 3, "out")}), (10, 0), e))
        self.assertTrue(ls._turned_at(Tree({(8, 0): ("fast-underground-belt", 1, "in")}),
                                      (10, 0), e))
        self.assertFalse(ls._turned_at(Tree({(8, 0): ("underground-belt", 1, "out")}), (10, 0), e))
        self.assertFalse(ls._turned_at(Tree({(4, 0): ("underground-belt", 3, "out")}), (10, 0), e))
        self.assertFalse(ls._turned_at(Tree({(12, 0): ("underground-belt", 3, "out")}), (10, 0), e))


if __name__ == "__main__":
    unittest.main()
