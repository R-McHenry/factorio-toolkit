"""52-compact: the pull and the gap in the layout Lagrangian (Python and the kernel agree), rigid
bodies, the squeeze, and the write-back (fkcore.compact)."""
import os
import shutil
import tempfile
import unittest

from fkcore import compact, layout
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate_file
from fkcore.layout import Params, Spec, SpecInst, SpecNet, _place_py
from tests.test_layout import no_overlap, random_spec, square

CAT = Catalog.load()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EX = os.path.join(ROOT, "agent", "docs", "examples")
DOCS = os.path.join(ROOT, "agent", "docs")


def pulled_spec(seed, pull=300, gap=1):
    spec = random_spec(seed, sweeps=5, pairs=bool(seed % 2))
    spec.params.pull, spec.params.gap, spec.params.steps = pull, gap, (4, 2, 1)
    for k, inst in enumerate(spec.insts):
        if k % 2:
            inst.shapes = inst.shapes[:1]        # a body that does not turn
    return spec


class PullTest(unittest.TestCase):
    def test_python_and_rust_agree(self):
        if not layout.native_on() or not layout._kernel_takes(pulled_spec(1)):
            self.skipTest("no fkroute 0.5")
        for seed in range(6):
            with self.subTest(seed=seed):
                spec = pulled_spec(seed + 40, pull=200 * (seed % 3 + 1), gap=seed % 3)
                self.assertEqual(layout._place_native(spec), _place_py(spec))

    def test_pull_brings_a_lone_body_to_the_centre(self):
        spec = Spec((0, 0, 19, 19), [], [SpecInst("a", [square(2, 2)[0]], (1, 1, 0), True)], [],
                    Params(sweeps=30, steps=(4, 2, 1), pull=500))
        res = _place_py(spec)
        self.assertEqual(res.at[0], (9, 9, 0))
        spec.params.pull = 0
        self.assertEqual(_place_py(spec).at[0], (1, 1, 0))

    def test_gap_keeps_bodies_apart(self):
        a = SpecInst("a", [square(3, 3)[0]], (4, 8, 0), True)
        b = SpecInst("b", [square(3, 3)[0]], (12, 8, 0), True)
        spec = Spec((0, 0, 19, 19), [], [a, b], [], Params(sweeps=30, steps=(2, 1), pull=500,
                                                           gap=1))
        res = _place_py(spec)
        no_overlap(self, spec, res)
        (ax, ay, _r), (bx, by, _s) = res.at
        self.assertTrue(abs(ax - bx) >= 4 or abs(ay - by) >= 4, res.at)

    def test_one_shape_never_turns(self):
        spec = pulled_spec(7)
        res = _place_py(spec)
        for k, inst in enumerate(spec.insts):
            if len(inst.shapes) == 1 and res.at[k] is not None:
                self.assertEqual(res.at[k][2], 0)


class BodyTest(unittest.TestCase):
    def test_touching_footprints_join(self):
        one = [square(2, 2)[0]]
        insts = [SpecInst("col", one, (0, 0, 0), True), SpecInst("bcn", one, (2, 2, 0), True),
                 SpecInst("far", one, (6, 0, 0), True), SpecInst("port", [([], [[(9, 0)]])] * 4,
                                                                   (0, 0, 0), False)]
        spec = Spec((0, 0, 9, 9), [], insts, [], Params())
        self.assertEqual(compact.bodies_of(spec, skip={3}), [[0, 1], [2]])


class PushTest(unittest.TestCase):
    def test_push_keeps_order_and_gap(self):
        # three boxes in a row across rows 0 to 2: the first past the low end pushes the second
        boxes = [(0, 0, 3, 2), (5, 0, 8, 2), (20, 0, 23, 2)]
        shift = compact._push_axis(boxes, 2, 29, 1, 0)
        self.assertEqual(shift, [2, 2, 0])
        self.assertIsNone(compact._push_axis(boxes, 2, 11, 1, 0))

    def test_push_leaves_what_it_does_not_meet(self):
        boxes = [(0, 0, 3, 2), (1, 10, 4, 12)]
        self.assertEqual(compact._push_axis(boxes, 3, 29, 1, 0), [3, 2])


class SqueezeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.path = os.path.join(self.tmp, "compact.fk")
        shutil.copy(os.path.join(EX, "compact.fk"), self.path)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_squeeze_shrinks_and_writes_back(self):
        got = compact.compact_file(self.path, CAT, ["Spread"], compact.CParams(pull=400),
                                   True, log=lambda s: None)
        old, new = got["Spread"]
        self.assertEqual(old, (0, 0, 39, 29))

        def area(b):
            return (b[2] - b[0] + 1) * (b[3] - b[1] + 1)
        self.assertLess(area(new), area(old) // 2)
        flat = elaborate_file(self.path, CAT)
        inst = flat.insts["s"]
        # the module's origin stays: its box shrinks round the bodies where they stood
        self.assertEqual(tuple(inst.box), new)
        g, b = flat.insts["s/g"].hints["at"], flat.insts["s/b"].hints["at"]
        self.assertEqual((b[0] - g[0], b[1] - g[1]), (3, 0), "the beacon moves with its machine")
        built = layout.build_spec(flat, CAT, "Spread", True)
        res = layout.place(built.spec)
        self.assertFalse(res.unreached)


class ExampleBuildTest(unittest.TestCase):
    """compact.fk routes loose and squeezed (EXAMPLES.md's numbers)."""

    def test_both_route_and_the_squeezed_takes_fewer_belts(self):
        from tests.test_layout import paper_build
        got = []
        for squeeze_it in (False, True):
            d = tempfile.mkdtemp()
            try:
                shutil.copy(os.path.join(EX, "compact.fk"), d)
                if squeeze_it:
                    compact.compact_file(os.path.join(d, "compact.fk"), CAT, ["Spread"],
                                         compact.CParams(), True, log=lambda s: None)
                code, summary, carriers = paper_build(d, "compact", plot="60x60")
                self.assertEqual(code, 0)
                self.assertIn("3 connected, 0 open, 0 unrouted", summary)
                got.append(carriers)
            finally:
                shutil.rmtree(d, ignore_errors=True)
        self.assertEqual(got, [93, 18])


class AloneTest(unittest.TestCase):
    """alone_build: a squeezed module on a plot of its own routes every net (the loop's gate)."""

    def test_the_squeezed_example_routes_alone(self):
        d = tempfile.mkdtemp()
        try:
            shutil.copy(os.path.join(EX, "compact.fk"), d)
            path = os.path.join(d, "compact.fk")
            compact.compact_file(path, CAT, ["Spread"], compact.CParams(), True,
                                 log=lambda s: None)
            got = compact.alone_build(path, "Spread", os.path.join(d, "alone"))
            self.assertEqual((got["exit"], got.get("open"), got.get("unrouted")), (0, 0, 0))
            self.assertEqual(got["levels"].get("Spread"), 0)
        finally:
            shutil.rmtree(d, ignore_errors=True)


class ExampleTest(unittest.TestCase):
    """EXAMPLES.md's compact section quotes what `fk compact compact.fk Spread` prints (every line
    but the seconds), and the example's header names the command."""

    def test_docs_quote_the_output(self):
        path = os.path.join(EX, "compact.fk")
        lines = []
        compact.compact_file(path, CAT, ["Spread"], compact.CParams(), False, log=lines.append)
        with open(os.path.join(DOCS, "EXAMPLES.md"), encoding="utf-8") as fh:
            docs = fh.read()
        for line in lines:
            line = line.rsplit(", ", 1)[0] if line.strip().startswith("squeeze") else line
            self.assertIn(line, docs, f"EXAMPLES.md does not quote: {line}")


if __name__ == "__main__":
    unittest.main()
