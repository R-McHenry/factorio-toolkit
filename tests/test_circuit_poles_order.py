"""exp10, 12-09 (IronStart's gear_ctl): the circuits step's poles and the routes, one small test
per promise.

- The circuits are laid after the routes and the covers, on free tiles only: a circuit pole never
  takes a carrier's or a hand's tile, and adding a wire changes no route.
- A wire port's pole stands on the port's declared edge tile, whatever the route laid of the
  module this build (its achieved hull): the same source gives the same poles.
- A pole already on the port's tile (the power cover's) is the port's pole; anything else there is
  a ``wire-port`` line, never a moved entity.
- A seed the route step cannot lay through is said every build, and is never kept as if laid.
"""
import os
import unittest

from fkcore import circuits, expand, fkp, hull, route, steps
from fkcore import script as scriptmod
from fkcore.frame import Frame

from tests.test_circuits import CAT, flat_of
from tests.test_wire_ports import src
from tests import test_words


def routed(text):
    flat = flat_of(text)
    lay, _notes = expand.expand_factory(flat, CAT)
    return flat, steps.route(flat, lay, CAT).layout


def tiles(lay, keep):
    out = {}
    for e in lay.entities.values():
        if keep(e):
            for t in lay.cells(CAT, e):
                out[t] = e.key
    return out


def port_tile(lay):
    """The cell the long-wire case's port pole stands on (laid on a clean copy)."""
    return lay.xy(lay.entities["circuit-poles/port-g-ctl"])


#: the wire port on the south edge, its constant far below it: the wire needs the port's pole
LONG = dict(side="s2", ky=22)


class PolesKeepOffRoutes(unittest.TestCase):
    def test_no_circuit_pole_stands_on_a_carrier_or_hand_tile(self):
        flat, lay = routed(src(**LONG))
        out, _lines, cks = circuits.lay(flat, lay, CAT)
        self.assertEqual(cks, [])
        poles = tiles(out, lambda e: e.owner == circuits.POLE_OWNER)
        self.assertTrue(poles)
        others = tiles(out, lambda e: e.owner != circuits.POLE_OWNER)
        self.assertEqual(set(poles) & set(others), set())

    def test_the_circuits_move_and_drop_nothing_the_route_laid(self):
        flat, lay = routed(src(**LONG))
        out, _lines, _cks = circuits.lay(flat, lay, CAT)
        place = {k: lay.entities[k].row(lay.node)[1:5] for k in lay.entities}
        self.assertEqual({k: e.row(out.node)[1:5] for k, e in out.entities.items()
                          if e.owner != circuits.POLE_OWNER}, place)

    def test_a_wire_added_changes_no_route(self):
        _f, with_wire = routed(src(**LONG))
        _f, without = routed(src(**LONG).replace("wire W red: k -> g.ctl", "")
                             .replace("  when ctl.iron-gear-wheel < 50", ""))
        def carriers(lay):
            return sorted(e.row(lay.node)[:5] for e in lay.entities.values()
                          if e.owner.startswith("~"))
        self.assertEqual(carriers(with_wire), carriers(without))


class PortPoleIsDeterministic(unittest.TestCase):
    def test_the_port_pole_stands_on_the_declared_edge_whatever_the_hull(self):
        # exp10: fe_start.gear_ctl @n7 stood on cell 1033,1089 when the route had laid the
        # module whole (the hull's edge) and on cell 1033,1084 when a net of it failed
        flat, lay = routed(src(**LONG))
        res = hull.resolver(flat)
        got = []
        for built in ({"g": Frame.from_box(0, 0, 9, 3)}, {"g": Frame.from_box(0, 0, 9, 5)}, {}, None):
            res.built = built
            out, _lines, cks = circuits.lay(flat, lay, CAT)
            self.assertEqual(cks, [])
            got.append(port_tile(out))
        self.assertEqual(len(set(got)), 1, got)
        rec = lay.insts["g"]
        self.assertEqual(got[0], (rec.x + 2, rec.y + 5))         # @s2 of a 10x6 module

    def test_laid_again_on_its_own_output_it_writes_the_same(self):
        flat, lay = routed(src(**LONG))
        a, _l, _c = circuits.lay(flat, lay, CAT)
        b, _l, _c = circuits.lay(flat, lay, CAT)
        c, _l, _c = circuits.lay(flat, a, CAT)       # the next build reads the last one's out
        self.assertEqual(fkp.dumps(a), fkp.dumps(b))
        self.assertEqual(fkp.dumps(a), fkp.dumps(c))


