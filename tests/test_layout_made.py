"""The line of a layout file that names the design it was made from (L6)."""
import os
import tempfile
import unittest

from fk import api
from fk.design import elaborate
from fk.layout import made
from tests import _atlaskit as K


class Made(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = tmp.name
        K.write(os.path.join(self.dir, "cell.fk"), K.SRC)

    def second_line(self, path):
        with open(path, encoding="utf-8") as f:
            return f.read().splitlines()[1]

    def test_L6_a_written_layout_names_its_source_parameters_and_research(self):
        path = K.compile_to(self.dir, "two", {"item": "copper-plate", "far": 6})
        self.assertEqual(self.second_line(path), "# from ../cell.fk research=none "
                         "params='{\"far\": 6, \"item\": \"copper-plate\"}'")
        m = made.read(path)
        self.assertEqual((os.path.normcase(m.source), m.params, m.research, m.edited),
                         (os.path.normcase(os.path.join(self.dir, "cell.fk")),
                          {"far": 6, "item": "copper-plate"}, "none", False))

    def test_L6_a_layout_read_and_written_again_keeps_it(self):
        path = K.compile_to(self.dir, "one")
        again = os.path.join(self.dir, "deep", "er", "one.fkp")
        os.makedirs(os.path.dirname(again))
        api.write_layout(api.read_layout(path), again)
        self.assertTrue(self.second_line(again).startswith("# from ../../cell.fk "))

    def test_L6_a_design_the_script_changed_says_so(self):
        api.force(research="none")
        d = api.elaborate(os.path.join(self.dir, "cell.fk"))
        d = api.add_net(d, "m", ["a.take"], ["b.fill"])
        r = api.route(d, api.standing_layout(d), api.asks(d))
        path = os.path.join(self.dir, "x.fkp")
        api.write_layout(r.layout, path)
        self.assertTrue(self.second_line(path).endswith(" edited"))

    def test_L6_a_design_no_script_read_has_no_line(self):
        api.force(research="none")
        d = elaborate(os.path.join(self.dir, "cell.fk"))     # not the script's step: a step inside
        r = api.route(d, api.standing_layout(d), api.asks(d))
        path = os.path.join(self.dir, "x.fkp")
        api.write_layout(r.layout, path)
        self.assertFalse(self.second_line(path).startswith("#"))


if __name__ == "__main__":
    unittest.main()
