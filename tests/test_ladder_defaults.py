"""PLAN-ROUTER, "Added 12-07 (Rory): concessions to finish sooner": rung 1 (the inserter set at
each machine) is the only rung the climb takes by default, and the caveats are stated, not
built.

- a net short where an off rung is next reads "design: rung N (name) is off" with the element
  that binds (``tests/test_ladder.py`` has those lines, and the "would" text on request);
- a net that is ridden (or rides) is not climbed, and its line says so;
- a kept net's file keeps the ask its route was laid for (``design``'s ``asked`` line); a
  kept net whose ask rose is judged against it (SPEC S2, ``AskRoseBuildTest``)."""
import os
import shutil
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

from fkcore import design, flow, fkp, route
from tests.test_unit_hosts import CABLE, CAT, RIDE, routed

# the host fe_ (iron into a gear maker) carries cu_ (copper into a cable maker) on its free
# lane; both makers put out into chests, so the judge asks a rate of both nets
RIDDEN = RIDE.format(consumer=CABLE) + """
gb = Chest<provider, rate=1/s> @(30, 5)
kb = Chest<provider, rate=2/s> @(18, -2)
net go: g -> gb
net ko: k -> kb
"""


class RiddenTest(unittest.TestCase):
    def test_a_net_that_is_ridden_is_not_climbed_and_says_so(self):
        # the sizing made to ask too little (as tests/test_ladder.py's KeptTest): fe_'s hands
        # are short, and rung 1 (on by default) would lay fe_ again; fe_ is ridden by cu_
        real = route._sizing

        def low(flat, cat, *, ctx, **kw):
            need, hand = real(flat, cat, ctx=ctx, **kw)
            return {k: v * 0.3 for k, v in need.items()}, hand
        with mock.patch.object(route, "_sizing", low):
            _flat, r = routed(RIDDEN)
        self.assertEqual(r.rides, {"cu_": ["fe_"]})
        (s,) = [s for s in r.shorts if s.net == "fe_"]
        self.assertEqual((s.reason, s.rung), ("router", None))
        self.assertRegex(s.stop, r"^router: hand ~fe_/i\d+ @\(\d+,\d+\): other nets ride fe_'s "
                         r"belt: a net that is ridden is not climbed$")
        self.assertFalse([c for c in r.climbs if "fe_:" in c and "kept" in c])
        line = next(ln for ln in r.lines if ln.startswith("short ") and " fe_:" in ln)
        self.assertIn("a net that is ridden is not climbed", line)


class KeptAskTest(unittest.TestCase):
    def setUp(self):
        self.out = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.out, True)

    def test_a_net_file_records_the_ask_its_route_was_laid_for(self):
        design.write_net(self.out, "f", "a", "routed", [], asked=2.5)
        rec = design.read_net(design.net_path(self.out, "f", "a"))
        self.assertEqual(rec["asked"], 2.5)
        design.write_net(self.out, "f", "b", "routed", [])
        self.assertIsNone(design.read_net(design.net_path(self.out, "f", "b"))["asked"])

    def test_the_ask_of_a_net_is_what_its_consumers_ask(self):
        need = {("a", "m", "in"): 2.0, ("a", "n", "in"): 1.5, ("a", "p", "out"): 9.0,
                ("b", "m", "in"): 4.0, ("c", "m", "in"): float("inf")}
        self.assertEqual(flow.net_ask(need, "a"), 3.5)
        self.assertEqual(flow.net_ask(need, "a|b"), 7.5)            # a lane pair: both nets
        self.assertIsNone(flow.net_ask(need, "c"))
        self.assertIsNone(flow.net_ask(need, "z"))

    def kept(self, was, now):
        r = SimpleNamespace(kept=["a"], sizing={"need": {("a", "m", "in"): now}},
                            lines=["routed    b: 1 -> 1, 3 belts",
                                   "kept      a: its carriers are already laid (pinned)"])
        return r, flow.ask_rose(r, {"a": {"asked": was}})

    def test_a_kept_net_whose_ask_rose_says_so(self):
        r, rose = self.kept(2.5, 5.0)
        self.assertEqual(rose, {"a": (2.5, 5.0)})
        self.assertEqual(r.lines[1], "kept      a: kept as laid; its ask rose from 2.50 to "
                         "5.00/s (fk build --reroute a lays it again)")
        self.assertEqual(r.lines[0], "routed    b: 1 -> 1, 3 belts")
        for was, now in ((5.0, 5.0), (5.0, 2.5), (None, 5.0)):  # same, lower, never recorded
            r, rose = self.kept(was, now)
            self.assertEqual(rose, {})
            self.assertEqual(r.lines[1], "kept      a: its carriers are already laid (pinned)")

    def test_a_kept_file_keeps_the_ask_it_was_laid_for(self):
        belt = fkp.Entity("~a/b0", "transport-belt", 0.5, 0.5, 0, {})
        design.write_net(self.out, "f", "a", "routed", [belt], stamp=True, asked=2.5)
        ctx = SimpleNamespace(out=self.out)

        def r(kept):
            lay = SimpleNamespace(entities={belt.key: belt})
            return SimpleNamespace(layout=lay, kept=["a"] if kept else [],
                                   routed=[] if kept else ["a"], failed={}, patched={},
                                   rides={}, memo={}, accepted={},
                                   sizing={"need": {("a", "m", "in"): 5.0}})
        flow._write_nets(ctx, "f", r(True), ())
        self.assertEqual(design.read_net(design.net_path(self.out, "f", "a"))["asked"], 2.5)
        flow._write_nets(ctx, "f", r(False), ())             # laid again: today's ask
        self.assertEqual(design.read_net(design.net_path(self.out, "f", "a"))["asked"], 5.0)


class AskRoseBuildTest(unittest.TestCase):
    """SPEC S2: a kept route is judged on every build against its net's ask as it is now. The
    chest's rate rises from 1/s to 12/s: the route laid for 1/s carries less, so it is laid
    again; a rise its route still carries keeps it."""

    def setUp(self):
        game = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "games",
                            "redgreen")
        self.dir = tempfile.mkdtemp(prefix="fks2-")
        self.addCleanup(shutil.rmtree, self.dir, True)
        for name in ("nauvis.surface", "nauvis.build.fkb"):
            shutil.copy(os.path.join(game, name), self.dir)
        self.script = os.path.join(self.dir, "nauvis.build.fkb")

    def build(self, rate):
        with open(os.path.join(self.dir, "main.fk"), "w", encoding="utf-8") as fh:
            fh.write("q = Chest<requester, item=iron-plate, rate=20/s> @(0, 5)\n"
                     f"b = Chest<provider, rate={rate}/s> @(20, 5)\n"
                     "net fe: q -> b\n")
        flow.run(self.script, cat=CAT, echo=lambda _line: None, to="route")
        with open(os.path.join(self.dir, "out", "route.txt"), encoding="utf-8") as fh:
            return fh.read()

    def test_a_kept_route_that_no_longer_carries_its_ask_is_laid_again(self):
        self.build(1)
        said = self.build(1.05)
        self.assertRegex(said, r"kept\s+fe: its ask rose from 1\.00 to 1\.05/s; its route "
                               r"carries it")
        said = self.build(12)
        self.assertRegex(said, r"routed\s+fe: its ask rose from 1\.00 to 12\.00/s and its "
                               r"kept route carries less: laid again")
        out = os.path.join(self.dir, "out")
        self.assertEqual(design.read_net(design.net_path(out, "main", "fe"))["asked"], 12.0)


if __name__ == "__main__":
    unittest.main()