class PortTileTaken(unittest.TestCase):
    def setUp(self):
        self.flat, self.lay = routed(src(**LONG))
        clean, _l, _c = circuits.lay(self.flat, self.lay, CAT)
        self.at = port_tile(clean)

    def test_a_pole_on_the_port_tile_is_the_port_pole(self):
        lay = self.lay.copy()
        lay.put("power/p1", "medium-electric-pole", *self.at)
        out, lines, cks = circuits.lay(self.flat, lay, CAT)
        self.assertEqual(cks, [])
        self.assertNotIn("circuit-poles/port-g-ctl", out.entities)
        ends = {e for w in out.wires for e in (w.a, w.b)}
        self.assertIn("power/p1", ends)
        self.assertTrue(any("through port g.ctl" in ln and "standing on the port's tile" in ln
                            for ln in lines), lines)

    def test_anything_else_there_is_a_wire_port_line_and_stays(self):
        lay = self.lay.copy()
        belt = lay.put("x/b0", "transport-belt", *self.at, 0)
        out, _lines, cks = circuits.lay(self.flat, lay, CAT)
        got = [c for c in cks if c.code == "wire-port"]
        self.assertEqual(len(got), 1, cks)
        self.assertIn(f"its tile {self.at[0]},{self.at[1]} holds x/b0 (transport-belt)",
                      got[0].msg)
        e = out.entities["x/b0"]
        self.assertEqual((out.xy(e), out.dir(e)), (lay.xy(belt), lay.dir(belt)))
        self.assertNotIn("circuit-poles/port-g-ctl", out.entities)


class FailedSeedIsSaid(test_words.Case):
    """A seed the route step could not lay through: the net's last route stands (route --failed
    keep), and every later build says the seed is not in it and tries it again; never "its seed
    stands" over the old route (exp10, fe_start/gears|fe_start/plates)."""

    def build(self, d, runner=scriptmod.run_fkb):
        """Built to its written layout: the committed .fkp holds what stood (the route step
        pins it on the next build). Every build runs its steps again (``resume=False``): a
        build that resumes repeats the last one's report and tries nothing again (SPEC B17)."""
        code, _ctx = runner(os.path.join(d, "nauvis.build.fkb"), cat=CAT,
                            echo=lambda _line: None, to="write_layout", game=False,
                            resume=False)
        self.assertEqual(code, 0)
        with open(os.path.join(d, "out", "route.txt"), encoding="utf-8") as fh:
            return fh.read()

    def test_a_seed_that_does_not_route_is_said_every_build_and_then_routes(self):
        d = self.game()
        self.build(d)                                      # gear has a route
        self.assertTrue(os.path.exists(os.path.join(d, "main.fkp")))
        self.source(d, f'seed gear "{test_words.PIECE}"')
        real = route._route_seeded
        route._route_seeded = lambda *a, **k: (None, "walled in (the test)")
        try:
            first = self.build(d)
            second = self.build(d)
        finally:
            route._route_seeded = real
        for txt in (first, second):
            self.assertIn("FAILED    gear: through your seed: walled in (the test)", txt)
            self.assertIn("standing  gear: unrouted through your seed", txt)
            self.assertIn("1 seed not laid (gear: the last route stands without it", txt)
            self.assertNotIn("1 through your seed", txt)
            self.assertNotIn("gear: its seed stands", txt)
        self.assertIn("routed again: seeded by you (fk seed); the last build could not lay it "
                      "through the seed", second)
        self.assertIn("gear: its seed (1 pieces) did not route on the last build", second)
        third = self.build(d)
        self.assertIn("gear: 1 -> 3, through your seed, 1 carriers", third)
        self.assertIn("1 through your seed", third)
        rec = self.recs(d)["gear"]
        self.assertIn(("splitter", 8, 30, 8), test_words.places(rec))     # its origin cell


if __name__ == "__main__":
    unittest.main()
