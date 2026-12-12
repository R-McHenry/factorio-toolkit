"""The oracle's Lua mode (fkcore.oraclelua): a design's nets carried by script. Needs the laptop's
Factorio (skipped without it)."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))

import corpus  # noqa: E402
from fkcore import oracle, oraclelua  # noqa: E402
from fkcore.catalog import Catalog  # noqa: E402

HAVE_GAME = os.path.isfile(oracle.EXE)


@unittest.skipUnless(HAVE_GAME, "no Factorio binary")
class SmelterStack(unittest.TestCase):
    def test_the_stack_makes_its_full_speed_figure(self):
        """24 stone furnaces with ore, coal and plates moved by script make 7.5 plates/s, and
        the three boxes take their 2.5/s each."""
        e = corpus.entries(which="smelter-stack")[0]
        cat = Catalog.load()
        flat = corpus.elaborate(e, cat)
        asks = {k: v for k, v in corpus.oracle_asks(e).items() if v is not None}
        with oracle.Oracle(name="t-lua-smelter") as o:
            r = oraclelua.run(o, flat, asks=asks)
        self.assertTrue(r.settled)
        self.assertEqual(r.left_out, [])
        self.assertAlmostEqual(r.made["iron-plate"]["products"]["iron-plate"], 7.5, delta=0.08)
        sinks = [row for row in r.rows if row.connected is not None]
        self.assertEqual(len(sinks), 3)
        for row in sinks:
            self.assertAlmostEqual(row.got, 2.5, delta=0.03, msg=row)


if __name__ == "__main__":
    unittest.main()
