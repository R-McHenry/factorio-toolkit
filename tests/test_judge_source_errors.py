"""J5: a design part of whose source is not in the layout is not complete, however well its nets are laid."""
import unittest

from fk import force
from fk.judge.table import Verdict
from tests.test_design_faces import BUS
from tests.test_design_elaborate import compile
from tests.test_library_belts import LIB, laid


def setUpModule():
    force.force("none")


def tearDownModule():
    force.clear()


class SourceErrors(unittest.TestCase):
    RUN = BUS + LIB + "socket i: Bus @(0, 0, w)\na = Run<length=5> @i\n"

    def verdict(self, more):
        return laid(compile(self.RUN + more)).verdict

    def test_J5_part_of_the_source_is_not_there(self):
        self.assertEqual(self.verdict(""), Verdict(True))
        for more in ("b = Run<length=fit> @a.o to c.i\nc = Run<of=Bus> @(20, 7)\n",          # out of line: b has no place
                     "b = Runs @a.o\n",
                     "module Bad box (0, 0) (5, 2) {\n  plug o: Bus @(3, 0, e)\n}\nb = Bad @(0, 20)\n",
                     "net x: a.nothing -> a.i.iron\n"):
            v = self.verdict(more)
            self.assertFalse(v.complete, more)
            self.assertGreater(v.source, 0, more)
        v = self.verdict("b = Runs @a.o\n")
        self.assertEqual(v.line(), "verdict: in error (1 error in the design's source)")

    def test_J5_J8_what_a_design_is_told_of_its_circuits_and_limits_is_no_error(self):
        from fk.judge.table import source_errors
        from fk.report import Finding

        class D:
            findings = (Finding("unlimited", "n", ""), Finding("wire-too-far", "w", ""), Finding("open-face", "f", "", warning=True))
        self.assertEqual(source_errors(D), ())
        self.assertIn("; 2 errors in the design's source)", Verdict(False, unrouted=1, source=2).line())


if __name__ == "__main__":
    unittest.main()
