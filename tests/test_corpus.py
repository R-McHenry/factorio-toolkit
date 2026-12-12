"""The corpus (SPEC part 12): every entry's format, admission's comparison against a fake oracle, the
build's one judge on stored layouts and the rounds. No game runs; two small hourglass cases are
routed. Budget: 20 s."""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import corpus  # noqa: E402
from fkcore import fkp, tolerances  # noqa: E402
from fkcore.catalog import Catalog  # noqa: E402

CAT = Catalog.load()
ENTRIES = corpus.entries(corpus.CORPUS)


class FormatTest(unittest.TestCase):
    def test_there_are_entries(self):
        names = {e.name for e in ENTRIES}
        for want in ("hourglass-8to8", "hourglass-32to32", "balancer-4x4", "smelter-stack"):
            self.assertIn(want, names)

    def test_every_entry_is_well_formed(self):
        """SPEC C2 and A6: an entry is the design and its layout; every end in asks.json is an end
        of the design and stands in the layout, with the design's role; every end has a figure,
        or null when marked intermittent; every design end is listed."""
        for e in ENTRIES:
            with self.subTest(entry=e.name):
                self.assertEqual(corpus.check_entry(e, CAT), [])

    def test_the_source_carries_every_figure(self):
        """SPEC A3 and A5: the design's own ask table (steps.asks) gives asks.json's figure at
        every end, so asks.json is a record of the source, not a second source."""
        for e in ENTRIES:
            with self.subTest(entry=e.name):
                self.assertEqual(corpus.table_against_asks(e, CAT), [])

    def test_every_consumer_with_a_figure_is_positive(self):
        """SPEC A6: a figure is a rate above zero."""
        for e in ENTRIES:
            for end, a in e.connections.items():
                if a.get("rate") is not None:
                    self.assertGreater(a["rate"], 0, (e.name, end))

    def test_hourglass_asks_are_the_bench_s(self):
        """SPEC C4: the asks are the bench's own; the only ones lowered are those Rory's 12-08
        decision lowered to what the oracle measured, each recorded in
        ``corpus.HOURGLASS_LOWERED`` and in the entry's asks.json (``lowered``)."""
        import hourglass as hg
        for e in ENTRIES:
            if not e.name.startswith("hourglass-"):
                continue
            name = e.name.split("-", 1)[1]
            rates, nc, _wall = hg.spec(name)
            each = round(sum(rates) / nc, 4)
            low = (corpus.HOURGLASS_LOWERED.get(name) or {}).get("connections", {})
            with self.subTest(entry=e.name):
                self.assertEqual([e.connections[f"p{i}"]["rate"] for i in range(len(rates))], rates)
                self.assertEqual({f"c{j}": e.connections[f"c{j}"]["rate"] for j in range(nc)},
                                 {f"c{j}": low.get(f"c{j}", each) for j in range(nc)})
                with open(e.path("asks.json"), encoding="utf-8") as fh:
                    self.assertEqual("lowered" in json.load(fh), bool(low))

    def test_admitted_records_match_their_layout(self):
        """SPEC C2 and C3: an admission is the record of a pass on this layout, at a named
        Factorio version."""
        for e in ENTRIES:
            adm = e.admitted
            if adm:
                self.assertEqual(adm["layout_sha256"], corpus.sha256(e.path("layout.fkp")), e.name)
                self.assertTrue(str(adm.get("factorio", "")).startswith("2."), e.name)

    def test_a_missing_end_is_found(self):
        e = next(x for x in ENTRIES if x.name == "hourglass-8to8")
        tmp = tempfile.mkdtemp()
        try:
            d = os.path.join(tmp, e.name)
            shutil.copytree(e.folder, d)
            asks = e.asks
            asks["connections"]["c99"] = {"role": "consumer", "net": "plates", "item": "iron-plate",
                                   "rate": 1.0}
            del asks["connections"]["c0"]["rate"]
            with open(os.path.join(d, "asks.json"), "w", encoding="utf-8") as fh:
                json.dump(asks, fh)
            got = corpus.check_entry(corpus.Entry(d), CAT)
            self.assertTrue(any(p.startswith("c99: not a connection") for p in got), got)
            self.assertTrue(any(p.startswith("c99: not in layout") for p in got), got)
            self.assertTrue(any(p.startswith("c0: no rate") for p in got), got)
            asks["connections"]["c0"]["rate"] = 0.8
            del asks["connections"]["c99"]
            # P1: the total is the lesser of supply and need; a consumer asked more than the
            # drivers supply leaves it at the supply, a total off both is found
            asks["connections"]["c1"]["rate"] = 9.0
            with open(os.path.join(d, "asks.json"), "w", encoding="utf-8") as fh:
                json.dump(asks, fh)
            self.assertEqual(corpus.check_entry(corpus.Entry(d), CAT), [])
            asks["nets"]["plates"]["total"] = 5.0
            with open(os.path.join(d, "asks.json"), "w", encoding="utf-8") as fh:
                json.dump(asks, fh)
            got = corpus.check_entry(corpus.Entry(d), CAT)
            self.assertTrue(any("but P1 gives" in p for p in got), got)
        finally:
            shutil.rmtree(tmp)


