"""A path that names no file is a misuse that says where it looked (B16). No game."""
import os
import tempfile
import unittest

from fk import api


class Paths(unittest.TestCase):
    def test_B16_a_path_that_names_no_file_says_where_it_looked(self):
        with tempfile.TemporaryDirectory() as d:
            here = os.getcwd()
            os.chdir(d)
            try:
                for call, name, made_by in ((api.read_reading, "start.json", "fk read"),
                                            (api.read_terrain, "ground.txt", "fk terrain read"),
                                            (api.elaborate, "power.fk", "")):
                    with self.assertRaises(api.Misuse) as cm:
                        call(name)
                    msg = str(cm.exception)
                    self.assertIn(os.path.abspath(name), msg)          # the full path looked at
                    self.assertIn(os.getcwd(), msg)                    # the folder the script runs in
                    self.assertIn(made_by, msg)                        # what keeps such a file
            finally:
                os.chdir(here)


if __name__ == "__main__":
    unittest.main()
