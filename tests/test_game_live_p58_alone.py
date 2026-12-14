"""Pass 58: ``scripts.alone`` on a working maker, offline and against a private game.

Corpus chain-redchain's FurnCell alone, its pass-through plate input written 0, its ore input
written 2.0/s and its plate output 1.19/s, routed with the express effort. Offline: the ask table
carries the plate output's written 1.19 as its figure, and the ore input's written 2.0 cut to what
the furnace draws for 1.19 plates/s (A4, A5: a driver is owed no more than is taken), 1.062.
Live (``game="routed"``, the oracle's standard test): complete, and each edge port gets its
asked figure within the judge tolerance; the furnace makes plates.

The live class is skipped unless env ``FK_FACTORIO`` names the game's executable and
``FK_LIVE=1``: one private game (the oracle's own, which makes and removes its folder); about
20 s.
"""
import os
import unittest

EXE = os.environ.get("FK_FACTORIO")
LIVE = os.environ.get("FK_LIVE") == "1" and bool(EXE) and os.path.exists(EXE or "")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(ROOT, "corpus", "chain-redchain", "design.fk")
PARAMS = {"plate": "iron-plate", "ore": "iron-ore"}
RATES = {"pl_in": 0, "ore_in": 2.0, "pl_out": 1.19}


def setUpModule():
    from fk import force
    force.force("all")                              # the entry's force (chain-redchain: all)


def tearDownModule():
    from fk import force
    force.clear()


def figures(table):
    return {r.port: r.figure for r in table.rows}


class AloneAsks(unittest.TestCase):
    def test_A4_A5_a_driver_written_above_the_draw_is_asked_the_draw(self):
        """The rates are written on the ports as source would write them; a consumer's is its
        figure, a driver's is cut to what its consumers draw (the furnace: 1.062 ore/s for 1.19
        plates/s), never raised to the written 2.0."""
        from fk.api import asks, elaborate
        from scripts.alone import with_rates
        d = with_rates(elaborate(SOURCE, PARAMS, module="FurnCell"), RATES)
        f = figures(asks(d))
        self.assertAlmostEqual(f[".pl_out"], 1.19, places=6)
        self.assertAlmostEqual(f[".ore_in"], 1.062, delta=0.001)
        self.assertLess(f[".ore_in"], 2.0)
        self.assertEqual(f[".pl_in"], 0.0)


@unittest.skipUnless(LIVE, "needs FK_FACTORIO and FK_LIVE=1")
class LiveAlone(unittest.TestCase):
    def test_O2_B9_the_cell_alone_makes_what_it_is_asked(self):
        from fk import config
        from scripts._common import EXPRESS
        from scripts.alone import alone
        a = alone(SOURCE, "FurnCell", PARAMS, rates=RATES, options=EXPRESS, game="routed",
                  factorio=EXE)
        print("\n" + "\n".join(a.lines))
        self.assertTrue(a.judged.verdict.complete, a.lines)
        self.assertIs(a.measurement.steady, True)
        got = a.measured
        self.assertGreater(got[".pl_out"][1], 0)
        for port in (".ore_in", ".pl_out"):
            asked, g = got[port]
            self.assertTrue(config.met(asked, g), (port, asked, g))


if __name__ == "__main__":
    unittest.main()