class _FakeOracle:
    """The oracle's API (fixed with the oracle agent): place, feed, measure, version."""

    def __init__(self, got, connected=None):
        self.got, self.connected, self.calls = got, connected or {}, []

    def module(self):
        fake = self

        class Oracle:
            version = "2.1.99-fake"

            def __init__(self, name, research="none"):
                self.name, self.research = name, research

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def place(self, layout, at=(0, 0), flat=None):
                fake.calls.append(("place", os.path.basename(str(layout)), at))
                return "p"

            def feed(self, p, asks=None, **kw):
                fake.calls.append(("feed", p, sorted(asks or {})))

            def measure(self, p, ticks, asks=None, warm=0, **kw):
                fake.calls.append(("measure", ticks, warm))
                rows = []
                for end in sorted(fake.got):
                    rate = (asks or {}).get(end)
                    rows.append((end, "iron-plate", rate, fake.got[end],
                                 fake.connected.get(end, fake.got[end] > 0), rate is None))
                return rows

        return type("oracle", (), {"Oracle": Oracle})


class AdmitTest(unittest.TestCase):
    """SPEC C2: admitted when every consumer end measures within 5% of its ask."""
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        src = next(x for x in ENTRIES if x.name == "hourglass-8to8")
        self.dir = os.path.join(self.tmp, src.name)
        shutil.copytree(src.folder, self.dir)
        for f in ("admitted.json",):
            if os.path.exists(os.path.join(self.dir, f)):
                os.remove(os.path.join(self.dir, f))
        self.e = corpus.Entry(self.dir)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def run_admit(self, got, connected=None):
        fake = _FakeOracle(got, connected)
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()):
            ok = corpus.admit_one(self.e, fake.module(), 600, 60, now="2026-12-07T00:00:00")
        return ok, fake

    def test_every_end_at_95_percent_admits_and_records(self):
        got = {f"c{j}": 0.8 * (1 - tolerances.ORACLE) for j in range(8)}
        ok, fake = self.run_admit(got)
        self.assertTrue(ok)
        rec = self.e.admitted
        self.assertEqual(rec["factorio"], "2.1.99-fake")
        self.assertEqual(rec["ticks"], 600)
        self.assertEqual(rec["layout_sha256"], corpus.sha256(self.e.path("layout.fkp")))
        self.assertEqual(len(rec["rows"]), 8)
        self.assertEqual([c[0] for c in fake.calls], ["place", "feed", "measure"])
        self.assertIn("p0", fake.calls[1][2])            # asks go to feed as well

    def test_one_end_short_is_not_admitted_and_writes_nothing(self):
        got = {f"c{j}": 0.8 for j in range(8)}
        got["c5"] = 0.8 * (1 - tolerances.ORACLE - 0.01)
        ok, _fake = self.run_admit(got)
        self.assertFalse(ok)
        self.assertIsNone(self.e.admitted)

    def test_an_end_the_oracle_did_not_measure_fails(self):
        got = {f"c{j}": 0.8 for j in range(7)}
        ok, _ = self.run_admit(got)
        self.assertFalse(ok)

    def test_intermittent_ends_pass_on_connection_only(self):
        ends = {"c0": {"role": "consumer", "item": "iron-plate", "rate": None,
                       "intermittent": True},
                "c1": {"role": "consumer", "item": "iron-plate", "rate": 2.0},
                "p0": {"role": "driver", "item": "iron-plate", "rate": 2.0}}
        table, ok = corpus.compare([("c0", "iron-plate", None, 0.01, True),
                                    ("c1", "iron-plate", 2.0, 1.95)], ends)
        self.assertTrue(ok)
        self.assertEqual([r[-1] for r in table], ["intermittent, connected", "pass"])
        _t, ok = corpus.compare([{"connection": "c0", "item": "iron-plate", "asked": None, "got": 0.0,
                                  "connected": False}, ("c1", "iron-plate", 2.0, 2.0)], ends)
        self.assertFalse(ok)

    def test_a_consumer_is_measured_against_the_designs_own_figure(self):
        """SPEC C1, C2, C4: with a Lua-mode figure a consumer passes on its share of that
        figure; a design that makes less than its ask with no routes is not admitted."""
        ends = {"c0": {"role": "consumer", "item": "x", "rate": 2.0}}
        table, ok = corpus.compare([("c0", "x", 2.0, 1.88)], ends)
        self.assertFalse(ok)                                   # 6% under the ask
        table, ok = corpus.compare([("c0", "x", 2.0, 1.88)], ends, lua={"c0": 1.95})
        self.assertTrue(ok)                                    # 3.6% under what the design makes
        self.assertAlmostEqual(table[0][4], 1.88 / 1.95)
        table, ok = corpus.compare([("c0", "x", 2.0, 1.5)], ends, lua={"c0": 1.5})
        self.assertFalse(ok)
        self.assertTrue(table[0][-1].startswith("DESIGN SHORT"))

    def test_drivers_are_not_judged(self):
        ends = {"c0": {"role": "consumer", "item": "x", "rate": 1.0},
                "p0": {"role": "driver", "item": "x", "rate": 5.0}}
        table, ok = corpus.compare([("c0", "x", 1.0, 1.0), ("p0", "x", 5.0, 0.0)], ends)
        self.assertTrue(ok)
        self.assertEqual([r[0] for r in table], ["c0"])

    def test_no_oracle_says_so(self):
        if corpus.load_oracle() is None:
            import contextlib
            import io
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = corpus.cmd_admit([self.e], 60, 0)
            self.assertEqual(rc, 2)
            self.assertIn("oracle not on this branch", buf.getvalue())


