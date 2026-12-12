"""fk cut LAYOUT KEY[,KEY] --to FILE: the rows under those instances as a file of their own."""
import contextlib
import io
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from fkcore import __main__ as cli, fkp  # noqa: E402


class CutTest(unittest.TestCase):
    def test_cut_one_instance(self):
        d = tempfile.mkdtemp(prefix="fkcut-")
        self.addCleanup(shutil.rmtree, d, True)
        whole = os.path.join(ROOT, "corpus", "bay-redbay", "layout.fkp")
        part = os.path.join(d, "st", "c2.fkp")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cli.main(["cut", whole, "bay_redbay.c2", "--to", part]), 0)
        keys = list(fkp.load(part).entities)
        self.assertTrue(keys)
        self.assertTrue(all(k.startswith("bay_redbay/c2/") for k in keys), keys[:5])
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(cli.main(["cut", whole, "nosuch", "--to", part]), 2)
        self.assertIn("bay_redbay, power", err.getvalue())


if __name__ == "__main__":
    unittest.main()
