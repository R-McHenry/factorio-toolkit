"""Sushi admission in the corpus (PROVISIONAL: C1, C2, N10; NOTES.md "Sushi admission (corpus
pass 14)"): a sushi net's connections are admitted on joining, not compared with Lua mode; the
design's ordinary ends are compared as usual. Scripted figures, no game."""
import unittest
from types import SimpleNamespace

from fk.corpus import admit as A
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


def admit(m, own=None):
    d = design()
    own = own if own is not None else {"red": 0.3}
    return A.admit(F.entry(own=own), d, F.layout_of(d), table(), own=own, measurement=m,
                   judged=F.judged(("mix", True), ("packs", True)))


class SushiAdmissionTest(unittest.TestCase):
    def test_N10_every_item_arrived_and_no_jam_admits(self):
        a = admit(measurement())
        self.assertTrue(a.admitted, a.lines)
        self.assertEqual([r[0] for r in a.rows], ["red"])          # only the ordinary end
        self.assertEqual({(n, p, j) for n, p, _i, j in a.sushi},
                         {("mix", "a1.feed", True), ("mix", "a2.feed", True),
                          ("mix", "end.fill", True)})

    def test_N10_sushi_consumers_are_not_compared_with_lua_mode(self):
        # Lua mode's figures for the mix's consumers (0.3, 0.3, 0) are given; the routed oracle
        # reads something else there: no comparison, still admitted
        a = admit(measurement(sushi_got=2.0),
                  own={"red": 0.3, "a1.feed": 0.3, "a2.feed": 0.3, "end.fill": 0.0})
        self.assertTrue(a.admitted, a.lines)

    def test_N10_an_item_not_arrived_refuses_naming_item_and_port(self):
        a = admit(measurement(missing={("a2.feed", "iron-gear-wheel")}))
        self.assertFalse(a.admitted)
        self.assertEqual([(f.code, f.where) for f in a.findings],
                         [("sushi-not-joined", "a2.feed")])
        self.assertIn("iron-gear-wheel", a.findings[0].msg)

    def test_N10_the_end_buffer_must_see_every_item(self):
        a = admit(measurement(missing={("end.fill", "copper-plate")}))
        self.assertFalse(a.admitted)

    def test_N10_a_consumer_the_oracle_read_nothing_for_refuses(self):
        m = measurement()
        from dataclasses import replace
        m = replace(m, arrived=tuple(x for x in m.arrived if x[1] != "a1.feed"))
        a = admit(m)
        self.assertFalse(a.admitted)
        self.assertIn("sushi-not-joined", [f.code for f in a.findings])

    def test_N10_a_jam_refuses_even_with_every_item_arrived(self):
        a = admit(measurement(jams=("mix",)))
        self.assertFalse(a.admitted)
        self.assertIn(("sushi-jam", "mix"), [(f.code, f.where) for f in a.findings])

    def test_C2_the_ordinary_end_downstream_is_compared_as_usual(self):
        a = admit(measurement(red=0.2))
        self.assertFalse(a.admitted)
        self.assertEqual([(f.code, f.where) for f in a.findings],
                         [("outside-oracle-tolerance", "red")])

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
