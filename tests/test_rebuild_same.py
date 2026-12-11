"""rebuild-same (exp10 finding 20): a build of the same source gives the same layout, whatever
the build before it wrote (SPEC U4: the same inputs give the same result; SPEC S4: a seed
stands).

- **A seed stands in a kept route** (SPEC S4): a committed route laid through the designer's
  seed keeps every seed piece, though one serves no end. exp10's dh_cd had two seed belts behind
  its driver: the kept route took them up as idle, the next build found its seed missing and
  laid the net again through it, and three builds alternated between two layouts.
- **A fresh build routes the source's seed** however the last build left the net's file.
- **The tools' poles and roboports are not carried over**: ``power/pole<k>`` and
  ``robots/port<k>`` are the toolkit's output, laid again each build; a pole of the designer's
  under another key is carried as before.

The whole-build check is ``tools/rebuild_check.py``.
"""
import os
import shutil
import tempfile
import types
import unittest

from fkcore import centres, design, fkp, flow, route, steps
from fkcore.catalog import Catalog
from tests.test_route import PLATES, build, committed, connected, standing

CAT = Catalog.load()


STEP = {0: (0, -1), 4: (1, 0), 8: (0, 1), 12: (-1, 0)}


def tail_behind(cat, lay, belts):
    """A belt on the free tile behind the first belt of ``belts`` (none points into it), facing
    the same way: a seed piece behind the net's driver, which carries nothing (exp10's dh_cd).
    ``lay`` and ``belts`` are the router's rows; so is the belt."""
    taken = set()
    for e in lay.entities.values():
        taken |= centres.tiles_of(cat, e)
    at = {(e.x, e.y) for e in belts}
    for e in belts:
        dx, dy = STEP[e.dir]
        back = (e.x - dx, e.y - dy)
        t = centres.Entity("~plates/p0", "transport-belt", back[0], back[1], e.dir,
                           {"net": "plates"})
        if back not in at and not centres.tiles_of(cat, t) & taken:
            return t
    raise AssertionError("no free tile behind a belt")


class SeedInAKeptRouteTest(unittest.TestCase):
    def setUp(self):
        self.flat, self.lay = build(PLATES)
        r = route.route_layout(self.flat, self.lay.copy(), CAT)
        self.old = committed(r)
        belts = [e for e in self.old["plates"] if e.name == "transport-belt"]
        self.tail = tail_behind(CAT, r.layout, belts)
        self.old["plates"] = self.old["plates"] + [self.tail]

    def test_a_kept_route_takes_up_what_serves_no_end(self):
        # without its seed, the tail is idle and taken up: the next build found its seed gone
        r = route.route_layout(self.flat, self.lay.copy(), CAT, patch=dict(self.old))
        self.assertIn("1 carrier taken up", r.patched["plates"])
        self.assertNotIn("~plates/p0", r.layout.entities)

    def test_a_seed_piece_that_serves_no_end_stands(self):
        seed = {"plates": [self.tail]}
        r = route.route_layout(self.flat, self.lay.copy(), CAT, patch=dict(self.old),
                               kept_seeds=seed)
        connected(self, self.flat, r)
        self.assertNotIn("plates", r.patched)
        self.assertIn("plates", r.kept)
        self.assertEqual(standing(r, "plates", self.old["plates"]), len(self.old["plates"]))
        # and again: the route kept is the route given
        again = committed(r)
        r2 = route.route_layout(self.flat, self.lay.copy(), CAT, patch=dict(again),
                                kept_seeds=seed)
        self.assertEqual(sorted((e.key, e.name, e.x, e.y, e.dir) for e in committed(r2)["plates"]),
                         sorted((e.key, e.name, e.x, e.y, e.dir) for e in again["plates"]))


class FreshSeedTest(unittest.TestCase):
    def test_a_fresh_build_writes_the_seed_again(self):
        out = tempfile.mkdtemp(prefix="fkfreshseed-")
        self.addCleanup(shutil.rmtree, out, True)
        texts = ["transport-belt 1,1 N", "transport-belt 1,0 N"]
        ctx = types.SimpleNamespace(out=out, fresh=False)
        self.assertIn("seeded with 2 pieces", flow._seed(ctx, "t", "n", texts, "seed"))
        path = design.net_path(out, "t", "n")
        # the route step lays it: the file says routed, its seed line stands
        rec = design.read_net(path)
        design.write_net(out, "t", "n", "routed", rec["ents"], "", seed=rec["seed"], stamp=True)
        self.assertIn("its seed stands", flow._seed(ctx, "t", "n", texts, "seed"))
        self.assertEqual(design.read_net(path)["status"], "routed")
        ctx.fresh = True
        flow._seed(ctx, "t", "n", texts, "seed")
        self.assertEqual(design.read_net(path)["status"], "seeded")


PREV = """fkp 2 factory world
size 40x40
cover power power pole=medium-electric-pole
cover robots robots roboport=roboport
e power/pole0 medium-electric-pole 3,3
e power/pole1 medium-electric-pole 10,3
e power/p2 medium-electric-pole 17,3
e power/mine medium-electric-pole 24,3
e robots/port0 roboport 10,20
cover circuit-poles circuit-poles
e circuit-poles/port-fe_start-gear_ctl medium-electric-pole 30,30
"""


class ToolRowsTest(unittest.TestCase):
    def test_the_tools_poles_and_roboports_are_not_carried_over(self):
        prev = fkp.loads(PREV)
        new = fkp.loads("fkp 2 factory world\nsize 40x40\n")
        self.assertEqual(steps._pinned_covers(new, prev, CAT), 1)
        self.assertEqual(sorted(new.entities), ["power/mine"])
        # 5.0.17: the circuits step's poles (a wire port's pole) are laid again each build too
        self.assertNotIn("circuit-poles", new.covers)
        self.assertEqual(sorted(new.covers), ["power", "robots"])


if __name__ == "__main__":
    unittest.main()
