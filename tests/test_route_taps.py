"""3.0, several inserters on one machine (Rory, 2026-11-01: "a net needs two or 3 inserters on the
same machine, a common case in seablock earlygame"): where the best hand the force can build
carries less than a machine takes or puts on a belt net, the router lays k of them (the
finish, W16: the old engines' count per machine, ``Routed.sizing["taps"]`` capped at
TAPS_MAX, is gone; these tests read the flow the sizing asks, ``sizing["need"]``, over one
hand's rate, which is what that count was). Nothing read (a lab, a paper game): 3.9.5 counts them in the best rung the
catalog has; a pinned hand (`route --hand inserter`) in itself."""
import json
import math
import os
import shutil
import tempfile
import unittest
from unittest import mock

from fkcore import avail, lanes, route
from fkcore import script as scriptmod
from fkcore.catalog import Catalog

CAT = Catalog.load()

CABLE = """module Cab box (0,0) (19,13) {
  q  = Chest<requester, item=copper-plate, rate=2> @(1, 6)
  a1 = Assembler<recipe=copper-cable> @(8, 3)
  a2 = Assembler<recipe=copper-cable> @(8, 10)
  b  = Chest<provider> @(18, 6)
  net cu: q -> a1, a2
  net k: a1, a2 -> b
}
h = Cab @(2, 2)
"""


def _row(name, stock, enabled):
    return {"entity": name, "item": name, "stock": stock, "known": True, "enabled": enabled}



def _run_keeping_sizing(path, sizing, **kw):
    """scriptmod.run_fkb(path) with ``sizing`` (a dict) given the last route's ``Routed.sizing``: the
    build's own sizing (its ``RouteCtx``'s need and hand rate), gone on return (5.0)."""
    real = route.route_layout

    def spy(*a, **k):
        r = real(*a, **k)
        sizing.clear()
        sizing.update(r.sizing)
        return r
    with mock.patch.object(route, "route_layout", spy):
        return scriptmod.run_fkb(path, resume=False, **kw)


def hands_asked(sizing, net, key, side, hand):
    """How many ``hand`` inserters the flow the sizing asks at machine ``key``'s ``side`` of
    ``net`` takes: the flow over what one carries (onto a belt for a driver)."""
    rate = lanes.inserter_rate(hand, 1, 1, onto_belt=side == "out", cat=CAT)
    return max(1, math.ceil(sizing["need"].get((net, key, side), 0.0) / rate - 1e-9))


class TapsTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fktaps-")
        self.addCleanup(shutil.rmtree, self.dir, True)
        # 3.9.5: the stock this test reads stays here (every build sizes its links in it now)
        saved = avail._snapshot
        avail._snapshot = avail.Snapshot()
        self.addCleanup(setattr, avail, "_snapshot", saved)
        os.makedirs(os.path.join(self.dir, "out"))
        for name, text in (("t.fk", CABLE),
                           ("nauvis.surface", "surface nauvis\nterrain none\n"
                                              "place t = t origin 0,0 rot 0 box 0,0 29,29\n"),
                           ("nauvis.build.fkb", "unread hand=fast-inserter pole=medium-electric-pole\n"
                                                "read_surface nauvis\nread_terrain none\n"
                                                "elaborate\nplace --keep pinned\n"
                                                "route --only stale --hand any --ug yellow\nwrite_layout\n")):
            with open(os.path.join(self.dir, name), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)

    def route(self, fast):
        if fast is not None:
            with open(os.path.join(self.dir, "out", "avail.json"), "w", encoding="utf-8") as fh:
                json.dump({"tick": 1, "force": "player", "surface": "nauvis", "networks": 1,
                           "entities": [_row("inserter", 50, True),
                                        _row("fast-inserter", 50 if fast else 0, fast)],
                           "recipes": [], "research": {}}, fh)
        self.sizing = {}
        code, ctx = _run_keeping_sizing(os.path.join(self.dir, "nauvis.build.fkb"), self.sizing,
                                        cat=CAT, echo=lambda _l: None)
        self.assertEqual(code, 0, ctx.log)
        lay = ctx.layouts["t"]
        out = {}
        for e in lay.entities.values():
            if "inserter" in e.name and e.owner.startswith("~"):
                out[e.owner[1:]] = out.get(e.owner[1:], 0) + 1
        return out

    def test_plain_inserters_double_up_on_two_cable_a_second(self):
        # an assembler makes 2-3 cable/s; a plain inserter puts 1.2/s on a belt: 2-3 out of each
        n = self.route(fast=False)
        k = hands_asked(self.sizing, "h/k", "h/a1/m0", "out", "inserter")
        self.assertIn(k, (2, 3))
        self.assertGreaterEqual(n["h/k"], 2 * k + 1)   # k out of each assembler, 1+ into the chest

    def test_one_chest_loads_its_belt_from_two_sides(self):
        # Rory, 11-01: "one chest can definately fill one belt from multiple sides": the belt
        # wraps the 1x1 requester and takes a plain inserter on each side it passes
        n = self.route(fast=False)
        self.assertGreaterEqual(hands_asked(self.sizing, "h/cu", "h/q/c0", "out", "inserter"), 2)
        self.assertGreaterEqual(n["h/cu"], 4)     # 2+ loaders, 1 into each assembler

    def test_one_fast_inserter_is_enough(self):
        self.route(fast=True)
        self.assertEqual(hands_asked(self.sizing, "h/k", "h/a1/m0", "out", "fast-inserter"), 1)

    def test_nothing_read_sizes_in_the_fast_inserter(self):
        # 3.9.5 (Rory 11-14): with no stock read every link got one hand, whatever it carried;
        # now they are counted in the best rung the catalog has (the fast inserter, 2.5/s), as a
        # build with a stock read always did: the provider chest takes 4 cable/s, so two hands
        n = self.route(fast=None)
        self.assertEqual(self.sizing["hand"], 2.5)
        more = {k: hands_asked(self.sizing, *k, "fast-inserter") for k in self.sizing["need"]}
        self.assertEqual({k: n for k, n in more.items() if n > 1}, {("h/k", "h/b/c0", "in"): 2})
        self.assertGreaterEqual(n["h/k"], 4)

    def test_a_pinned_hand_is_sized_in_itself(self):
        # `route --hand inserter`: nothing raises those later, so the count is in plain hands
        path = os.path.join(self.dir, "nauvis.build.fkb")
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text.replace("--hand any", "--hand inserter"))
        self.route(fast=None)
        self.assertEqual(hands_asked(self.sizing, "h/k", "h/a1/m0", "out", "inserter"), 3)     # 2/s over 0.86/s

    def test_two_machines_side_by_side_take_two_hands(self):
        # Rory, 11-02: "two machines next to eachother that need more than 1 inserter? Like a ore
        # crusher next to a liquefier": a direct link is sized like a tap, 2 cable/s over 1.2/s
        with open(os.path.join(self.dir, "t.fk"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(PAIR)
        n = self.route(fast=False)
        self.assertGreaterEqual(n["h/k"], 2)
        ctx = route.RouteCtx(need=self.sizing["need"], hand_rate=self.sizing["hand"])
        self.assertEqual(route._link_k("h/k", "h/a/m0", "h/c/m0", ctx=ctx), n["h/k"])

    def test_two_machines_side_by_side_one_fast_hand(self):
        with open(os.path.join(self.dir, "t.fk"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(PAIR)
        self.assertEqual(self.route(fast=True)["h/k"], 1)


PAIR = """module Pair box (0,0) (15,9) {
  q  = Chest<requester, item=copper-plate, rate=2> @(1, 3)
  fe = Chest<requester, item=iron-plate, rate=2> @(14, 3)
  a  = Assembler<recipe=copper-cable> @(5, 3)
  c  = Assembler<recipe=electronic-circuit> @(9, 3)
  net cu: q -> a
  net fe: fe -> c
  b  = Chest<provider> @(9, 8)
  net k: a -> c
  net ec: c -> b
}
h = Pair @(2, 2)
"""


if __name__ == "__main__":
    unittest.main()
