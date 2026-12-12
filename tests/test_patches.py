"""Patches: script code after a named step, on one piece named by where it stands in its module
and the kind expected there (fkcore.script, ``Build.after``).

SPEC B14, B15, and the mark that promise S7 needs. Offline, ``games/nauvis`` (about a second a build); sized at about fifteen
seconds. The pieces: ``main/belts``' inserter ``belts/f0`` (a fast-inserter at origin cell 0,2 of
the instance, which stands at 52,22) and the routed belt ``~belt/b0`` of net ``belt`` (51,29 of
the factory)."""
import os
import shutil
import tempfile
import unittest

from fkcore import fkp, script, togame
from fkcore import fkb as fkbmod
from fkcore.catalog import Catalog

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAT = Catalog.load()
HAND = dict(module="main/belts", at=(0, 2), kind="inserter")
BELT = dict(module="main", at=(51, 29), kind="transport-belt")


def slow(piece):
    piece.replace(name="inserter")


def fast_belt(piece):
    piece.replace(name="fast-transport-belt")


def steps(b, **route):
    b.unread(hand="fast-inserter", pole="medium-electric-pole")
    b.read_surface("nauvis")
    b.read_terrain("none")
    b.elaborate()
    b.size()
    b.place(keep="pinned")
    b.route(only="stale", effort="normal", **route, ug="yellow")
    b.cover_power(pole="medium-electric-pole")
    b.floorplan()
    b.checks()
    b.write_layout()


class Case(unittest.TestCase):
    def setUp(self):
        d = tempfile.mkdtemp(prefix="fk-patch-")
        self.addCleanup(shutil.rmtree, d, True)
        self.root = os.path.join(d, "nauvis")
        shutil.copytree(os.path.join(ROOT, "games", "nauvis"), self.root)
        self.said = []

    def build(self, patches, route=None, **options):
        """One build with ``patches`` ([(fn, target keywords, name)]). -> (code, Build)."""
        del self.said[:]
        with script.Build(self.root, cat=CAT, echo=self.said.append, **options) as b:
            for fn, target, name in patches:
                b.after("route", fn, name=name, **target)
            steps(b, **(route or {}))
        return b.code, b

    def row(self, key, name="main.fkp"):
        return fkp.load(os.path.join(self.root, name)).entities[key]

    def cell(self, key, name="main.fkp"):
        """The origin cell of the row ``key`` of the committed layout."""
        lay = fkp.load(os.path.join(self.root, name))
        return lay.xy(lay.entities[key])

    def report(self, name):
        with open(os.path.join(self.root, "out", name), encoding="utf-8") as fh:
            return fh.read()


