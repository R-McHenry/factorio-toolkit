"""A sub-module instance's rot turns its whole contents about the module's origin cell, its
@(x, y)."""
import os
import unittest

from fkcore import cells, centres, connect, expand, fkp, lang, route
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate

CAT = Catalog.load()
NAUVIS = os.path.join(os.path.dirname(__file__), "..", "games", "nauvis")

BLOCK = """
module Block {
    ore   = MinerRow<n=2, resource=iron-ore>    @(16, 6, rot 2)
    coal  = MinerRow<n=1, resource=coal>        @(26, 3, rot 2)
    smelt = SmelterRow<n=2, recipe=iron-plate, fuel=coal>  @(6, 12)
    gears = AsmRow<n=1, recipe=iron-gear-wheel> @(6, 24)
    net ore_: ore -> smelt
    net fuel: coal -> smelt
    net plate: smelt -> gears
}
"""
X0, Y0 = 40, 40                     # where every test puts the module (room to turn about it)
ROWS = ("b/ore", "b/coal", "b/smelt", "b/gears")


def build(text, path="t.fk"):
    f = lang.parse(text, path)
    flat = elaborate(f, dict(f.modules), CAT, "t")
    lay, notes = expand.expand_factory(flat, CAT)
    return flat, lay, notes


def placed(rot):
    return build(BLOCK + f"b = Block @({X0}, {Y0}, rot {rot})\n")


def turn_dir(d, rot):
    """Direction ``d`` turned ``rot`` quarter turns clockwise (None stays None)."""
    return None if d is None else cells.turn_dir(d, rot)


def turned(x, y, rot, at=(X0, Y0)):
    """Cell (x, y) of the rot-0 layout where turning the module ``rot`` quarter turns clockwise
    about its origin cell ``at`` puts it."""
    tx, ty = cells.turn(x - at[0], y - at[1], rot)
    return tx + at[0], ty + at[1]


def tiles(lay):
    return {t: k for k, e in lay.entities.items() for t in lay.cells(CAT, e)}


def where(lay, e):
    """An entity as laid: its name, the cells it covers and its direction."""
    return e.name, frozenset(lay.cells(CAT, e)), lay.dir(e)


def turned_where(lay, e, rot, at=(X0, Y0)):
    """``where`` of entity ``e`` of the rot-0 layout ``lay``, turned with its module."""
    return (e.name, frozenset(turned(x, y, rot, at) for x, y in lay.cells(CAT, e)),
            turn_dir(lay.dir(e), rot))


class ModuleRotTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.flat0, cls.lay0, cls.notes0 = placed(0)
        assert all("no net (no-feed/no-taker)" in n for n in cls.notes0), cls.notes0  # the gears
        # the module's frame: its origin to the far edges of its rows' frames
        boxes = [expand.frame_of(cls.flat0, cls.lay0, p, CAT) for p in ROWS]
        cls.size = (max(b[2] for b in boxes) + 1 - X0, max(b[3] for b in boxes) + 1 - Y0)

    def test_rot_0_adds_the_hints(self):
        rec = self.lay0.insts["b/ore"]
        # the record is the row's origin cell; turned twice, the row's box ends on it
        self.assertEqual(rec.rot, 2)
        box = expand.frame_of(self.flat0, self.lay0, "b/ore", CAT)
        self.assertEqual((box[:2], box[2:]), ((X0 + 14, Y0), (rec.x, rec.y)))
        self.assertEqual(self.size, (27, 31))

    def test_every_entity_lands_where_turning_the_rot_0_layout_puts_it(self):
        for rot in range(4):
            _flat, lay, notes = placed(rot)
            self.assertEqual(notes, self.notes0, rot)
            self.assertEqual(fkp.invariants(lay, CAT), [], rot)
            self.assertEqual(sorted(lay.entities), sorted(self.lay0.entities), rot)
            for key, e in self.lay0.entities.items():
                self.assertEqual(where(lay, lay.entities[key]),
                                 turned_where(self.lay0, e, rot), (rot, key))

    def test_tile_by_tile(self):
        before = tiles(self.lay0)
        for rot in range(4):
            _flat, lay, _notes = placed(rot)
            want = {}
            for (tx, ty), key in before.items():
                want[turned(tx, ty, rot)] = key
            self.assertEqual(tiles(lay), want, rot)

    def test_rows_turn_with_the_module(self):
        for rot in range(4):
            flat, lay, _notes = placed(rot)
            for path in ROWS:
                rec0, rec = self.lay0.insts[path], lay.insts[path]
                self.assertEqual(rec.rot, (rec0.rot + rot) % 4, (rot, path))
                want = [(role, side, net, turned(x, y, rot) + (turn_dir(d, rot),))
                        for role, side, net, (x, y, d)
                        in expand.attach_points(self.flat0, self.lay0, path, CAT)]
                got = [(role, side, net, (x, y, d))
                       for role, side, net, (x, y, d) in expand.attach_points(flat, lay, path, CAT)]
                self.assertEqual(got, want, (rot, path))

    def test_nested_modules_compose(self):
        # Outer turns Block a quarter about Block's origin cell (39, 3), then is turned a quarter
        # itself about its own (59, 50)
        flat, lay, notes = build(BLOCK + "module Outer {\n    blk = Block @(39, 3, rot 1)\n}\n"
                                 "o = Outer @(59, 50, rot 1)\n")
        self.assertEqual(notes, [n.replace("b/", "o/blk/", 1) for n in self.notes0])
        self.assertEqual(fkp.invariants(lay, CAT), [])
        for key, e in self.lay0.entities.items():
            got = set()
            for x, y in self.lay0.cells(CAT, e):
                x, y = cells.turn(x - X0, y - Y0, 1)            # Block's own, turned in Outer
                x, y = cells.turn(x + 39, y + 3, 1)              # Outer's, turned on the factory
                got.add((x + 59, y + 50))
            self.assertEqual(where(lay, lay.entities["o/blk/" + key[2:]]),
                             (e.name, frozenset(got), turn_dir(self.lay0.dir(e), 2)), key)
        self.assertEqual(lay.insts["o/blk/ore"].rot, 0)        # 2 + 1 + 1

    def test_an_imported_literal_turns_with_its_module(self):
        lit = ('module Plant {\n    r = Literal<file="plant-w3.json", box="-34,-39,-18,-24"> '
               '@(36, 40)\n}\n')   # 3.0.1: the file's origin (its box's corner at 2, 1)
        src = os.path.join(NAUVIS, "t.fk")
        _flat, lay0, _notes = build(lit + f"p = Plant @({X0}, {Y0})\n", src)
        _flat, lay1, _notes = build(lit + f"p = Plant @({X0}, {Y0}, rot 1)\n", src)
        self.assertEqual(lay1.insts["p/r"].rot, 1)
        self.assertTrue(lay0.entities)
        for key, e in lay0.entities.items():
            self.assertEqual(where(lay1, lay1.entities[key]), turned_where(lay0, e, 1), key)

    def test_nets_connect_after_routing_in_every_rot(self):
        for rot in range(4):
            flat, lay, _notes = placed(rot)
            r = route.route_layout(flat, centres.enter(lay, CAT), CAT)   # the router's side
            self.assertEqual(r.failed, {}, (rot, r.lines))
            self.assertEqual(fkp.invariants(centres.leave(r.layout, CAT), CAT, nets=flat.nets), [],
                             rot)
            rep = connect.connect(r.layout, CAT, connect.endpoints(flat))
            self.assertEqual({n: x.status for n, x in rep.nets.items()},
                             {n: "connected" for n in flat.nets}, (rot, rep.lines()))
            self.assertEqual(rep.leaks, [], rot)


if __name__ == "__main__":
    unittest.main()
