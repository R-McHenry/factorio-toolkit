"""A module that takes the interface of its faces (M50), and the library written so: belts.fk and sushi.fk."""
import os
import tempfile
import unittest

from fk import force
from fk.asks.step import asks
from fk.design import elaborate
from fk.judge.calls import judge
from fk.lang.parser import FkSyntaxError, parse
from fk.lang.unparse import text_of
from tests.test_design_elaborate import cat, codes, compile
from tests.test_design_faces import BUS, at, size



def setUpModule():
    force.force("none")


def tearDownModule():
    force.clear()


LIB = 'import Run, RightTurn, LeftTurn, StepRight, StepLeft from "belts.fk"\n'
ITEMS = ("iron-plate", "copper-plate", "steel-plate", "electronic-circuit", "iron-gear-wheel", "coal")
EXAMPLES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "examples", "mating")


def errors(d):
    return [f for f in d.findings if not getattr(f, "warning", False)]


def laid(d):
    """The verdict of a design whose belts the router has laid."""
    from fk.api import Options, plan_routes, route, standing_layout
    t = asks(d)
    base = standing_layout(d, None)
    r = route(d, base, t, options=Options(), plan=plan_routes(d, base, t))
    return judge(d, r.layout, t, routed=r)


class TakenInterface(unittest.TestCase):
    def test_M50_a_face_of_a_parameter_round_trips(self):
        src = "module M<of> box (0, 0) (3, width($of) - 1) {\n  socket i: $of @(0, 0, w)\n}\n"
        self.assertEqual(text_of(parse(text_of(parse(src)))), text_of(parse(src)))
        self.assertIn("width($of) - 1", text_of(parse(src)))
        for bad in ("module M<of> box (0, 0) (3, width(3)) {\n}\n", "module M<of> box (0, 0) (3, 1) {\n  socket i: $of<x=1> @(0, 0, w)\n}\n"):
            with self.assertRaises(FkSyntaxError):
                parse(bad)

    def test_M50_it_is_named_or_the_one_it_stands_against(self):
        d = compile(BUS + LIB + "a = Run<of=Bus, length=5> @(0, 0)\nb = Run @a.o\nc = RightTurn<before=1> @b.o\ns = Sci @(0, 20)\n"
                    "t = LeftTurn<after=2> @s.o\n")
        self.assertEqual(errors(d), [])
        self.assertEqual([size(d, n, "of") for n in "abct"], ["Bus", "Bus", "Bus", "Science"])
        self.assertEqual((at(d, "b"), at(d, "c")), ((5, 0, 0), (9, 0, 0)))
        self.assertEqual(d.ports["c.o.iron"].edge.in_(d.root).at(d.root), ((12, 2), "s"))
        self.assertEqual(d.ports["t.o.a.l"].edge.in_(d.root).at(d.root), ((3, 18), "n"))

    def test_M50_it_comes_with_its_values(self):
        d = compile(BUS + LIB + "p = Pipe<item=coal> @(0, 0)\nq = Run @p.o\nr = Pipe<item=coal> @q.o\n")
        self.assertEqual(errors(d), [])
        self.assertEqual(size(d, "q", "of"), "One<item=coal>")
        self.assertEqual(d.ports["q.i.a"].items, (("coal",),))

    def test_M50_a_size_that_fits_and_a_stack(self):
        d = compile(BUS + LIB + "a = Run<of=Bus> @(0, 0)\nb = Run<length=fit> @a.o to c.i\nc = LeftTurn<of=Bus> @(20, 0)\n"
                    "k = Stack<cell=Run, of=Bus, length=2, n=3> @(0, 10)\n")
        self.assertEqual(errors(d), [])
        self.assertEqual(size(d, "b", "length"), 16)
        self.assertEqual(at(d, "k/2"), (4, 0, 0))

    def test_M50_what_is_no_interface_is_said_once(self):
        f, = errors(compile(BUS + LIB + "a = Run<of=Buss> @(0, 0)\n"))
        self.assertEqual(f.code, "no-interface")
        self.assertIn("of=Buss is not an interface", f.msg)
        self.assertIn("unset-param", [f.code for f in errors(compile(BUS + LIB + "a = Run @(0, 0)\n"))])
        d = compile(BUS + "module Two<p, q> box (0, 0) (9, 2) {\n  socket i: $p @(0, 0, w)\n  plug o: $q @(9, 0, e)\n}\n"
                    "s = Straight @(0, 0)\na = Two @s.o\n")
        self.assertIn("takes 2 interfaces", codes(d, "mate")[0].msg)

    def test_M50_B9_a_copy_alone_has_the_interface_its_parameters_name(self):
        """What an Instance keeps is enough to route its module by itself, though the design's file never names the interface."""
        with tempfile.TemporaryDirectory() as folder:
            for name, text in (("lib.fk", BUS), ("t.fk", 'import Straight, Pipe from "lib.fk"\n' + LIB + "s = Straight @(0, 0)\nr = Run<length=6> @s.o\n"
                                                         "p = Pipe<item=coal> @(0, 9)\nq = Run @p.o\n")):
                with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
                    f.write(text)
            top = os.path.join(folder, "t.fk")
            d = elaborate(top, catalog=cat())
            self.assertEqual(errors(d), [])
            for n, port, items in (("r", ".o.steel", "steel-plate"), ("q", ".o.a", "coal")):
                alone = elaborate(top, dict(d.instances[n].params), catalog=cat(), module="Run")
                self.assertEqual(errors(alone), [])
                self.assertEqual(alone.ports[port].items, ((items,),))


