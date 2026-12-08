"""The corpus (SPEC part 12): every entry's format, and admission's comparison (C2) against a fake
oracle. Offline: nothing is routed and no game runs."""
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
from fkcore import fkp  # noqa: E402
from fkcore.catalog import Catalog  # noqa: E402

CAT = Catalog.load()
ENTRIES = corpus.entries(corpus.CORPUS)


class FormatTest(unittest.TestCase):
    def test_there_are_entries(self):
        names = {e.name for e in ENTRIES}
        for want in ("hourglass-8to8", "hourglass-32to32", "balancer-4x4", "smelter-stack"):
            self.assertIn(want, names)

    def test_every_entry_is_well_formed(self):
        """C2/C4 record: every end in asks.json is an end of the design and stands in the layout,
        with the design's role; every end has a rate, or null when marked intermittent; every design end is listed."""
        for e in ENTRIES:
            with self.subTest(entry=e.name):
                self.assertEqual(corpus.check_entry(e, CAT), [])

    def test_every_consumer_with_a_figure_is_positive(self):
        for e in ENTRIES:
            for end, a in e.ends.items():
                if a.get("rate") is not None:
                    self.assertGreater(a["rate"], 0, (e.name, end))

    def test_hourglass_asks_are_the_bench_s(self):
        import hourglass as hg
        for e in ENTRIES:
            if not e.name.startswith("hourglass-"):
                continue
            rates, nc, _wall = hg.spec(e.name.split("-", 1)[1])
            each = round(sum(rates) / nc, 4)
            with self.subTest(entry=e.name):
                self.assertEqual([e.ends[f"p{i}"]["rate"] for i in range(len(rates))], rates)
                self.assertEqual({e.ends[f"c{j}"]["rate"] for j in range(nc)}, {each})

    def test_admitted_records_match_their_layout(self):
        for e in ENTRIES:
            adm = e.admitted
            if adm:
                self.assertEqual(adm["layout_sha256"], corpus.sha256(e.path("layout.fkp")), e.name)

    def test_a_missing_end_is_found(self):
        e = next(x for x in ENTRIES if x.name == "hourglass-8to8")
        tmp = tempfile.mkdtemp()
        try:
            d = os.path.join(tmp, e.name)
            shutil.copytree(e.folder, d)
            asks = e.asks
            asks["ends"]["c99"] = {"role": "consumer", "net": "plates", "item": "iron-plate",
                                   "rate": 1.0}
            del asks["ends"]["c0"]["rate"]
            with open(os.path.join(d, "asks.json"), "w", encoding="utf-8") as fh:
                json.dump(asks, fh)
            got = corpus.check_entry(corpus.Entry(d), CAT)
            self.assertTrue(any(p.startswith("c99: not an end") for p in got), got)
            self.assertTrue(any(p.startswith("c99: not in layout") for p in got), got)
            self.assertTrue(any(p.startswith("c0: no rate") for p in got), got)
            asks["ends"]["c0"]["rate"] = 0.8
            del asks["ends"]["c99"]
            asks["ends"]["c1"]["rate"] = 9.0
            with open(os.path.join(d, "asks.json"), "w", encoding="utf-8") as fh:
                json.dump(asks, fh)
            got = corpus.check_entry(corpus.Entry(d), CAT)
            self.assertTrue(any("but its consumers ask" in p for p in got), got)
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

            def __init__(self, name):
                self.name = name

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def place(self, layout, at=(0, 0)):
                fake.calls.append(("place", os.path.basename(str(layout)), at))
                return "p"

            def feed(self, p, asks=None, **kw):
                fake.calls.append(("feed", p, sorted(asks or {})))

            def measure(self, p, ticks, asks=None, warm=0):
                fake.calls.append(("measure", ticks, warm))
                rows = []
                for end, a in sorted(asks.items()):
                    if a["role"] != "consumer" or end not in fake.got:
                        continue
                    if a.get("intermittent"):
                        rows.append((end, a["item"], None, fake.got[end],
                                     fake.connected.get(end, True)))
                    else:
                        rows.append((end, a["item"], a["rate"], fake.got[end]))
                return rows

        return type("oracle", (), {"Oracle": Oracle})


class AdmitTest(unittest.TestCase):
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
        got = {f"c{j}": 0.8 * 0.95 for j in range(8)}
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
        got["c5"] = 0.8 * 0.94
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
        _t, ok = corpus.compare([{"end": "c0", "item": "iron-plate", "asked": None, "got": 0.0,
                                  "connected": False}, ("c1", "iron-plate", 2.0, 2.0)], ends)
        self.assertFalse(ok)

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
    def test_the_stored_hourglass_layout_meets_its_asks_offline(self):
        e = next(x for x in ENTRIES if x.name == "hourglass-8to8")
        rows = corpus.judge_stored(e, CAT)
        self.assertTrue(all(corpus.met(a, g) for _e, role, _i, a, g in rows if role == "consumer"))

    def test_port_ends_are_judged(self):
        e = next(x for x in ENTRIES if x.name == "balancer-4x4")
        rows = corpus.judge_stored(e, CAT)
        got = {r[0]: r[4] for r in rows if r[1] == "consumer"}
        self.assertEqual(sorted(got), ["b/o0", "b/o1", "b/o2", "b/o3"])
        for v in got.values():
            self.assertAlmostEqual(v, 15.0, places=3)


if __name__ == "__main__":
    unittest.main()
