"""Placement through frames (ISOTROPY-AUDIT migration step 2): one small test per promise.

- A corner hint places every tile of an instance where its origin hint's ``frames.Placement``
  puts it, for frames in any quadrant at every rot (``expand.corner_hint``, ``_turn_box``).
- ``flat.frames`` is the elaborated instance tree: a machine's local footprint in a module nested
  three deep, turned at every level, converts to the factory frame in one call and lands where
  ``expand_factory`` lays it.
- A port record of a turned module is checked where it turns to (rule 7).
"""
import itertools
import unittest

from fkcore import expand, fkp, frames, lang
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate

CAT = Catalog.load()


class CornerHintTest(unittest.TestCase):
    def test_corner_hint_places_as_the_origin_turns(self):
        for fx, fy, w, h, rot in itertools.product((-3, 0, 2), (-2, 0), (1, 2, 5), (1, 3), range(4)):
            frame = (fx, fy, fx + w, fy + h)
            hint = (7, -4, rot)
            cx, cy, _r = expand.corner_hint(hint, frame)
            self.assertEqual(expand.origin_hint((cx, cy, rot), frame), hint)
            place = frames.Placement(*hint).rigid()
            for x, y in itertools.product(range(fx, fx + w), range(fy, fy + h)):
                b = expand._turn_box((x, y, x + 1, y + 1), rot, frame)
                want = frames.apply(place, frames.Box(x, y, x + 1, y + 1))
                self.assertEqual((b[0] + cx, b[1] + cy), (want.x0, want.y0),
                                 f"tile {x},{y} of {frame} at rot {rot}")


class FlatFramesTest(unittest.TestCase):
    SRC = """
kind Asm = Machine<entity=assembling-machine-2, recipe=iron-gear-wheel>
module A { m = Asm @(2, 3) }
module B { a = A @(3, 0, rot R2) }
module C { b = B @(-2, 5, rot R1) }
c = C @(40, 30, rot R0)
"""

    def test_a_deep_local_converts_in_one_call(self):
        for r0, r1, r2 in itertools.product(range(4), repeat=3):
            src = self.SRC.replace("R0", str(r0)).replace("R1", str(r1)).replace("R2", str(r2))
            f = lang.parse(src, "<t>")
            flat = elaborate(f, dict(f.modules), CAT)
            here = flat.frames.find("c/b/a/m")
            fp = frames.Footprint(1.5, 1.5, 3, 3, frames.N, here).in_(flat.frames)
            lay, _notes = expand.expand_factory(flat, CAT)
            e = lay.entities["c/b/a/m/m0"]
            # the cells the machine covers are the footprint's tiles in the factory frame
            self.assertEqual(lay.cells(CAT, e), {(t.x, t.y) for t in fp.tiles()},
                             f"rots {r0} {r1} {r2}")


class PortRecordTurnedTest(unittest.TestCase):
    def test_a_turned_port_record_is_checked_where_it_turns_to(self):
        rec = fkp.Inst("m", "M", {}, 0, 0, 0, "")
        port = fkp.PortRec("m.p", 4, 0, frames.N, "L", "iron-plate")    # 5x2: the NE tile
        got = {}
        for rot in range(4):
            rec.rot = rot
            got[rot] = fkp.port_tile(rec, port, (5, 2))
        self.assertEqual(got, {0: (4, 0), 1: (1, 4), 2: (0, 1), 3: (0, 0)})
        rec.rot = 1
        self.assertIsNone(fkp.port_tile(rec, port))


if __name__ == "__main__":
    unittest.main()
