"""Patching a piece the toolkit laid seeds that piece (SPEC S7), with B12 (what a patch changes is
the player's) and S3/S4 (a seed stands; the toolkit completes the route around it).

``fk.build.patch.patch`` names a piece by its module cell and the kind expected there. The
layout it returns carries the piece as the player's seed; the next build starts from that layout
(``standing_layout``) and the piece stands as it is.
"""
import os
import tempfile
import unittest

from fk.build.patch import patch
from fk.layout import text as fkp_text
from fk.layout.record import PLAYER, TOOLKIT
from fk.router.standing import standing_layout
from tests import _buildkit as K
from tests._judgekit import asks, cat, design, judge, route

SRC = '''
a = Src<item=iron-plate> @(0, 0)
b = Dst<item=iron-plate> @(12, 0)
net n: a.take rate=0.5/s -> b.fill rate=0.5/s
'''


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


class Patched(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.d = design(SRC)
        cls.t = asks(cls.d)
        cls.first = route(cls.d, table=cls.t)
        lay = cls.first.layout
        cls.belts = sorted((lay.xy(e), e.key) for e in lay.entities.values()
                           if e.name == "transport-belt" and e.owner == "~n")
        cls.cell, cls.key = cls.belts[len(cls.belts) // 2]

    def patch(self, lay=None, **kw):
        kw.setdefault("expect", "transport-belt")
        kw.setdefault("cell", self.cell)
        return patch(lay or self.first.layout, self.d, "mine", module="", catalog=cat(), **kw)

    def test_S7_the_piece_the_toolkit_laid_was_the_toolkits(self):
        self.assertEqual(self.first.layout.entities[self.key].owned_by, TOOLKIT)

    def test_S7_a_patched_toolkit_piece_is_a_seed_and_the_players(self):
        p = self.patch(replace="fast-transport-belt")
        self.assertTrue(p.hit, p.findings)
        e = p.layout.entities[self.key]
        self.assertEqual(e.name, "fast-transport-belt")
        self.assertEqual(e.attr("seed"), "1")
        self.assertEqual(e.owned_by, PLAYER)
        self.assertEqual(e.attr("patch"), "mine")

    def test_S7_a_patch_that_only_sets_an_attribute_seeds_the_piece_too(self):
        p = self.patch(set={"note": "x"})
        e = p.layout.entities[self.key]
        self.assertEqual((e.attr("note"), e.attr("seed"), e.owned_by), ("x", "1", PLAYER))

    def test_S7_only_the_patched_piece_becomes_a_seed(self):
        p = self.patch(replace="fast-transport-belt")
        seeds = [e.key for e in p.layout.entities.values() if e.attr("seed")]
        self.assertEqual(seeds, [self.key])

    def test_S7_a_piece_the_player_owns_is_changed_but_not_made_a_seed(self):
        lay = self.first.layout
        chest = next(e for e in lay.entities.values() if e.owner == "a/c/m")
        got = patch(lay, self.d, "mine", module="", cell=lay.xy(chest), expect=chest.name,
                    set={"note": "x"}, catalog=cat())
        e = got.layout.entities[chest.key]
        self.assertTrue(got.hit)
        self.assertEqual(e.attr("note"), "x")
        self.assertIsNone(e.attr("seed"))

    def test_S7_a_patch_that_misses_seeds_nothing(self):
        p = self.patch(expect="wooden-chest")
        self.assertFalse(p.hit)
        self.assertFalse([e for e in p.layout.entities.values() if e.attr("seed")])

    def test_S7_the_seed_is_in_the_committed_text(self):
        p = self.patch(replace="fast-transport-belt")
        back = fkp_text.loads(fkp_text.dumps(p.layout, cat()), cat())
        e = back.entities[self.key]
        self.assertEqual((e.name, e.attr("seed"), e.owned_by), ("fast-transport-belt", "1",
                                                                  PLAYER))

    def test_S7_the_next_build_keeps_a_patched_piece_that_serves_the_net(self):
        p = self.patch(replace="fast-transport-belt")
        committed = fkp_text.loads(fkp_text.dumps(p.layout, cat()), cat())
        r = route(self.d, standing_layout(self.d, committed), self.t)
        e = r.layout.entities[self.key]
        self.assertEqual((e.name, e.attr("seed"), e.owned_by), ("fast-transport-belt", "1",
                                                                  PLAYER))
        self.assertEqual(r.layout.xy(e), self.cell)
        self.assertEqual(r.of("n").state, "kept")
        self.assertTrue(judge(self.d, r.layout, self.t).verdict.complete)

    def test_S7_the_next_build_completes_the_route_around_a_patched_piece(self):
        p = self.patch(replace="fast-transport-belt")
        before = [k for c, k in self.belts if c[0] < self.cell[0]]
        after = [k for c, k in self.belts if c[0] > self.cell[0]]
        # a gap upstream of the seed: the route no longer joins
        lay = p.layout.with_entities(remove=[before[-1]])
        self.assertFalse(judge(self.d, lay, self.t).verdict.complete)
        committed = fkp_text.loads(fkp_text.dumps(lay, cat()), cat())
        r = route(self.d, standing_layout(self.d, committed), self.t)
        e = r.layout.entities[self.key]
        self.assertEqual((e.name, e.owned_by, e.attr("seed")), ("fast-transport-belt", PLAYER, "1"))
        self.assertEqual(r.layout.xy(e), self.cell)
        for k in after:
            self.assertEqual(r.layout.xy(r.layout.entities[k]), self.first.layout.xy(
                self.first.layout.entities[k]))
        j = judge(self.d, r.layout, self.t, routed=r)
        self.assertTrue(j.verdict.complete, [f.msg for f in j.findings])

    def test_S7_a_patched_piece_is_never_moved_by_a_later_route_of_its_net(self):
        p = self.patch(replace="fast-transport-belt")
        r1 = route(self.d, standing_layout(self.d, p.layout), self.t)
        r2 = route(self.d, standing_layout(self.d, r1.layout), self.t)
        for r in (r1, r2):
            e = r.layout.entities[self.key]
            self.assertEqual((e.name, e.owned_by), ("fast-transport-belt", PLAYER))
            self.assertEqual(r.layout.xy(e), self.cell)


class Built(unittest.TestCase):
    """The same through the build script: a patch after the route, then the layout committed."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = tmp.name

    BODY = K.FULL.replace(
        "j = judge", "from fk.facts.catalog import Catalog\n"
        "pr = patch(r.layout, d, 'mine', module='', cell=(4, 0), expect='transport-belt',"
        " replace='fast-transport-belt', catalog=Catalog.load())\n"
        "j = judge").replace("write_layout(r.layout", "write_layout(pr.layout")

    def test_S7_the_layout_a_build_writes_holds_the_patched_piece_as_a_seed(self):
        res, lines = K.run(self.dir, self.BODY)
        lay = fkp_text.loads(K.read(self.dir, "out", "lay.fkp"), cat())
        seeds = [e for e in lay.entities.values() if e.attr("seed")]
        self.assertEqual([(e.name, lay.xy(e), e.owned_by) for e in seeds],
                         [("fast-transport-belt", (4, 0), PLAYER)])
        self.assertEqual(seeds[0].attr("patch"), "mine")