class JudgeTest(unittest.TestCase):
    """SPEC C1, C5 and A7: the build's one judge (steps.judge against steps.asks) grades the
    corpus; its figure per end, met at 99%."""
    def test_the_stored_hourglass_layout_is_complete(self):
        """SPEC C1: a design meets its asks when the one judge's verdict is complete."""
        e = next(x for x in ENTRIES if x.name == "hourglass-8to8")
        g, rows = corpus.grade_stored(e, CAT)
        self.assertTrue(g.complete, g.verdict)
        self.assertTrue(g.verdict.startswith("verdict: complete"))
        self.assertTrue(all(corpus.met(a, x) for _e, role, _i, a, x in rows if role == "consumer"))

    def test_the_rows_are_the_judge_s_own(self):
        """SPEC A3: the asked figure of a row is the ask table's, the judged one the judge's."""
        e = next(x for x in ENTRIES if x.name == "hourglass-8to8")
        g, rows = corpus.grade_stored(e, CAT)
        mine = {(g.names.get(r.connection, r.connection), r.role): (r.asked, r.got) for r in g.judged.rows}
        for end, role, _i, asked, got in rows:
            self.assertEqual(mine[(end, role)], (asked, got), end)

    def test_port_ends_are_judged(self):
        e = next(x for x in ENTRIES if x.name == "balancer-4x4")
        rows = corpus.judge_stored(e, CAT)
        got = {r[0]: r[4] for r in rows if r[1] == "consumer"}
        self.assertEqual(sorted(got), ["b/o0", "b/o1", "b/o2", "b/o3"])
        for v in got.values():
            self.assertAlmostEqual(v, 15.0, places=3)

    def test_the_judge_is_within_5_percent_of_the_oracle_on_admitted_layouts(self):
        """SPEC C5 on the hourglass entries' admitted layouts (every entry's, bays included, was
        checked 12-08: docs/notes-corpus.md): each consumer end's figure, up to its ask, is
        within 5% of what admission measured."""
        for e in ENTRIES:
            if not e.name.startswith("hourglass-") or not e.admitted:
                continue
            with self.subTest(entry=e.name):
                o = {d["connection"]: d["got"] for d in map(corpus.oracle_row, e.admitted["rows"])}
                for end, role, _i, asked, got in corpus.judge_stored(e, CAT):
                    if role != "consumer" or got is None or o.get(end) is None:
                        continue
                    j = min(got, asked) if asked else got
                    self.assertLessEqual(abs(j - o[end]), tolerances.JUDGE * o[end] + 1e-9, end)

    def test_the_judge_command_caps_the_judges_figure_at_the_ask(self):
        """SPEC C5: ``corpus.py judge`` compares like with like: the judge's figure (what the
        route can carry) capped at the ask before it is set against the oracle's (what the end
        took), as the test above does."""
        # a route that carries 1.5/s to an end asked 1/s that the oracle measured at 0.98/s
        self.assertLess(corpus.judge_gap(1.0, 1.5, 0.98), tolerances.JUDGE)
        self.assertAlmostEqual(corpus.judge_gap(1.0, 0.9, 1.0), 0.1)
        self.assertAlmostEqual(corpus.judge_gap(None, 1.5, 1.0), 0.5)   # no ask: no cap
        self.assertIsNone(corpus.judge_gap(1.0, None, 1.0))
        self.assertIsNone(corpus.judge_gap(1.0, 1.0, None))


