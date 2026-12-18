"""The force a compile is for (SPEC F2, C5; NOTES "Answers to the proposals" 16): stated by the
make script, never assumed; the judge, the router and the oracle read the one statement."""
import os
import tempfile
import unittest

from fk import config
from fk import force as F
from fk.compile import context
from fk.report import Misuse

SRC = '''
import Chest from "machines.fk"
a = Chest @(0, 0)
b = Chest @(6, 0)
net n: a.take rate=1/s -> b.fill rate=1/s
'''


class Stated(unittest.TestCase):
    def setUp(self):
        F.clear()

    def tearDown(self):
        F.clear()

    def test_F2_research_gives_the_hands(self):
        self.assertEqual(F.force_of("none").hands, (1, 1))
        a = F.force_of("all")
        self.assertEqual((a.hand, a.bulk_hand, a.belt_stack), (4, 12, 4))
        # a named technology counts with its prerequisites (as the oracle researches it)
        two = F.force_of(["inserter-capacity-bonus-2"])
        self.assertEqual(two.hands, (2, 4))        # with bonus-1 and bulk-inserter before it
        # transport-belt-capacity-2 stands on inserter-capacity-bonus-7: every hand bonus there is
        self.assertEqual(F.force_of("transport-belt-capacity-2").hands, (4, 12))
        with self.assertRaises(Misuse):
            F.force_of(["no-such-technology"])

    def test_F2_no_silent_default(self):
        self.assertFalse(hasattr(config, "HANDS"))
        with self.assertRaises(F.NoForce) as e:
            F.hands()
        for word in ("none", "all", "named technologies"):
            self.assertIn(word, str(e.exception))

    def test_F2_C5_the_judge_reads_the_stated_force(self):
        from fk.facts import rates
        with self.assertRaises(F.NoForce):
            rates.inserter_rate("fast-inserter")
        F.force("none")
        one = rates.inserter_rate("fast-inserter")
        F.force("all")
        self.assertGreater(rates.inserter_rate("fast-inserter"), one)

    # This source's net names no item, so the search is never called; the stop comes from the
    # judge route asks whether the player's pieces carry the net (S2, pass 65; expected to fail
    # in pass 64, when route without a plan asked no judge). A net with an item stops in the
    # search as well.
    def test_F2_the_router_and_the_judge_stop_with_no_force(self):
        from fk.asks import step as asks
        from fk.design import elaborate
        from fk.judge import calls as judge
        from fk.router import calls as router
        from fk.router.standing import standing_layout
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "t.fk")
            with open(p, "w", encoding="utf-8") as f:
                f.write(SRC)
            design = elaborate(p)
        t = asks.asks(design)
        with self.assertRaises(F.NoForce):
            router.route(design, standing_layout(design), t)
        F.force("none")
        r = router.route(design, standing_layout(design), t)
        F.clear()
        with self.assertRaises(F.NoForce):
            judge.judge(design, r.layout, t)

    def test_F2_a_run_keeps_its_force_and_every_step_key_holds_it(self):
        with tempfile.TemporaryDirectory() as out:
            run = context.Run(out, echo=lambda _l: None)
            tok = context._current.set(run)
            try:
                self.assertIsNone(F.stated())
                F.force("all")
                self.assertEqual(run.force.hands, (4, 12))
                self.assertIsNone(F._bare.get())        # kept in the run, not the process
            finally:
                context._current.reset(tok)
        self.assertIsNone(F.stated())

    def test_F2_the_default_compile_stops_with_no_force(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "t.fk")
            with open(p, "w", encoding="utf-8") as f:
                f.write(SRC)
            with self.assertRaises(F.NoForce) as e:
                context.run_script(p, os.path.join(d, "out"), echo=lambda _l: None)
            self.assertIn("--research", str(e.exception))
            compiled = context.run_script(p, os.path.join(d, "out"), echo=lambda _l: None,
                                       research="none")
            self.assertTrue(compiled.written)


if __name__ == "__main__":
    unittest.main()
