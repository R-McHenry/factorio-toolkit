"""4.2.0 (Rory, 2026-12-03: "a special buffer that can only be dumped into"): ``Void``, the end
of a net where items are destroyed. Laid out and routed as a 1x1 chest, never built (dnp): its
inserter drops onto the lava or platform-space tile it stands on. The model takes it as an
unlimited sink; nothing takes from it. Lab, 2026-12-03: two Voids on lava destroyed 337 plates a
minute, as fast as the one inserter feeding the belt brought them (docs/RELEASE-4.2.md)."""
import os
import shutil
import tempfile
import unittest

from fkcore import hand, lang, rates, terrain
from fkcore import build as B, buildrun
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate

CAT = Catalog.load()
DUMP = "src = Chest<infinity, item=stone> @(10, 10)\nv = Void @(20, 10)\nnet dump: src -> v\n"


def flat_of(src):
    f = lang.parse(src, "<t>")
    return elaborate(f, dict(f.modules), CAT)


def codes(flat):
    return sorted(c.code for c in flat.checks)


class VoidKindTest(unittest.TestCase):
    def test_void_is_a_sink_that_takes_anything(self):
        flat = flat_of(DUMP)
        (m,) = [m for k, m in flat.machines.items() if k.startswith("v/")]
        self.assertTrue(m.sink)
        self.assertIsNone(m.drain)
        self.assertIsNone(m.takes)
        self.assertEqual(m.makes, {})
        self.assertEqual(m.extra.get("role"), "void")
        self.assertEqual(flat.insts["v"].kind, "Void")

    def test_item_narrows_what_it_takes(self):
        flat = flat_of("v = Void<item=stone>\n")
        (m,) = flat.machines.values()
        self.assertEqual(m.takes, frozenset({"stone"}))

    def test_no_rate_or_chest(self):
        for bad in ("rate=5", "limit=4", "chest=iron-chest"):
            with self.assertRaises(Exception) as cm:
                flat_of(f"v = Void<{bad}>\n")
            self.assertIn("void", str(cm.exception))

    def test_nothing_takes_from_it(self):
        flat = flat_of("s = Chest<infinity, item=stone>\nv = Void\no = Chest<provider>\n"
                       "net a: s -> v\nnet b: v -> o\n")
        text = " ".join(c.msg for c in flat.checks if c.code == "cannot-carry")
        self.assertIn("it is a Void, where items are destroyed: nothing takes from it", text)

    def test_the_model_takes_all_it_is_fed(self):
        f = lang.parse("s = Chest<requester, item=stone, rate=5>\nv = Void\nnet a: s -> v\n", "<t>")
        flat = elaborate(f, dict(f.modules), CAT)
        self.assertNotIn("no-taker", codes(flat))
        model = rates.solve(flat)
        text = rates.report(model)
        self.assertRegex(text, r"\n  v +Void +1 +1\.000 +sink")
        self.assertRegex(text, r"\n  a +stone +5\.000 +0\.000 +0\.000 +5\.000 +0\.000")


def void_build(game):
    d = B.read_surface(game, "t", cat=CAT,
                       unread={"hand": "fast-inserter", "pole": "medium-electric-pole"})
    d = B.read_terrain(d, "map")
    d = B.elaborate(d)
    d = B.place(d)
    d = B.route(d, ug="yellow")
    d = B.cover_power(d, pole="medium-electric-pole")
    d = B.floorplan(d)
    d = B.checks(d)
    return B.write_layout(d)


class VoidBuildTest(unittest.TestCase):
    """A paper Vulcanus: a lava strip, a chest on ground and a Void on the lava."""

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fkvoid-")
        lava = frozenset((x, y) for x in range(20, 26) for y in range(0, 30))
        terrain.save(terrain.Terrain("vulcanus", (-10, -10, 59, 59), 1, {}, frozenset(), lava, [],
                                     {}), os.path.join(self.dir, "map.terrain.json"))
        files = {"t.surface": "surface  vulcanus\nmode     play\nterrain  map\ncatalog  base\n"
                              "place dump = dump origin 0,0 rot 0 box 0,0 39,29\n"}
        for name, text in files.items():
            self.write(name, text)

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def write(self, name, text):
        with open(os.path.join(self.dir, name), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)

    def build(self, src):
        self.write("dump.fk", src)
        got = buildrun.call(void_build, self.dir, echo=lambda _l: None, resume=False)
        self.assertEqual(got.code, 0, got.log)
        return got

    def test_routed_to_and_never_built(self):
        ctx = self.build(DUMP)
        lay = ctx.value.layouts["dump"]
        v = lay.entities["v/c0"]
        self.assertEqual((v.name, v.attrs.get("dnp"), v.attrs.get("role")), ("wooden-chest", 1, "void"))
        hands = [e for e in lay.entities.values() if e.name.endswith("inserter")]
        self.assertEqual(len(hands), 2)
        self.assertFalse([e for e in lay.entities.values() if e.attrs.get("dnp") and e.key != "v/c0"])
        # the hand into the Void stands beside it, dropping onto its (lava) tile
        self.assertTrue(any(lay.xy(e) == (19, 10) for e in hands), [lay.xy(e) for e in hands])

    def test_on_lava_no_terrain_line(self):
        ctx = self.build(DUMP)
        got = [c.code for _s, c in ctx.found]
        self.assertNotIn("on-water-or-cliff", got)
        self.assertNotIn("void-ground", got)

    def test_on_ground_is_said(self):
        ctx = self.build(DUMP.replace("@(20, 10)", "@(16, 14)"))
        lines = [c.msg for _s, c in ctx.found if c.code == "void-ground"]
        self.assertEqual(len(lines), 1, [str(c) for _s, c in ctx.found])
        self.assertIn("plain ground", lines[0])


RIG = "positions centre\niron-chest 0.5 0.5\ninserter 0.5 1.5 N\n"


class HandVoidTest(unittest.TestCase):
    def test_a_void_line_is_no_entity(self):
        f = hand.parse_file(RIG + "void 0.5 2.5\n")
        self.assertEqual(f.voids, {(0, 2): 4})
        self.assertEqual([r.name for r in f.rows], ["iron-chest", "inserter"])

    def test_declared_void_is_accepted(self):
        res = hand.check(RIG + "void 0.5 2.5\n", CAT, world=[], at=(10, 10),
                         void={(10, 12): "lava"})
        self.assertFalse([p for p in res.problems if p.startswith(("VOID", "DROP"))], res.problems)

    def test_declared_void_alone_is_accepted(self):
        res = hand.check(RIG + "void 0.5 2.5\n", CAT)
        self.assertFalse([p for p in res.problems if p.startswith(("VOID", "DROP"))], res.problems)

    def test_declared_void_on_ground_is_said(self):
        res = hand.check(RIG + "void 0.5 2.5\n", CAT, world=[], at=(10, 10), void={})
        bad = [p for p in res.problems if p.startswith("VOID-GROUND")]
        self.assertEqual(len(bad), 1, res.problems)
        self.assertIn("keeps items", bad[0])


if __name__ == "__main__":
    unittest.main()
