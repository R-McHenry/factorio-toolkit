"""5.0.1 (exp10's friction list): a coordinate list that starts with a minus is a value on the
command line, never an option: ``fk inspect -19,4,-3,14`` was "unrecognized arguments"."""
import argparse
import unittest
from unittest import mock

from fkcore import __main__ as cli


class CoordsTest(unittest.TestCase):
    def parsed(self, argv):
        got = {}

        def stop(self_, args=None, namespace=None):
            got["a"] = orig(self_, args, namespace)
            raise SystemExit(0)
        orig = argparse.ArgumentParser.parse_args
        with mock.patch.object(argparse.ArgumentParser, "parse_args", stop):
            with self.assertRaises(SystemExit):
                cli.main(argv)
        return got["a"]

    def test_a_negative_area_is_a_positional(self):
        self.assertEqual(self.parsed(["clear", ".", "-19,4,-3,14"]).area, "-19,4,-3,14")

    def test_options_around_it_still_read(self):
        a = self.parsed(["own", ".", "--surface", "lab", "-40,-12,-20,0"])
        self.assertEqual((a.area, a.surface), ("-40,-12,-20,0", "lab"))


if __name__ == "__main__":
    unittest.main()
