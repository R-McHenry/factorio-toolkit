"""SPEC B16: a step called with an option it does not take is a misuse of the call, refused by
name; an option nothing reads is never ignored."""
import unittest

from fkcore import fkb
from fkcore.steps import StepError


class StepOptionsTest(unittest.TestCase):
    def test_unknown_refused(self):
        with self.assertRaises(StepError) as got:
            fkb.check_opts("place", ["--keep", "pinned"])
        self.assertIn("no option --keep", str(got.exception))
        self.assertIn("--overlap", str(got.exception))
        with self.assertRaises(StepError):
            fkb.check_opts("tier", ["minimize", "--alow", "yellow"])
        with self.assertRaises(StepError) as got:
            fkb.check_opts("run_models", ["--stale"])
        self.assertIn("takes no options", str(got.exception))

    def test_known_taken(self):
        fkb.check_opts("tier", ["minimize", "--allow", "yellow,red", "--red", "40"])
        fkb.check_opts("route", ["--only", "stale", "--retry-failed", "changed", "--try", "x"])
        fkb.check_opts("unread", ["--hand", "fast-inserter"])     # families: not checked
        fkb.check_opts("cover_power", ["--pole", "any", "--area", "0,0,9,9"])
        with self.assertRaises(StepError):
            fkb.check_opts("cover_beacons", ["--pole", "x"])
        self.assertEqual(set(fkb.OPTIONS), set(fkb.STEPS) - {"unread"})


if __name__ == "__main__":
    unittest.main()
