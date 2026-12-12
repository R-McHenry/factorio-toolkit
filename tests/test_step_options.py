"""SPEC B16: a step called with an option it does not take is a misuse of the call, refused by
name; an option nothing reads is never ignored. Options are Python keywords, so a misspelt or
retired one is the call's TypeError, before the step runs."""
import os
import shutil
import tempfile
import unittest

from fkcore import build as bd
from fkcore.catalog import Catalog
from fkcore.steps import StepError

CAT = Catalog.load()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class StepOptionsTest(unittest.TestCase):
    def setUp(self):
        d = tempfile.mkdtemp(prefix="fkopts-")
        self.addCleanup(shutil.rmtree, d, True)
        for n in ("main.fk", "nauvis.surface"):
            shutil.copy(os.path.join(ROOT, "games", "redgreen", n), d)
        self.d = bd.elaborate(bd.read_surface(d, "nauvis", cat=CAT))

    def test_unknown_refused(self):
        with self.assertRaises(TypeError) as got:
            bd.place(self.d, keep="pinned")             # 5.9: the option nothing read
        self.assertIn("keep", str(got.exception))
        with self.assertRaises(TypeError):
            bd.tier(self.d, "minimize", alow=["yellow"])
        with self.assertRaises(TypeError) as got:
            bd.run_models(self.d, stale=True)           # 5.9: the option nothing read
        self.assertIn("stale", str(got.exception))
        with self.assertRaises(TypeError):
            bd.cover_power(self.d, fresh=True)          # 5.8: the poles are laid anew always

    def test_a_value_that_is_no_option_is_refused_by_the_step(self):
        with self.assertRaises(StepError) as got:
            bd.route(self.d, only="some")
        self.assertIn("all or stale", str(got.exception))
        with self.assertRaises(StepError):
            bd.place(self.d, overlap=["a+b"])           # a pair, not words
        with self.assertRaises(StepError):
            bd.read_surface(self.d.root, "nauvis", unread={"hand": "any"})


if __name__ == "__main__":
    unittest.main()
