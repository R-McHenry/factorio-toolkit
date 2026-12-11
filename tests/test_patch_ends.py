"""4.0.33, a standing belt as a new end of a standing route (the swarm's district trunks, wren,
2026-11-25): the iron trunk is a net laid on its standing belts, and its taps are standing
branch belts. A tap written as one more consumer of the trunk's net (``c1.first``) answered "no
branch from the standing route reaches c1.first", and ``--reroute`` laid the whole trunk anew a
tile over. The fixtures are the trunk as wren wrote it (plot 401,10 of the shared source: the
trunk at x 0.5, its three fast splitters at y 15.5, 43.5 and 62.5, the branch belts east of
them)."""
import os
import shutil
import tempfile
import unittest

from fkcore import centres, connect, expand, fkp, lang, route
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate

CAT = Catalog.load()
HEAD = ('up = Literal<file="up.txt"> @(0, 0)\n'
        'dn = Literal<file="dn.txt"> @(0, 0)\n')


def committed(r):
    out = {}
    for e in r.layout.entities.values():
        if e.owner.startswith("~"):
            out.setdefault(e.owner[1:], []).append(e)
    return out


class TrunkTapTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fktrunk-")
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.write("up", "fast-transport-belt 0.5 0.5 S as=last")
        self.write("dn", "fast-transport-belt 0.5 83.5 S as=first")

    def write(self, name, line):
        with open(os.path.join(self.dir, f"{name}.txt"), "w", encoding="utf-8") as fh:
            fh.write(f"positions centre\n{line}\n")

    def build(self, ends=()):
        src = HEAD + "".join(f'{c} = Literal<file="{c}.txt"> @(0, 0)\n' for c in ends)
        src += "net iron items iron-plate: up.last -> " \
            + ", ".join(["dn.first"] + [f"{c}.first" for c in ends]) + "\n"
        f = lang.parse(src, os.path.join(self.dir, "main.fk"))
        flat = elaborate(f, dict(f.modules), CAT)
        lay, _notes = expand.expand_factory(flat, CAT)
        return flat, centres.enter(lay, CAT)

    def trunk(self):
        flat, lay = self.build()
        r = route.route_layout(flat, lay, CAT)
        self.assertEqual((r.routed, r.failed), (["iron"], {}))
        old = committed(r)
        self.assertEqual({(e.name, e.x) for e in old["iron"]}, {("transport-belt", 0.5)})
        self.assertEqual(len(old["iron"]), 82)
        return old

    def sound(self, flat, r):
        self.assertEqual(r.failed, {})
        self.assertEqual(fkp.invariants(centres.leave(r.layout, CAT), CAT, nets=flat.nets), [])
        rep = connect.connect(r.layout, CAT, connect.endpoints(flat))
        self.assertEqual((rep.nets["iron"].status, rep.leaks), ("connected", []))

    def splitters(self, r):
        return sorted((e.x, e.y, e.dir) for e in r.layout.entities.values()
                      if e.name == "splitter")

    def test_a_branch_belt_past_its_corner(self):
        """The belt after the corner: the branch is a splitter and the corner belt, where they
        stand. Before, the branch was found and then dropped: its last belt "pointed into
        another net's belt", the end's own."""
        old = self.trunk()
        self.write("c1", "fast-transport-belt 2.5 16.5 E as=first")
        flat, lay = self.build(["c1"])
        r = route.route_layout(flat, lay, CAT, patch=old)
        self.assertEqual(r.patched, {"iron": "1 -> 2, c1.first: a splitter in place of "
                                             "~iron/b14, 1 belt; 81 of 82 carriers kept"})
        self.assertEqual(self.splitters(r), [(1.0, 15.5, 8)])
        corner = [e for e in r.layout.entities.values() if (e.x, e.y) == (1.5, 16.5)]
        self.assertEqual([(e.name, e.dir, e.net) for e in corner], [("transport-belt", 4, "iron")])
        self.sound(flat, r)

    def test_the_corner_belt_itself(self):
        """The first belt of the branch, the corner under the splitter's other half: nothing
        can come in from behind it (the trunk is there), so the splitter feeds it from the
        side, with no belt of its own."""
        old = self.trunk()
        for c, y in (("c1", 16.5), ("c2", 44.5), ("c3", 63.5)):
            self.write(c, f"fast-transport-belt 1.5 {y} E as=first")
        flat, lay = self.build(["c1", "c2", "c3"])
        r = route.route_layout(flat, lay, CAT, patch=old)
        self.assertEqual(r.patched, {
            "iron": "1 -> 4, c1.first: a splitter in place of ~iron/b14, 0 belts; c2.first: a "
                    "splitter in place of ~iron/b42, 0 belts; c3.first: a splitter in place of "
                    "~iron/b61, 0 belts; 79 of 82 carriers kept"})
        # the three splitters stand where the game's do (map 402,25.5 / 402,53.5 / 402,72.5)
        self.assertEqual(self.splitters(r), [(1.0, 15.5, 8), (1.0, 43.5, 8), (1.0, 62.5, 8)])
        self.sound(flat, r)
        # and the next build keeps the route as it stands
        again = route.route_layout(flat, lay, CAT, patch=committed(r))
        self.assertEqual((again.routed, again.patched, again.again, again.failed),
                         ([], {}, {}, {}))
        self.assertEqual(self.splitters(again), self.splitters(r))

    def test_an_end_added_to_a_route_that_passes_splitters(self):
        old = self.trunk()
        for c, y in (("c1", 16.5), ("c2", 44.5), ("c3", 63.5)):
            self.write(c, f"fast-transport-belt 1.5 {y} E as=first")
        ends = []
        for c, text in (("c2", "1 -> 2, c2.first: a splitter in place of ~iron/b42, 0 belts; "
                               "81 of 82 carriers kept"),
                        ("c3", "1 -> 3, c3.first: a splitter in place of ~iron/b61, 0 belts; "
                               "81 of 82 carriers kept"),
                        ("c1", "1 -> 4, c1.first: a splitter in place of ~iron/b14, 0 belts; "
                               "81 of 82 carriers kept")):
            ends.append(c)
            flat, lay = self.build(ends)
            r = route.route_layout(flat, lay, CAT, patch=old)
            self.assertEqual(r.patched, {"iron": text})
            self.sound(flat, r)
            old = committed(r)
        self.assertEqual(self.splitters(r), [(1.0, 15.5, 8), (1.0, 43.5, 8), (1.0, 62.5, 8)])


