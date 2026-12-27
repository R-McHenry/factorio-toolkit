"""M2: a file does not import a name it defines itself."""
import os
import tempfile
import unittest

from fk.design.source import load
from fk.lang.parser import FkSyntaxError


class ImportClash(unittest.TestCase):
    def test_M2_importing_a_name_the_file_defines_is_refused_with_both_lines(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "x.fk")
            with open(path, "w") as f:
                f.write('import Refinery from "machines.fk"\n'
                        'module Refinery box (-2, -2) (2, 2) {\n  m = Refinery @(0, 0)\n}\n'
                        'x = Refinery @(0, 0)\n')
            with self.assertRaises(FkSyntaxError) as got:
                load(path)
        said = str(got.exception)
        for part in ("x.fk", "Refinery", "machines.fk", "line 2", "1"):
            self.assertIn(part, said)


if __name__ == "__main__":
    unittest.main()