class PatchTest(Case):
    """SPEC B14: a patch is script code placed after a named step, applied again on every
    build, its target named by position in the enclosing module and the kind expected there."""

    def test_a_patch_changes_the_piece_at_its_target(self):
        """SPEC R3: what is aimed at a piece the toolkit laid is written in the build script."""
        seen = []

        def fn(piece):
            seen.append((piece.step, piece.factory, piece.entity.key, piece.entity.name,
                         piece.origin, sorted(piece.result), piece.entity.attrs.get("net")))
            piece.replace(name="inserter")
        code, b = self.build([(fn, HAND, "slow hand")])
        self.assertEqual(code, 0)
        self.assertEqual(seen, [("route", "main", "belts/f0", "fast-inserter", (52, 22),
                                 ["boot", "main", "plant"], "iron")])
        got = self.row("belts/f0")
        self.assertEqual((got.name, self.cell("belts/f0"), got.attrs["net"]),
                         ("inserter", (52, 24), "iron"))
        p, = b.patches
        self.assertEqual((p.name, p.found, p.key, p.finding), ("slow hand", True, "belts/f0", None))
        self.assertIn("patch slow hand: main belts/f0 (fast-inserter -> inserter) at 0,2 of "
                      "main/belts", self.report("route.txt"))
        self.assertTrue(any("patch slow hand: main belts/f0" in s for s in self.said))
        # the step's checkpoint is the layout as patched
        self.assertEqual(self.row("belts/f0", os.path.join("out", "route", "main.fkp")).name,
                         "inserter")
        # the step's own value is not changed under the script: a layout is a value
        self.assertEqual(b.layouts["main"].entities["belts/f0"].name, "inserter")

    def test_it_is_applied_again_on_every_build(self):
        calls = []

        def fn(piece):
            calls.append(piece.entity.name)
            piece.replace(name="inserter")
        target = dict(HAND, kind="fast-inserter")            # the kind as an entity's name
        for _build in range(3):
            code, b = self.build([(fn, target, "slow hand")])
            self.assertEqual((code, b.patches[0].found), (0, True))
            self.assertEqual(self.row("belts/f0").name, "inserter")
        # an instance's own piece is laid anew by every build's place step, so each build finds
        # the kind it expects and sets it again
        self.assertEqual(calls, ["fast-inserter"] * 3)

    def test_the_target_moves_with_its_module(self):
        path = os.path.join(self.root, "main.fk")
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        if "@(52, 22)" not in text and "@(52,22)" not in text:
            self.skipTest("games/nauvis no longer places belts by a hint at 52,22")
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text.replace("@(52, 22)", "@(52, 23)").replace("@(52,22)", "@(52,23)"))
        code, b = self.build([(slow, HAND, "slow hand")], fresh=True)
        self.assertEqual((code, b.patches[0].found), (0, True))
        got = self.row("belts/f0")
        self.assertEqual((got.name, self.cell("belts/f0")), ("inserter", (52, 25)))

    def test_a_function_may_return_the_entity_to_stand_there(self):
        def fn(piece):
            lay = piece.layout
            return lay.entity("whatever", "long-handed-inserter", *lay.xy(piece.entity),
                              lay.dir(piece.entity), {"net": "iron"})
        code, _b = self.build([(fn, HAND, "long hand")])
        got = self.row("belts/f0")                           # its key stays the piece's
        self.assertEqual((code, got.name, got.attrs["patch"]), (0, "long-handed-inserter",
                                                                "long hand"))

    def test_a_saved_step_is_patched_too(self):
        for k in range(3):
            code, b = self.build([(slow, HAND, "slow hand")], resume=True)
            self.assertEqual((code, b.patches[0].found), (0, True))
            self.assertEqual(self.row("belts/f0").name, "inserter")
        self.assertIn("route", b.taken)                      # the third build took the step

    def test_what_a_patch_may_follow_and_must_name(self):
        with script.Build(self.root, cat=CAT, echo=lambda s: None) as b:
            with self.assertRaises(fkbmod.FkbError):
                b.after("floorplan", slow, **HAND)
            with self.assertRaises(fkbmod.FkbError):
                b.after("route", slow, module="main/belts")
            b.after("route", slow, script.Target("main/belts", (0, 2), "inserter"))
            with self.assertRaises(fkbmod.FkbError):          # the default name, twice
                b.after("route", slow, **HAND)
        self.assertEqual(b.patches[0].name, "slow@main/belts:0,2")


class MissedPatchTest(Case):
    """SPEC B15: a patch that finds nothing, or something else, at its target is reported by
    name on every build; it is never skipped silently."""

    def test_nothing_at_the_target(self):
        calls = []
        for _build in range(2):                              # on every build
            code, b = self.build([(calls.append, dict(HAND, at=(0, 40)), "slow hand")])
            self.assertEqual(code, 0)
            p, = b.patches
            self.assertEqual((p.found, p.finding.code, p.finding.where), (False, "patch",
                                                                         "slow hand"))
            self.assertIn("nothing stands at 0,40 of main/belts (52,62 in main)",
                          p.finding.msg)
            self.assertIn(p.finding, b.findings)
            self.assertTrue(any("patch slow hand: NOT APPLIED" in s for s in self.said))
            self.assertIn("patch slow hand: NOT APPLIED", self.report("route.txt"))
            self.assertIn("slow hand", self.report("report_checks.txt"))
        self.assertEqual(calls, [])

    def test_another_kind_at_the_target(self):
        calls = []
        code, b = self.build([(calls.append, dict(HAND, kind="splitter"), "split here")])
        p, = b.patches
        self.assertEqual((code, calls, p.found), (0, [], False))
        self.assertIn("fast-inserter (inserter) stands at 0,2 of main/belts (belts/f0), not "
                      "a splitter", p.finding.msg)
        self.assertEqual(self.row("belts/f0").name, "fast-inserter")

    def test_no_such_module(self):
        code, b = self.build([(slow, dict(HAND, module="main/nowhere"), "a"),
                              (slow, dict(HAND, module="mars"), "b")])
        self.assertEqual(code, 0)
        self.assertEqual([p.finding.msg.split(": ", 1)[1] for p in b.patches],
                         ["main has no instance 'nowhere'", "no factory 'mars' is laid out"])

    def test_a_script_may_stop_on_it(self):
        code, b = self.build([(slow, dict(HAND, at=(0, 40)), "slow hand")],
                             stop_on=("patch",))
        self.assertEqual(code, 1)
        self.assertTrue(any("stopped at" in s and "patch" in s for s in self.said))
        self.assertEqual(self.row("belts/f0").name, "fast-inserter")     # nothing was written

    def test_a_patch_whose_step_never_ran(self):
        said = []
        with script.Build(self.root, cat=CAT, echo=said.append) as b:
            b.after("tier", slow, name="slow hand", **HAND)
            steps(b)
        p, = b.patches
        self.assertEqual((p.found, p.finding.code), (None, "patch"))
        self.assertIn("patch slow hand: NOT APPLIED: the build ran no tier step", said)
        self.assertIn(p.finding, b.findings)


