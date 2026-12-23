"""Interfaces, plugs and sockets, mating, sizes that fit, and the nets that follow (M45-M49)."""
import unittest

from fk.lang.parser import FkSyntaxError, parse
from fk.lang.unparse import text_of
from tests.test_design_elaborate import codes, compile

BUS = """
interface Bus {
  iron: out iron-plate
  copper: out copper-plate
  steel: out steel-plate
}
interface Other {
  iron: out iron-plate
  copper: out copper-plate
  steel: out steel-plate
}
interface Science {
  a: out automation-science-pack | logistic-science-pack
  b: out chemical-science-pack | military-science-pack
}
interface Road {
  there: in iron-plate, copper-plate limited "the feeders stop"
  back: out iron-plate, copper-plate limited "the feeders stop"
}
interface One<item> {
  a: out $item
}
module Straight<length=4> box (0, 0) ($length - 1, 2) {
  socket i: Bus @(0, 0, w)
  plug o: Bus @($length - 1, 0, e)
  net run: i -> o
}
module Right<before=0, after=0> box (0, 0) ($before + 2, $after + 2) {
  socket i: Bus @(0, 0, w)
  plug o: Bus @($before + 2, $after + 2, s)
  net run: i -> o
}
module Strange box (0, 0) (3, 2) {
  socket i: Other @(0, 0, w)
}
module Sci<length=3> box (0, 0) ($length - 1, 1) {
  socket i: Science @(0, 0, w)
  plug o: Science @($length - 1, 0, e)
  net run: i -> o
}
module Rd<length=3> box (0, 0) ($length - 1, 1) {
  plug a: Road @(0, 1, w)
  socket b: Road @($length - 1, 1, e)
}
module Pipe<item, length=2> box (0, 0) ($length - 1, 0) {
  socket i: One<item=$item> @(0, 0, w)
  plug o: One<item=$item> @($length - 1, 0, e)
  net run: i -> o
}
"""


def at(d, name):
    t = d.instances[name].at
    return t.x, t.y, t.rot


def size(d, name, k):
    return dict(d.instances[name].params)[k]


def ends(d, net):
    return sorted(c.port for c in d.nets[net].connections)


