"""tools/route_done.py: the four distances and the bridge count (5.0, W1), on made-up runs: no
routing here, so the whole file is well under a second. Also the carrier counts of
tools/route_engines.py that distance 3 reads, and the bench's hourglass job."""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import route_bench       # noqa: E402
import route_done        # noqa: E402
import route_engines     # noqa: E402

FAIL_SRC, FAIL_NET = sorted(route_done.ASKED_TO_FAIL)[0]


def net(source, name, outcome="routed", build=1, why=""):
    return {"source": source, "build": build, "net": name, "outcome": outcome, "why": why}


def row(name, verdict="router", by="hand", key="~a/i0", item="iron-plate"):
    binding = {"key": key, "kind": "hand", "lane": "", "name": "fast-inserter",
               "pos": [1.5, 0.5], "carries": 2.5, "required": 5.0} if key else None
    return {"net": name, "item": item, "asked": 5.0, "got": 2.5, "verdict": verdict, "by": by,
            "binding": binding, "bounds": {"source": 5.0, "sink": 6.2, "corridor": None},
            "basis": "design", "reason": None, "number": None, "short": [],
            "why": {"source": "", "sink": "", "corridor": ""},
            "sink_of": 5.0, "corridor_full": True, "chain": [], "note": "", "stop": None}


def carriers(source, belts=0, ug=0, split=0, hands=0, build=1):
    return {"source": source, "build": build, "belts": belts, "undergrounds": ug,
            "splitters": split, "inserters": hands, "pipes": 0, "other": 0}


def tally(nets=(), short=(), carry=(), sources=()):
    return {"head": "now", "nets": list(nets), "short": list(short), "carriers": list(carry),
            "sources": list(sources)}


def bench(jobs=(), secs=1.0, budget=50.0):
    return {"head": "now", "jobs": list(jobs), "secs": secs, "budget": budget}


def job(name, secs=0.1, budget=3, outcome="routed", connect="ok", short=()):
    return {"job": name, "secs": secs, "budget": budget, "outcome": outcome, "connect": connect,
            "throughput": "ok", "failed": {}, "short": list(short)}