class DesignersPieceTest(Case):
    """SPEC S7: patching a piece the toolkit laid seeds that piece: the mark in the layout, and
    the route step reading a marked row as a seed of its net."""

    def test_the_patched_row_is_marked_in_the_layout(self):
        code, _b = self.build([(slow, HAND, "slow hand"), (fast_belt, BELT, "fast start")])
        self.assertEqual(code, 0)
        self.assertEqual(self.row("belts/f0").attrs[script.PATCH_ATTR], "slow hand")
        belt = self.row("~belt/b0")
        self.assertEqual((belt.name, belt.attrs["net"], belt.attrs["patch"]),
                         ("fast-transport-belt", "belt", "fast start"))
        with open(os.path.join(self.root, "main.fkp"), encoding="utf-8") as fh:
            rows = [ln for ln in fh.read().splitlines() if " patch=" in ln]
        self.assertEqual(len(rows), 2)
        # no other row is marked, and the mark goes where the layout goes (fk apply's design)
        design = togame.read(self.root, CAT).composed
        marked = sorted(e.attrs["patch"] for e in design.entities.values()
                        if e.attrs.get("patch"))
        self.assertEqual(marked, ["fast start", "slow hand"])

    def test_a_kept_net_keeps_the_patched_piece(self):
        self.build([(fast_belt, BELT, "fast start")])
        seen = []

        def fn(piece):
            seen.append((piece.entity.name, piece.entity.attrs.get("patch")))
            piece.replace(name="fast-transport-belt")
        code, _b = self.build([(fn, BELT, "fast start")])
        self.assertEqual((code, seen), (0, [("fast-transport-belt", "fast start")]))
        # the patch knows its own piece by the mark, whatever kind it expects of a fresh one
        del seen[:]
        code, b = self.build([(fn, dict(BELT, kind="splitter"), "fast start")])
        self.assertEqual((code, seen, b.patches[0].found),
                         (0, [("fast-transport-belt", "fast start")], True))
        # and another patch does not take it for its own
        code, b = self.build([(fn, dict(BELT, kind="splitter"), "other")])
        self.assertEqual((code, b.patches[0].found), (0, False))

    def test_a_net_routed_again_goes_through_the_patched_piece(self):
        """SPEC S7: a row of the committed layout marked patch= is a seed of its net (the route
        step's seeds, as ``fk seed``'s carriers are), so a route of that net again lays the rest
        through it and it comes out of the route step as the designer's patch left it."""
        self.build([(fast_belt, BELT, "fast start")])
        seen = []

        def fn(piece):
            seen.append((piece.entity.name, piece.entity.attrs.get("patch")))
            piece.replace(name="fast-transport-belt")
        self.build([(fn, BELT, "fast start")], route={"again": "belt"})
        self.assertEqual(seen, [("fast-transport-belt", "fast start")])


if __name__ == "__main__":
    unittest.main()