class Faces(unittest.TestCase):
    def errors(self, d):
        return [f for f in d.findings if not getattr(f, "warning", False)]

    def refused(self, src, *words, code="mate"):
        d = compile(BUS + src)
        got = codes(d, code)
        self.assertTrue(got, [f.text() for f in d.findings])
        for w in words:
            self.assertIn(w, got[0].text())
        return got[0]

    def test_M45_an_interface_round_trips(self):
        src = "interface I<x = iron-plate> {\n  a: out $x\n  b: in coal | stone @3 rate=2/s | 1/s\n}\n"
        self.assertEqual(text_of(parse(text_of(parse(src)))), text_of(parse(src)))
        self.assertEqual([ln.at for ln in parse(src).interfaces[0].lanes], [0, 3])

    def test_M45_a_belt_of_two_halves_has_two_rates(self):
        src = "interface I {\n  a: out coal | stone rate=3/s | 2/s\n}\n"
        self.assertEqual(text_of(parse(text_of(parse(src)))), text_of(parse(src)))
        d = compile(src + "module A box (0, 0) (0, 0) {\n  plug o: I @(0, 0, e)\n}\na = A @(0, 0)\n")
        self.assertEqual((d.ports["a.o.a.l"].rate, d.ports["a.o.a.r"].rate), (3, 2))
        for bad in ("coal | stone rate=3/s", "coal rate=3/s | 2/s"):
            with self.assertRaises(FkSyntaxError):
                parse("interface I {\n  a: out " + bad + "\n}\n")

    def test_M45_lanes_that_go_back_or_repeat_are_refused(self):
        for bad in ("a: out coal @2\n b: out stone @1", "a: out coal\n a: out stone", ""):
            with self.assertRaises(FkSyntaxError):
                parse("interface I {\n" + bad + "\n}\n")

    def test_M46_a_face_is_the_ports_its_interface_says(self):
        d = compile(BUS + "s = Straight<length=9> @(0, 0)\n")
        got = {p.name: (p.way, p.edge.at(p.edge.node)) for p in d.ports.values()
               if p.instance == "s" and p.edge is not None}
        self.assertEqual(got["i.iron"], ("in", ((0, 0), "w")))
        self.assertEqual(got["i.steel"], ("in", ((0, 2), "w")))
        self.assertEqual(got["o.iron"], ("out", ((8, 0), "e")))
        self.assertEqual(got["o.steel"], ("out", ((8, 2), "e")))

    def test_M46_a_face_inside_the_box_is_an_error(self):
        d = compile(BUS + "module Bad<n=5> box (0, 0) ($n, 2) {\n  plug o: Bus @(3, 0, e)\n}\n"
                    "b = Bad @(0, 0)\n")
        self.assertTrue([f for f in self.errors(d) if f.code == "port-off-edge"])

    def test_M46_an_unknown_interface_names_those_there_are(self):
        d = compile(BUS + "module Bad box (0, 0) (0, 2) {\n  plug o: Buss @(0, 0, e)\n}\nb = Bad @(0, 0)\n")
        self.assertIn("Bus", codes(d, "no-interface")[0].text())

    def test_M47_a_socket_stands_against_a_plug(self):
        d = compile(BUS + "s = Straight<length=5> @(3, 4)\nr = Right @s.o\nt = Straight @r.o\n")
        self.assertEqual(at(d, "r"), (8, 4, 0))
        self.assertEqual(at(d, "t"), (10, 7, 1))
        self.assertEqual(self.errors(d), [])
        self.assertEqual(ends(d, "s-o-steel"), ["r.i.steel", "s.o.steel"])

    def test_M47_the_order_written_does_not_matter(self):
        a = compile(BUS + "s = Straight @(0, 0)\nr = Right @s.o\nt = Straight @r.o\n")
        b = compile(BUS + "t = Straight @r.o\nr = Right @s.o\ns = Straight @(0, 0)\n")
        for n in "srt":
            self.assertEqual(at(a, n), at(b, n))

    def test_M47_a_ring_of_places_is_an_error(self):
        self.refused("s = Straight @t.o\nt = Straight @s.o\n", "none has a place")

    def test_M47_two_plugs_and_two_interfaces_do_not_meet(self):
        self.refused("s = Straight @(0, 0)\nt = Straight @s.o by o\n", "a plug meets a socket")
        self.refused("s = Straight @(0, 0)\nt = Strange @s.o\n", "Bus plug", "Other socket")

    def test_M47_an_interface_that_is_its_own_mate_meets_either_way(self):
        d = compile(BUS + "a = Rd @(0, 0)\nb = Rd @a.b by a\nc = Rd @b.b by b\n")
        self.assertEqual(at(d, "b"), (3, 0, 0))
        self.assertEqual(at(d, "c"), (8, 1, 2))
        self.assertEqual(self.errors(d), [])
        self.assertEqual(ends(d, "b-b-there"), ["b.b.there", "c.b.back"])
        self.assertEqual(d.nets["b-b-there"].limit, "the feeders stop")
        self.refused("a = Rd @(0, 0)\nb = Rd @a.b\n", "say which")

    def test_M47_at_the_modules_own_face(self):
        d = compile(BUS + "box (0, 0) (9, 2)\nsocket i: Bus @(0, 0, w)\ns = Straight @i\n")
        self.assertEqual(at(d, "s"), (0, 0, 0))
        self.assertEqual(ends(d, "i-iron"), ["." + "i.iron", "s.i.iron"])

    def test_M47_by_a_stacks_last_cell(self):
        d = compile(BUS + "s = Stack<cell=Straight, n=3> @(0, 0)\nr = Right @s[-1].o\n")
        self.assertEqual(at(d, "r"), (12, 0, 0))
        self.assertEqual(ends(d, "s-2-o-iron"), ["r.i.iron", "s/2.o.iron"])
        self.assertEqual(self.errors(d), [])

    def test_M48_the_size_that_fits(self):
        for x, want in ((5, 1), (9, 5), (204, 200)):
            d = compile(BUS + f"s = Straight @(0, 0)\ng = Straight<length=fit> @s.o to t.i\n"
                        f"t = Straight @({x}, 0)\n")
            self.assertEqual(size(d, "g", "length"), want)
            self.assertEqual(self.errors(d), [])

    def test_M48_two_sizes_and_every_turn(self):
        for k, (x, y) in enumerate(((20, 11), (-11, 20), (-20, -11), (11, -20))):
            d = compile(BUS + f"s = Straight @(0, 0, rot {k})\ng = Right<before=fit, after=fit> @s.o to t.i\n"
                        f"t = Straight @({x}, {y}, rot {(k + 1) % 4})\n")
            self.assertEqual((size(d, "g", "before"), size(d, "g", "after")), (14, 8))
            self.assertEqual(self.errors(d), [])

    def test_M48_a_gap_no_size_fits_says_why(self):
        far = "g = Straight<length=fit> @s.o to t.i\n"
        self.refused("s = Straight @(0, 0)\nt = Straight @(20, 2)\n" + far, "2 down (y) tiles out of line")
        self.refused("s = Straight @(0, 0)\nt = Straight @(20, 2, rot 1)\n" + far, "does not turn")
        self.refused("s = Straight @(0, 0)\nt = Straight @(-9, 0)\n" + far, "too near, or behind")
        self.refused("s = Straight @(0, 0)\nt = Straight @(4, 0)\n" + far, "no room")
        self.refused("s = Straight @(0, 0)\ng = Straight<length=fit> @s.o\n", "nothing to reach")

    def test_M48_more_than_one_answer_is_never_picked(self):
        two = ("module Two<p=1, q=1> box (0, 0) ($p + $q - 1, 2) {\n  socket i: Bus @(0, 0, w)\n"
               "  plug o: Bus @($p + $q - 1, 0, e)\n}\ns = Straight @(0, 0)\nt = Straight @(20, 0)\n")
        self.refused(two + "g = Two<p=fit, q=fit> @s.o to t.i\n", "never picks")
        d = compile(BUS + two + "g = Two<p=fit, q=3> @s.o to t.i\n")
        self.assertEqual(size(d, "g", "p"), 13)

    def test_M48_a_written_size_is_held_to_the_gap(self):
        self.refused("s = Straight @(0, 0)\ng = Straight<length=9> @s.o to t.i\nt = Straight @(20, 0)\n",
                     "7 across (x) tiles away")

    def test_M48_half_a_size_is_no_size(self):
        self.refused("module Even<n=1> box (0, 0) (2 * $n - 1, 2) {\n  socket i: Bus @(0, 0, w)\n"
                     "  plug o: Bus @(2 * $n - 1, 0, e)\n}\ns = Straight @(0, 0)\n"
                     "g = Even<n=fit> @s.o to t.i\nt = Straight @(9, 0)\n", "n=2.5")

    def test_M49_a_net_of_faces_is_a_net_a_lane(self):
        d = compile(BUS + "s = Straight @(0, 0)\n")
        self.assertEqual(sorted(d.nets), ["s/run-copper", "s/run-iron", "s/run-steel"])
        d = compile(BUS + "s = Sci @(0, 0)\n")
        self.assertEqual(sorted(d.nets), ["s/run-a-l", "s/run-a-r", "s/run-b-l", "s/run-b-r"])
        self.assertEqual(ends(d, "s/run-b-r"), ["s.i.b.r", "s.o.b.r"])

    def test_M49_faces_placed_by_cells_join_as_well(self):
        d = compile(BUS + "s = Straight @(0, 0)\nt = Straight @(4, 0)\n")
        self.assertEqual(ends(d, "s-o-iron"), ["s.o.iron", "t.i.iron"])

    def test_M49_a_net_of_the_players_is_kept(self):
        d = compile(BUS + "s = Straight @(0, 0)\nt = Straight @(4, 0)\nnet mine: s.o.iron -> t.i.iron\n")
        self.assertIn("mine", d.nets)
        self.assertNotIn("s-o-iron", d.nets)
        self.assertIn("s-o-copper", d.nets)

    def test_M49_faces_that_touch_and_do_not_meet_are_an_error(self):
        d = compile(BUS + "s = Straight @(0, 0)\nt = Straight @(4, 1)\n")
        self.assertIn("2 of 3 lanes touch", codes(d, "face-touch")[0].text())
        d = compile(BUS + "s = Straight @(0, 0)\nt = Strange @(4, 0)\n")
        self.assertIn("Other socket", codes(d, "face-touch")[0].text())

    def test_M46_a_face_takes_the_interfaces_parameters(self):
        d = compile(BUS + "p = Pipe<item=coal> @(0, 0)\nq = Pipe<item=coal> @p.o\n")
        self.assertEqual(self.errors(d), [])
        self.assertEqual(d.ports["q.i.a"].items, (("coal",),))
        self.refused("p = Pipe<item=coal> @(0, 0)\nq = Pipe<item=stone> @p.o\n", "not the same one", "item=stone against item=coal")

    def test_M46_a_module_with_faces_stands_alone(self):
        import os
        import tempfile
        from fk.design import elaborate
        from tests.test_design_elaborate import cat
        with tempfile.TemporaryDirectory() as folder:
            p = os.path.join(folder, "t.fk")
            with open(p, "w", encoding="utf-8") as f:
                f.write(BUS)
            d = elaborate(p, {"length": 6}, catalog=cat(), module="Straight")
        self.assertEqual(self.errors(d), [])
        self.assertEqual(d.ports[".o.iron"].edge.at(d.root), ((5, 0), "e"))

    def test_M2_an_interface_is_imported(self):
        d = compile('import Bus, Straight from "lib.fk"\ns = Straight @(0, 0)\nt = Straight @s.o\n',
                    files={"lib.fk": BUS})
        self.assertEqual(self.errors(d), [])


if __name__ == "__main__":
    unittest.main()