class BridgesTest(unittest.TestCase):
    def test_a_name_counts_wherever_it_is_defined_and_a_dotted_one_at_its_modules_top(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.mkdir(os.path.join(tmp, "fkcore"))
            files = {
                "route.py": "GROUP_BUDGET = 3.0\n\ndef outer():\n    def _leave():\n"
                            "        pass\n\n\ndef route():\n    pass\n\n"
                            "# _patch_net is only spoken of here\nx = '_widen'\n",
                "steiner.py": "class TapSink:\n    pass\n",
                "m2m.py": "class LeftTap:\n    def route(self):\n        pass\n\n\n"
                          "def route(cat):\n    pass\n",
            }
            for name, text in files.items():
                with open(os.path.join(tmp, "fkcore", name), "w", encoding="utf-8") as fh:
                    fh.write(text)
            got = route_done.bridges(tmp)
        self.assertEqual(got, {"TapSink": ["fkcore/steiner.py:1"],
                               "LeftTap": ["fkcore/m2m.py:1"],
                               "m2m.route": ["fkcore/m2m.py:6"],
                               "_leave": ["fkcore/route.py:4"],
                               "GROUP_BUDGET": ["fkcore/route.py:1"]})

    def test_the_tree_itself_is_read(self):
        got = route_done.bridges()
        self.assertLessEqual(set(got), set(route_done.BRIDGES))
        self.assertEqual(len(route_done.BRIDGES), 20)


class DistancesTest(unittest.TestCase):
    def test_a_failed_net_counts_unless_its_test_makes_it_fail(self):
        t = tally(nets=[net("example:a", "x"), net("example:a", "y", "failed", why="no way"),
                        net(FAIL_SRC, FAIL_NET, "failed", build=2)],
                  short=[{"source": "example:b", "build": 1, "rows": [], "error": "KeyError: 1"}],
                  sources=[{"source": "example:c", "problem": True, "result": "raised"}])
        d = route_done.nets_distance(t)
        self.assertEqual((d["n"], d["of"], d["asked"]), (3, 3, 1))
        self.assertEqual(d["failed"], ["example:a#1 y: no way"])

    def test_every_made_to_fail_key_names_a_test_in_the_tree(self):
        # a renamed test left its old key behind once: its net counted as a failed net and as
        # a router-bound root. The tree is read, nothing is imported
        import ast
        for source, _net in sorted(route_done.ASKED_TO_FAIL):
            mod, cls, name = source.split(".")
            with open(os.path.join(ROOT, "tests", mod + ".py"), encoding="utf-8") as f:
                tree = ast.parse(f.read())
            tests = {n.name for c in tree.body if isinstance(c, ast.ClassDef) and c.name == cls
                     for n in c.body if isinstance(n, ast.FunctionDef)}
            self.assertIn(name, tests, source)

    def test_router_bound_roots_are_counted_and_a_reason_takes_one_out(self):
        rows = [row("a"), row("b", by="upstream"), row("c", verdict="design"),
                row("d", key="~a/i0"), row("e", by="not routed", key=None)]
        t = tally(short=[{"source": "example:a", "build": 1, "rows": rows}])
        b = bench(jobs=[job("j", short=[row("p", by="lane", key="~p/b1")])])
        d = route_done.roots_distance(t, b, {})
        self.assertEqual((d["n"], d["tally"], d["bench"], d["named"]), (4, 3, 1, 0))
        self.assertEqual(d["elements"], 3)      # a and d name one hand; e names none; p a lane
        self.assertEqual(d["unnamed"], 1)       # e: no element, no reason
        t["short"].append({"source": FAIL_SRC, "build": 2, "rows": [
            dict(row(FAIL_NET, by="not routed", key=None), reason="made to fail")]})
        self.assertEqual(route_done.roots_distance(t, b, {})["n"], 4)
        named = {"example:a#1 a:iron-plate": "the design pins this hand",
                 "example:a#1 gone:iron-plate": "old"}
        d = route_done.roots_distance(t, b, named)
        self.assertEqual((d["n"], d["named"]), (3, 1))
        self.assertEqual(d["stale"], ["example:a#1 gone:iron-plate"])

    def test_carriers_are_belts_underground_ends_and_splitters_with_inserters_apart(self):
        base = tally(carry=[carriers("example:a", 10, 2, 1, hands=3),
                            carriers("example:b", 10, 0, 0, hands=3),
                            carriers("example:c", 5), carriers("tests.x", 1)])
        base["head"] = "base"
        now = tally(carry=[carriers("example:a", 9, 2, 1, hands=9),       # fewer; hands up
                           carriers("example:b", 10, 2, 0, hands=3),      # two more
                           carriers("tests.x", 50)])                      # not an example
        lines = []
        d = route_done.carriers_distance(base, now, lines.append)
        self.assertEqual(d["over"], ["b"])
        self.assertEqual(d["more"], 2)
        self.assertEqual(d["hands_up"], ["a"])
        self.assertEqual(d["n"], 2)             # b above, and c not built now
        self.assertEqual(d["alone"], ["example:c (base only)"])
        self.assertTrue(any("example" in ln for ln in lines))

    def test_the_bench_counts_problems_late_jobs_and_its_own_budget(self):
        b = bench(jobs=[job("a"), job("b", secs=4.0), job("c", outcome="TIMEOUT"),
                        job("d", connect="1/2 open: x")], secs=60.0)
        d = route_done.bench_distance(b)
        self.assertEqual((d["n"], d["late"], d["over"]), (4, ["b"], True))
        self.assertEqual(route_done.bench_distance(bench(jobs=[job("a")]))["n"], 0)


class GateTest(unittest.TestCase):
    def run_main(self, t, b, base, left):
        with tempfile.TemporaryDirectory() as tmp:
            paths = {}
            for name, data in (("t", t), ("b", b), ("base", base)):
                paths[name] = os.path.join(tmp, name + ".json")
                with open(paths[name], "w", encoding="utf-8") as fh:
                    json.dump(data, fh)
            out = io.StringIO()
            with mock.patch.object(route_done, "bridges", lambda root=None: left), \
                    contextlib.redirect_stdout(out):
                code = route_done.main(["--tally", paths["t"], "--bench", paths["b"], "--base",
                                        paths["base"], "--named", os.path.join(tmp, "none")])
        return code, out.getvalue().strip().splitlines()[-1]

    def test_it_exits_0_only_with_every_distance_and_the_bridge_count_at_0(self):
        base = tally(carry=[carriers("example:a", 10)])
        t = tally(nets=[net("example:a", "x")], carry=[carriers("example:a", 10)],
                  short=[{"source": "example:a", "build": 1, "rows": []}])
        b = bench(jobs=[job("a")])
        code, last = self.run_main(t, b, base, {})
        self.assertEqual(code, 0)
        self.assertEqual(last, "route_done: nets 0, router-bound 0, carriers 0, bench 0; "
                               "bridges 0: done")
        code, last = self.run_main(t, b, base, {"_leave": ["fkcore/route.py:1"]})
        self.assertEqual(code, 1)
        self.assertIn("bridges 1: not done", last)
        t["short"][0]["rows"] = [row("x")]
        code, last = self.run_main(t, b, base, {})
        self.assertEqual(code, 1)
        self.assertIn("router-bound 1,", last)

    def test_a_run_without_carrier_counts_is_not_judged(self):
        base = tally(carry=[carriers("example:a", 10)])
        t = tally(nets=[net("example:a", "x")])
        del t["carriers"]
        code, _last = self.run_main(t, bench(), base, {})
        self.assertEqual(code, 2)


class CarrierCountTest(unittest.TestCase):
    def test_a_layouts_route_entities_are_counted_by_kind(self):
        def e(name):
            return SimpleNamespace(name=name)
        lay = SimpleNamespace(entities={
            "~a/b0": e("transport-belt"), "~a/b1": e("fast-transport-belt"),
            "~a/u0": e("underground-belt"), "~a/u1": e("fast-underground-belt"),
            "~a/s0": e("splitter"), "~a/i0": e("fast-inserter"), "~w/p0": e("pipe"),
            "~w/p1": e("pipe-to-ground"), "row/belt0": e("transport-belt"),
            "m0": e("assembling-machine-1")})
        got = route_engines.count_carriers(SimpleNamespace(layout=lay))
        self.assertEqual(got, {"belts": 2, "undergrounds": 2, "splitters": 1, "inserters": 1,
                               "pipes": 2, "other": 0})


class HourglassJobTest(unittest.TestCase):
    def test_the_bench_has_an_hourglass_above_one_belt_inside_the_dearest_budget(self):
        hg = {j.name: j for j in route_bench.JOBS}["hourglass"]
        self.assertLessEqual(hg.budget, max(j.budget for j in route_bench.JOBS
                                            if j.name != "hourglass"))
        self.assertEqual(hg.text.count("rate=2/s> @(0,"), 10)      # 10 producers at 2/s: 20/s
        self.assertEqual(hg.text.count("Chest<provider"), 10)
        self.assertEqual(sum(1 for ln in hg.text.splitlines() if ln.startswith("net ")), 1)


if __name__ == "__main__":
    unittest.main()
