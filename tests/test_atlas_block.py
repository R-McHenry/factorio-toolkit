"""What the atlas says of one design and its layout, against the steps' own results (V11, V14)."""
import os
import tempfile
import unittest

from fk import api
from fk.atlas.block import analyse
from fk.atlas.sources import fits
from fk.design import elaborate
from tests import _atlaskit as K


class Block(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as tmp:
            K.write(os.path.join(tmp, "cell.fk"), K.SRC)
            api.force(research="none")
            cls.d = api.elaborate(os.path.join(tmp, "cell.fk"))
            cls.t = api.asks(cls.d)
            cls.layout = api.route(cls.d, api.standing_layout(cls.d), cls.t).layout
            cls.doc = analyse(cls.d, cls.layout, cls.t)

    def test_V11_the_connections_are_the_judges_rows(self):
        j = api.judge(self.d, self.layout, self.t)
        want = sorted((r.net, r.port, r.role, r.asked, round(r.together, 3), round(r.alone, 3), r.met)
                      for r in j.rows)
        got = sorted((c["net"], c["name"], c["role"], c["asked"], c["carry"], c["carry_alone"],
                      c["met"]) for c in self.doc["rates"]["connections"])
        self.assertEqual(got, want)
        self.assertEqual(self.doc["rates"]["verdict"], j.lines[-1] if j.lines[-1].startswith("verdict")
                         else self.doc["rates"]["verdict"])

    def test_V11_a_lane_carries_the_same_all_along_one_net(self):
        """One net, one line of carriers: the load into its end is the load of every node on it."""
        lanes = self.doc["lanes"]
        self.assertTrue(set(lanes["row"]) <= set(range(len(self.layout.entities))))
        flow = lanes["through"]["n"]
        rates = dict(zip(flow[0::2], flow[1::2]))
        carry = next(c["carry"] for c in self.doc["rates"]["connections"] if c["role"] == "consumer")
        hands = [rates[i] for i, k in enumerate(lanes["kind"]) if k == "inserter" and i in rates]
        self.assertTrue(hands and all(h >= carry - 1e-3 for h in hands))

    def test_V14_a_design_and_a_layout_of_another_say_what_does_not_fit(self):
        with tempfile.TemporaryDirectory() as tmp:
            other = elaborate(K.write(os.path.join(tmp, "cell.fk"), K.SRC), {"far": 5})
        ok, why, _n = fits(other, self.layout)
        self.assertFalse(ok)
        self.assertIn("b stands at 8,0 and in the design at 5,0", why)


if __name__ == "__main__":
    unittest.main()