class RoundsTest(unittest.TestCase):
    """SPEC C6: the corpus is routed in rounds of increasing effort; a design passes at the first
    round that meets its asks, and the result records the round."""

    def test_rounds_file(self):
        rounds = corpus.load_rounds()
        self.assertEqual([r["n"] for r in rounds], [1, 2, 3, 4, 5])
        efforts = [(r.get("ladder") or {}).get("effort", 0) for r in rounds]
        self.assertEqual(efforts, sorted(efforts))
        for r in rounds:              # each round is a whole build: route, hands, tier
            self.assertIn("hands", r)
            self.assertIn("tier", r)

    def test_stops_at_the_first_round_met(self):
        e = next(x for x in ENTRIES if x.name == "hourglass-8to8")
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()):
            rows = corpus.run_rounds(e, CAT, corpus.load_rounds())
        self.assertEqual([(r["round"], r["met"]) for r in rows], [(1, True)])
        self.assertTrue(rows[0]["verdict"].startswith("verdict: complete"))
        self.assertTrue(rows[0]["outer"])

    def test_a_round_passes_on_the_full_verdict_not_the_outer_consumers(self):
        """SPEC C1, C6: a round whose outer consumers are met but whose verdict is short (an
        interior net short) does not pass; both readings are reported."""
        import contextlib
        import dataclasses
        import io
        from unittest import mock
        from fkcore import steps
        e = next(x for x in ENTRIES if x.name == "hourglass-8to8")
        real = corpus.judge_build

        def short_inside(*a, **k):
            g = real(*a, **k)
            net = next(iter(g.judged.nets))
            g.judged.nets[net] = dataclasses.replace(
                g.judged.nets[net], status="short", cls="unresolved", why="an interior net")
            g.judged.verdict = steps.Verdict.of(g.judged.nets.values())
            return g
        with mock.patch.object(corpus, "judge_build", short_inside), \
                contextlib.redirect_stdout(io.StringIO()):
            rows = corpus.run_rounds(e, CAT, corpus.load_rounds()[:1])
        (r,) = rows
        self.assertFalse(r["met"])
        self.assertTrue(r["outer"])
        self.assertTrue(r["verdict"].startswith("verdict: short"))
        self.assertEqual([n[:3] for n in r["nets"]], [["plates", "short", "unresolved"]])

    def test_a_round_the_toolkit_cannot_tell_apart_is_not_run_again(self):
        e = next(x for x in ENTRIES if x.name == "hourglass-16to4")
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()):
            rows = corpus.run_rounds(e, CAT, corpus.load_rounds(), all_rounds=True)
        self.assertEqual([r["round"] for r in rows], [1, 2, 3, 4, 5])
        from fkcore import route
        import inspect
        # a round whose effective settings equal an earlier one's is reported as that round
        keys = {}
        for rnd in corpus.load_rounds():
            build = corpus.round_build(e, rnd)
            keys[rnd["n"]] = corpus.effective(route.route_layout, build)[2]
        for r in rows:
            first = next(n for n in sorted(keys) if keys[n] == keys[r["round"]])
            self.assertEqual(r["same_as"], None if first == r["round"] else first)

    def test_an_entry_does_not_choose_its_effort(self):
        """SPEC C6: build.json keeps bounds, keep-outs, force and warm; the round brings the rest."""
        for e in ENTRIES:
            self.assertNotIn("ladder", e.build, e.name)
            self.assertNotIn("m2m", e.build.get("route") or {}, e.name)


if __name__ == "__main__":
    unittest.main()
