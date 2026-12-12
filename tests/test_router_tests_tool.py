"""tools/router_tests.py with a timing table that is behind the tests: a test the table names
that is gone is left out and named, not failed; a test the table has no seconds for has room in
its job's timeout; a class that is mostly set-up is not cut into chunks."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import router_tests as R  # noqa: E402


def _table(tests, classes=None, startup=1.0):
    """A table of {id: seconds}; the modules' seconds are their tests' and classes'."""
    classes = classes or {}
    rows, mods = {}, {}
    for t, s in tests.items():
        p = t.split(".")
        rows[t] = {"secs": s, "status": "ok", "module": p[1], "cls": ".".join(p[:-1]),
                   "paths": []}
        m = mods.setdefault(p[1], {"secs": 0.0, "tests": 0, "load": 0.0, "routes": False})
        m["secs"] += s
        m["tests"] += 1
    for c, s in classes.items():
        mods[c.split(".")[1]]["secs"] += s
    return {"tests": rows, "classes": dict(classes), "modules": mods, "startup": startup,
            "parallel_slowdown": 2.0, "smoke": []}


class GoneTest(unittest.TestCase):
    def test_a_test_the_table_names_that_is_gone_is_left_out_and_named(self):
        real = "tests.test_lanephys.LaneRows"
        gone = ["tests.test_lanephys.LaneRows.test_no_such_test_any_more",
                "tests.test_lanephys.NoSuchClass.test_x"]
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "o.json")
            p = subprocess.run(
                [sys.executable, os.path.join(ROOT, "tools", "router_tests.py"), "--child",
                 "--out", out, "--tests", gone[0], real, gone[1]],
                cwd=ROOT, capture_output=True, text=True, timeout=50,
                creationflags=R.NO_WINDOW)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            with open(out, encoding="utf-8") as f:
                r = json.load(f)
        self.assertEqual(sorted(r["gone"]), sorted(gone))
        self.assertTrue(r["tests"], "the tests that are there ran")
        bad = {t: v for t, v in r["tests"].items() if v["status"] not in R.PASS}
        self.assertEqual(bad, {})
        self.assertFalse([t for t in r["tests"] if "_FailedTest" in t or "no_such" in t])

    def test_the_summary_names_them_and_does_not_fail(self):
        j = R.Job("m", [], None, 1.0)
        j.how = "done"
        j.result = {"tests": {"tests.m.C.test_a": {"secs": 0.1, "status": "ok"}},
                    "gone": ["tests.m.C.test_b"]}
        said = []
        self.assertEqual(R.summary([j], 1.0, 1.0, False, echo=said.append), 0)
        self.assertTrue(any("gone tests.m.C.test_b" in s for s in said), said)


class UntimedTest(unittest.TestCase):
    def test_the_file_is_read_for_its_tests(self):
        mine = R.file_tests("test_router_tests_tool")
        self.assertIn("tests.test_router_tests_tool.UntimedTest."
                      "test_the_file_is_read_for_its_tests", mine)
        # a base's tests are the subclass's; a class that is no TestCase has none of its own
        self.assertIn("tests.test_router_tests_tool._Sub.test_from_the_mixin", mine)
        self.assertFalse([t for t in mine if "._Mixin." in t])

    def test_an_untimed_test_has_room_in_the_timeout(self):
        mod = "test_router_tests_tool"
        known = sorted(R.file_tests(mod))[:2]
        table = _table({t: 4.0 for t in known})
        n = len(R.file_tests(mod)) - 2
        self.assertEqual(len(R.untimed(table, mod)), n)
        self.assertAlmostEqual(R.untimed_secs(table, mod), n * 4.0)
        (job,) = R.module_jobs(table, [mod])
        # the estimate is every test at the module's mean, and the timeout is over it
        self.assertAlmostEqual(job.est, (8.0 + n * 4.0) * 2.0 + 1.0)
        self.assertGreater(job.timeout, job.est)

    def test_the_last_chunk_of_a_split_module_takes_them(self):
        mod = "test_router_tests_tool"
        ids = sorted(R.file_tests(mod))
        table = _table({t: 12.0 for t in ids[:3]})
        jobs = R.module_jobs(table, [mod])
        self.assertGreater(len(jobs), 1)
        by = {j.name: j for j in jobs}
        last = by[f"{mod}[{len(jobs)}/{len(jobs)}]"]
        self.assertIn("--skip", last.args)              # the module less the other chunks
        per = table["modules"][mod]["secs"] / 3
        self.assertGreaterEqual(last.est, (len(ids) - 3) * per * 2.0)
        first = by[f"{mod}[1/{len(jobs)}]"]
        self.assertLess(first.est, last.est)


class ChunkTest(unittest.TestCase):
    def test_a_class_that_is_mostly_set_up_stays_whole(self):
        heavy = {f"tests.test_x.Heavy.test_{i}": 0.1 for i in range(4)}
        light = {f"tests.test_x.Light.test_{i}": 8.0 for i in range(4)}
        table = _table({**heavy, **light}, {"tests.test_x.Heavy": 40.0})
        parts = R.chunks(table, "test_x")
        with_heavy = [p for p in parts if any(".Heavy." in t for t in p)]
        self.assertEqual(len(with_heavy), 1, parts)     # its set-up is paid once
        self.assertEqual(sorted(t for p in parts for t in p), sorted({**heavy, **light}))
        # and a class of long tests is still cut
        self.assertGreater(len([p for p in parts if any(".Light." in t for t in p)]), 1)


class _Mixin:
    def test_from_the_mixin(self):
        pass


class _Sub(_Mixin, unittest.TestCase):
    pass


class AllTest(unittest.TestCase):
    """``--all``: every test module, its own table; the router-only modes refuse it."""

    def test_every_module_and_its_own_table(self):
        mods = R.all_modules()
        self.assertIn("test_router_tests_tool", mods)
        self.assertIn("test_agent_kit", mods)                 # not a router module
        self.assertLess(set(R.router_modules()), set(mods))
        self.assertNotEqual(R.ALL_TABLE, R.TABLE)
        for mode in ("--smoke", "--changed"):
            self.assertEqual(R.main(["--all", mode]), 2, mode)


if __name__ == "__main__":
    unittest.main()