class CornerEndTest(unittest.TestCase):
    """A net that ends on a corner belt. ``as=first`` is entered from behind, so on a corner the
    route goes round to the tile behind it; ``port=NAME:SIDE`` names the side the belt is fed
    from, and the net comes in there."""

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fkcorner-")
        self.addCleanup(shutil.rmtree, self.dir, True)

    def write(self, name, line):
        with open(os.path.join(self.dir, f"{name}.txt"), "w", encoding="utf-8") as fh:
            fh.write(f"positions centre\n{line}\n")

    def build(self, src):
        f = lang.parse(src, os.path.join(self.dir, "main.fk"))
        flat = elaborate(f, dict(f.modules), CAT)
        lay, _notes = expand.expand_factory(flat, CAT)
        return flat, centres.enter(lay, CAT)

    def test_a_stretch_that_ends_on_a_corner(self):
        self.write("up", "fast-transport-belt 0.5 0.5 S as=last")
        self.write("dn", "fast-transport-belt 0.5 6.5 E port=first:n")
        flat, lay = self.build('up = Literal<file="up.txt"> @(4, 0)\n'
                               'dn = Literal<file="dn.txt"> @(4, 0)\n'
                               "net iron items iron-plate: up.last -> dn.first\n")
        r = route.route_layout(flat, lay, CAT)
        self.assertEqual(r.failed, {})
        # straight down onto the corner: five belts, all in the trunk's column
        self.assertEqual(sorted((e.x, e.y, e.dir) for e in r.layout.entities.values()
                                if e.owner == "~iron"),
                         [(4.5, y + 0.5, 8) for y in range(1, 6)])
        rep = connect.connect(r.layout, CAT, connect.endpoints(flat))
        self.assertEqual((rep.nets["iron"].status, rep.leaks), ("connected", []))

    def test_a_tap_whose_corner_is_a_port(self):
        """In a patch the splitter's other half stands on the port's tile: before, it stood a
        tile up the trunk with a belt between, which is not what stands in the game."""
        self.write("up", "fast-transport-belt 0.5 0.5 S as=last")
        self.write("dn", "fast-transport-belt 0.5 12.5 S as=first")
        self.write("c1", "fast-transport-belt 1.5 6.5 E port=first:n")
        head = ('up = Literal<file="up.txt"> @(4, 0)\n'
                'dn = Literal<file="dn.txt"> @(4, 0)\n')
        flat, lay = self.build(head + "net iron items iron-plate: up.last -> dn.first\n")
        old = committed(route.route_layout(flat, lay, CAT))
        flat, lay = self.build(head + 'c1 = Literal<file="c1.txt"> @(4, 0)\n'
                               "net iron items iron-plate: up.last -> dn.first, c1.first\n")
        r = route.route_layout(flat, lay, CAT, patch=old)
        self.assertEqual(r.patched, {"iron": "1 -> 2, c1.first: a splitter in place of "
                                             "~iron/b4, 0 belts; 10 of 11 carriers kept"})
        self.assertEqual([(e.x, e.y, e.dir) for e in r.layout.entities.values()
                          if e.name == "splitter"], [(5.0, 5.5, 8)])
        rep = connect.connect(r.layout, CAT, connect.endpoints(flat))
        self.assertEqual((rep.nets["iron"].status, rep.leaks), ("connected", []))


if __name__ == "__main__":
    unittest.main()
