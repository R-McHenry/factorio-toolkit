"""Sushi nets in the corpus's score (C1, C2, N10): a sushi net's connections are read on
joining, reported (never a refusal: the owner, 2026-12-13, part 12 has scores and two refusals),
and have no share; the design's ordinary ends are scored as usual. Scripted figures, no game."""
import unittest
from types import SimpleNamespace

from fk.corpus import score as A
from fk.corpus import run as R
from fk.design.model import CONSUMER, DRIVER
from fk.judge.table import JudgeRow
from tests import _oracle_fakes as F


def design():
    """Top level: sushi net `mix` (two chests -> a1.feed, a2.feed, end.fill) and ordinary net
    `packs` (a1.take, a2.take -> red)."""
    root = SimpleNamespace(name="root")
    root.root = root

    def net(ports, sushi):
        return SimpleNamespace(scope="", sushi=sushi,
                               connections=tuple(SimpleNamespace(port=p) for p in ports))
    return SimpleNamespace(name="d", root=root, nets={
        "mix": net(("cu.take", "gear.take", "a1.feed", "a2.feed", "end.fill"), True),
        "packs": net(("a1.take", "a2.take", "red"), False)})


MIX = ("copper-plate", "iron-gear-wheel")


def table():
    return F.table(
        F.ask("cu.take", DRIVER, 0, net="mix", items=("copper-plate",)),
        F.ask("gear.take", DRIVER, 0, net="mix", items=("iron-gear-wheel",)),
        F.ask("a1.feed", CONSUMER, 0, net="mix", items=MIX),
        F.ask("a2.feed", CONSUMER, 0, net="mix", items=MIX),
        F.ask("end.fill", CONSUMER, 0, net="mix", items=MIX),
        F.ask("a1.take", DRIVER, 0.15, net="packs", items=("automation-science-pack",)),
        F.ask("a2.take", DRIVER, 0.15, net="packs", items=("automation-science-pack",)),
        F.ask("red", CONSUMER, 0.3, net="packs", items=("automation-science-pack",)))


def arrived(missing=()):
    out = [("mix", "cu.take", DRIVER, "copper-plate", True),
           ("mix", "gear.take", DRIVER, "iron-gear-wheel", True)]
    for port in ("a1.feed", "a2.feed", "end.fill"):
        for it in MIX:
            out.append(("mix", port, CONSUMER, it, (port, it) not in missing))
    return tuple(out)


def measurement(red=0.3, missing=(), jams=(), sushi_got=0.0):
    rows = [F.row("red", red, net="packs", asked=0.3)]
    # the sushi rows' figures are no rate (asked 0): whatever they read is not compared
    rows += [F.row(p, sushi_got, net="mix", asked=0.0) for p in ("a1.feed", "a2.feed",
                                                                  "end.fill")]
    m = F.measurement(*rows)
    from dataclasses import replace
    return replace(m, arrived=arrived(missing), jams=tuple(jams))


def scored(m, own=None):
    d = design()
    own = own if own is not None else {"red": 0.3}
    return A.score(F.entry(own=own), d, F.layout_of(d), table(), own=own, measurement=m,
                   judged=F.judged(("mix", True), ("packs", True)))


class SushiScoreTest(unittest.TestCase):
    def test_N10_every_item_arrived_and_no_jam_is_joined(self):
        a = scored(measurement())
        self.assertFalse(a.refused, a.lines)
        self.assertEqual([r[0] for r in a.rows], ["red"])          # only the ordinary end
        self.assertEqual({(n, p, j) for n, p, _i, j in a.sushi},
                         {("mix", "a1.feed", True), ("mix", "a2.feed", True),
                          ("mix", "end.fill", True)})
        self.assertEqual(a.findings, ())

    def test_N10_sushi_consumers_have_no_share(self):
        # Lua mode's figures for the mix's consumers are given; the routed oracle reads
        # something else there: no share
        a = scored(measurement(sushi_got=2.0),
                  own={"red": 0.3, "a1.feed": 0.3, "a2.feed": 0.3, "end.fill": 0.0})
        self.assertEqual([r[0] for r in a.rows], ["red"])
        self.assertAlmostEqual(a.least, 1.0)

    def test_N10_an_item_not_arrived_is_reported_naming_item_and_port(self):
        a = scored(measurement(missing={("a2.feed", "iron-gear-wheel")}))
        self.assertFalse(a.refused)
        self.assertEqual([(f.code, f.where, f.warning) for f in a.findings],
                         [("sushi-not-joined", "a2.feed", True)])
        self.assertIn("iron-gear-wheel", a.findings[0].msg)
        self.assertIn(("mix", "a2.feed", False), {(n, p, j) for n, p, _i, j in a.sushi})

    def test_N10_a_jam_is_reported_not_refused(self):
        a = scored(measurement(jams=("mix",)))
        self.assertFalse(a.refused)
        self.assertIn(("sushi-jam", "mix"), [(f.code, f.where) for f in a.findings])

    def test_C1_the_ordinary_end_downstream_is_scored_as_usual(self):
        a = scored(measurement(red=0.2))
        self.assertFalse(a.refused)
        self.assertAlmostEqual(a.least, 0.2 / 0.3)

    def test_C4_a_sushi_consumer_is_never_short_by_design(self):
        got = A.short_by_design(design(), table(), {"red": 0.3, "a1.feed": 0.0,
                                                    "end.fill": 0.0})
        self.assertEqual(got, ())


class SushiRunTest(unittest.TestCase):
    def test_C1_no_share_for_a_sushi_consumer(self):
        got = R._shares(design(), table(), measurement(sushi_got=0.0), {"red": 0.3,
                                                                       "a1.feed": 0.3})
        self.assertEqual([p for p, _s in got], ["red"])

    def test_C5_a_sushi_row_is_not_compared_with_the_judge(self):
        judged = SimpleNamespace(rows=(
            JudgeRow("packs", "red", CONSUMER, 0.3, None, 0.3, True, True, False),
            JudgeRow("mix", "a1.feed", CONSUMER, 0.0, None, 0.0, True, True, False)))
        got = R.judge_accuracy(judged, measurement(sushi_got=1.0), design(), table())
        self.assertEqual([g[0] for g in got], ["red"])


if __name__ == "__main__":
    unittest.main()