class Library(unittest.TestCase):
    def test_M29_M50_every_run_turn_and_step_is_laid_at_any_width(self):
        for wide in (1, 2, 4, 6):
            bus = "interface Any {\n" + "".join(f"  l{i}: out {n} rate=7/s\n" for i, n in enumerate(ITEMS[:wide])) + "}\n"
            step = wide + 3
            d = compile(LIB + bus + "a = Run<of=Any, length=3> @(0, 0)\nb = RightTurn<before=1, after=2> @a.o\nc = LeftTurn @b.o\n"
                        f"e = StepRight<length={step}, right=1> @c.o\nf = StepLeft<length={step}, left=3> @e.o\n"
                        "socket i: Any @(0, 0, w)\n")
            self.assertEqual(errors(d), [], wide)
            got = laid(d)
            self.assertTrue(got.verdict.complete, (wide, [f.text() for f in got.findings]))

    def test_M29_N11_the_sushi_roads_are_complete_with_nothing_to_say(self):
        for name in ("crossroad", "loop", "block", "block-joined"):
            d = elaborate(os.path.join(EXAMPLES, name + ".fk"), catalog=cat())
            self.assertEqual([f.text() for f in d.findings], [], name)
            self.assertTrue(laid(d).verdict.complete, name)

    def test_M49_a_road_with_an_open_end_is_told(self):
        with open(os.path.join(EXAMPLES, "crossroad.fk"), encoding="utf-8") as f:
            src = f.read()
        d = compile(src.replace("en = End @an.o\n", ""))
        f, = codes(d, "open-face")
        self.assertIn("an.o meets nothing", f.msg)
        d = compile(BUS + "a = Straight @(0, 0)\nb = Straight @a.o\nport x: out steel-plate @(9, 2, e)\nnet x: b.o.steel -> x\n")
        self.assertEqual([(f.where, f.msg.split(" and no")[0]) for f in codes(d, "open-face")],
                         [("a.i", "a.i meets nothing"), ("b.o", "iron, copper of b.o join nothing")])

    def test_M2_a_design_with_the_name_of_the_library_file_it_uses(self):
        with tempfile.TemporaryDirectory() as folder:
            p = os.path.join(folder, "belts.fk")
            with open(p, "w", encoding="utf-8") as f:
                f.write(BUS + LIB + "a = Run<of=Bus> @(0, 0)\n")
            self.assertEqual(errors(elaborate(p, catalog=cat())), [])


if __name__ == "__main__":
    unittest.main()
