"""Promises of SPEC.md about the build script, the step data and the document itself that need
no router: B1, B11, B18, U2, U6, P2, T2, D4, and the judge's half of B9.

Offline; the builds are the smelting example's (about a second each); sized at about fifteen
seconds. ``python tests/test_contract.py --write-surface`` writes the surface file of B18 again.
"""
import copy
import dataclasses
import inspect
import json
import os
import re
import shutil
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from fkcore import cells, default_build, fkp, script, steps  # noqa: E402
from fkcore.catalog import Catalog  # noqa: E402
from tests.test_script import Recorder, game, offline  # noqa: E402
from tests import test_judge  # noqa: E402
from tools import spec_status  # noqa: E402

CAT = Catalog.load()
SURFACE = os.path.join(ROOT, "tests", "data", "contract-surface.json")

MY_BUILD = '''"""A designer's own build: no fkcore.script.run, its own order, its own loop."""
import sys
from fkcore import script, steps
from fkcore.catalog import Catalog

STEPS = [("read_surface", ("nauvis",), {}), ("read_terrain", (), {}), ("elaborate", (), {}),
         ("size", (), {}), ("asks", (), {}), ("place", (), {"keep": "pinned"}),
         ("route", (), {"hand": "any"}), ("hands", ("minimize",), {}), ("judge", (), {}),
         ("cover_power", (), {"pole": "any"}), ("floorplan", (), {}), ("checks", (), {}),
         ("write_layout", (), {})]


def main(folder):
    with script.Build(folder, cat=Catalog.load(), echo=lambda line: None,
                      force=steps.Force()) as b:
        for name, words, options in STEPS:
            getattr(b, name)(*words, **options)
        belts = b.search("smelting", kind="transport-belt")
    print(f"code {b.code}; {len(belts)} belts; {b.verdict.line}")
    return b.code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
'''


class AScriptIsPython(unittest.TestCase):
    """SPEC B1: a build script is Python that imports the toolkit; how it is structured and run
    is the designer's business."""

    def test_a_script_of_its_own_shape_run_by_python_builds(self):
        d = game()
        self.addCleanup(shutil.rmtree, d, True)
        path = os.path.join(d, "my_build.py")
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(MY_BUILD)
        env = dict(os.environ, PYTHONPATH=ROOT)
        got = subprocess.run([sys.executable, path, d], cwd=d, env=env, capture_output=True,
                             text=True, timeout=120,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        self.assertEqual(got.returncode, 0, got.stderr[-800:])
        self.assertRegex(got.stdout, r"code 0; [1-9]\d* belts; verdict: ")
        self.assertTrue(os.path.exists(os.path.join(d, "smelting.fkp")))
        self.assertTrue(os.path.exists(os.path.join(d, "out", "judge.txt")))


class Search(test_judge._Case):
    """SPEC B11: step data can be searched by net, role, kind and area."""

    def test_a_layout_by_net_role_kind_and_area(self):
        flat, lay, _failed = self.laid(test_judge.FULL)
        on = steps.search(lay, CAT, flat=flat, net="fe")
        carriers = steps.search(lay, CAT, flat=flat, net="fe", role="carrier")
        takers = steps.search(lay, CAT, flat=flat, net="fe", role="consumer")
        self.assertEqual(sorted(e.key for e in takers), ["g/m0", "g/m1"])
        self.assertEqual([e.key for e in steps.search(lay, CAT, flat=flat, net="fe",
                                                      role="driver")], ["src/c0"])
        self.assertTrue(carriers)
        self.assertEqual({e.attrs["net"] for e in carriers}, {"fe"})
        self.assertEqual(len(on), len(carriers) + 3)
        hands = steps.search(lay, CAT, kind="inserter")
        self.assertTrue(hands)
        self.assertEqual({CAT.kind(e.name) for e in hands}, {"inserter"})
        self.assertEqual(steps.search(lay, CAT, kind=hands[0].name, net=hands[0].attrs["net"]),
                         [e for e in hands if e.attrs["net"] == hands[0].attrs["net"]
                          and e.name == hands[0].name])
        e = carriers[0]
        box = (*lay.xy(e), *lay.xy(e))               # one cell: its first and last are the same
        there = steps.search(lay, CAT, area=box)
        self.assertIn(e, there)
        self.assertEqual({x.key for x in there},
                         {x.key for x in lay.entities.values() if cells.in_box(box, lay.xy(x))})
        # a box two cells wide and one high: the cell beside it is in, the row below is not
        x, y = lay.xy(e)
        wide = steps.search(lay, CAT, area=(x, y, x + 1, y))
        self.assertEqual({k.key for k in wide}, {k.key for k in lay.entities.values()
                                                 if lay.xy(k) in ((x, y), (x + 1, y))})
        self.assertLess(len(there), len(lay.entities))
        self.assertEqual(steps.search(lay, CAT, flat=flat, net="fe", role="carrier", area=box,
                                      kind=e.name), [e])
        self.assertEqual(steps.search(lay, CAT, net="no-such-net"), [])
        with self.assertRaises(ValueError):
            steps.search(lay, CAT, role="maker")

    def test_a_table_by_net_role_and_kind(self):
        table, j = self.judged(test_judge.FULL)
        rows = steps.search(table, net="fe", role="consumer")
        self.assertEqual(sorted(r.connection for r in rows), ["g/m0", "g/m1"])
        self.assertEqual(steps.search(table, kind="holder"), list(table.rows))
        self.assertEqual(steps.search(table, kind="port"), [])
        self.assertEqual([r.connection for r in steps.search(j, net="gw", role="consumer")],
                         ["out/c0"])
        with self.assertRaises(ValueError):
            steps.search(table, area=(0, 0, 1, 1))


class JudgeOneNet(test_judge._Case):
    """The judge's half of promise B9 (the router's is the router branch's ``route_unit`` and
    ``route_net``, so the promise is not named as tested): ``judge(only=)`` for one net or one
    unit."""

    def test_one_net_and_one_unit_of_a_whole_judgement(self):
        table, whole = self.judged(test_judge.FULL)
        _t, one = self.judged(test_judge.FULL, only="gw")
        self.assertEqual(list(one.nets), ["gw"])
        self.assertEqual(one.nets["gw"], whole.nets["gw"])
        self.assertEqual(one.rows, [r for r in whole.rows if r.net == "gw"])
        self.assertIn("1 net", one.verdict.line)
        _t, none = self.judged(test_judge.FULL, only=["nowhere"])
        self.assertEqual((none.rows, none.nets), ([], {}))
        _t, both = self.judged(test_judge.FULL, only=["fe", "gw"])
        self.assertEqual(both.nets, whole.nets)


class OnlyTheDataPassedIn(unittest.TestCase):
    """SPEC U2: a step's result depends only on the data passed into it; stores key on the
    content of that data. Held here for the steps up to ``place`` and for ``asks`` and
    ``judge``; the route step also reads its net files and a clock (docs/notes-spec-steps.md)."""

    def test_the_same_game_in_two_folders_gives_the_same_results_and_keys(self):
        got = []
        for _k in range(2):
            d = game()
            self.addCleanup(shutil.rmtree, d, True)
            with script.Build(d, cat=CAT, echo=lambda _l: None, force=steps.Force(),
                              resume=True) as b:
                b.read_surface("nauvis")
                b.read_terrain()
                b.elaborate()
                b.size()
                tables = b.asks()
                b.place(keep="pinned")
                got.append((b._key, {f: t.lines for f, t in tables.items()},
                            {f: fkp.dumps(lay) for f, lay in b.layouts.items()}))
        self.assertIsNotNone(got[0][0])
        self.assertEqual(got[0], got[1])

    def test_asks_and_judge_read_their_arguments_alone(self):
        case = test_judge._Case("setUp")
        case.setUp()
        self.addCleanup(case.doCleanups)
        flat, lay, failed = case.laid(test_judge.FULL)
        table = steps.asks(flat, CAT)
        first = steps.judge(flat, lay, CAT, table, failed=failed)
        here = os.getcwd()
        os.chdir(os.path.dirname(ROOT))
        self.addCleanup(os.chdir, here)
        # a second layout of the same text, in a node of its own (a piece is bound to its node
        # and is not copied out of it)
        f2, l2 = copy.deepcopy(flat), fkp.loads(fkp.dumps(lay))
        self.assertIsNot(l2.node, lay.node)
        t2 = steps.asks(f2, CAT)
        self.assertEqual((t2.rows, t2.nets, t2.lines), (table.rows, table.nets, table.lines))
        again = steps.judge(f2, l2, CAT, t2, failed=dict(failed or {}))
        self.assertEqual((again.rows, again.nets, again.lines),
                         (first.rows, first.nets, first.lines))


class EachStepReportsItsTime(unittest.TestCase):
    """SPEC U6: the toolkit promises nothing about how long a step takes; each step reports its
    time."""

    def test_a_line_of_seconds_for_every_step_run(self):
        d = game()
        self.addCleanup(shutil.rmtree, d, True)
        said = []
        with script.Build(d, cat=CAT, echo=said.append, force=steps.Force()) as b:
            offline(b, write=False)
        with open(os.path.join(d, "out", "timings.txt"), encoding="utf-8") as fh:
            lines = [ln for ln in fh.read().splitlines() if ln.strip()]
        ran = [ln.cmd for ln in b.lines]
        timed = [ln.split()[0] for ln in lines if re.search(r"\d+\.\d s", ln)]
        self.assertEqual([c for c in ran if c in timed], ran)
        self.assertGreaterEqual(len(timed), len(ran))


class NothingEscalatesByDefault(unittest.TestCase):
    """SPEC P2 (12-08): the router lays under the settings written and nothing escalates on its
    own; the hands and belt tiers a build may use are its steps' settings. The default build
    sizes its hands (``hands minimize``) and allows yellow belts, and writes no other setting."""

    def test_the_default_build_raises_hands_and_nothing_else(self):
        rec = Recorder()
        default_build.build(rec)
        calls = {c[0]: c for c in rec.calls}
        text = json.dumps(rec.calls, default=str)
        self.assertIn("hands", calls)
        self.assertIn("minimize", json.dumps(calls["hands"], default=str))
        # the route starts at the lowest hand and no other setting is written
        route = json.dumps(calls["route"], default=str)
        self.assertIn("any", route)
        for word in ("width", "branch", "ground", "lanes", "accept", "ladder", "settings"):
            self.assertNotIn(word, route)
        # the belt tier is not raised: yellow is all the tier step may lay
        self.assertIn("yellow", json.dumps(calls["tier"], default=str))
        self.assertNotIn("red", text.replace("redgreen", ""))


class TheScriptsChanges(unittest.TestCase):
    """SPEC B12: a script may read and change the data between steps, and may create instances
    and nets; anything it changes is the designer's."""

    def setUp(self):
        self.d = game()
        self.addCleanup(shutil.rmtree, self.d, True)

    def build(self, between=None, added=None, own=True, **kw):
        said = []
        with script.Build(self.d, cat=CAT, echo=said.append, force=steps.Force(), **kw) as b:
            b.read_surface("nauvis")
            b.read_terrain()
            b.elaborate()
            if added:
                b.add("smelting", added, name="more plates")
            b.size()
            b.place(keep="pinned")
            b.route(only="stale", hand="any")
            if between:
                lay = b.layouts["smelting"]
                self.given = between(b, lay)
                b.take(layouts={"smelting": self.given}, name="my hand", own=own)
            b.hands("minimize")
            b.tier("minimize", allow="yellow")
            b.cover_power(pole="any")
            b.floorplan()
            b.checks()
            b.write_layout()
        return b, said

    @staticmethod
    def faster(b, lay):
        """The layout with the smelters' first hand laid as a bulk inserter."""
        e = lay.entities["smelt/f0"]
        bulk = dataclasses.replace(e, name="bulk-inserter", attrs=dict(e.attrs))
        return lay.copy(entities=dict(lay.entities, **{e.key: bulk}))

    def test_a_row_the_script_changed_is_the_designers_and_stands(self):
        from fkcore import design
        b, _said = self.build(self.faster)
        lay = b.layouts["smelting"]
        mine = [e for e in lay.entities.values() if e.attrs.get("patch")]
        self.assertEqual([(e.key, e.name, e.attrs["patch"]) for e in mine],
                         [("smelt/f0", "bulk-inserter", "my hand")])
        key = mine[0].key
        # the hands step laid the lowest hand there again: it was put back, and said so
        self.assertEqual(b.kept, [("hands", "smelting", key)])
        with open(os.path.join(self.d, "out", "hands.txt"), encoding="utf-8") as fh:
            self.assertIn(f"smelting {key}: bulk-inserter stands as 'my hand' left it (hands "
                          "had laid ", fh.read())
        # the layout handed in was not changed, and the written file carries the mark
        self.assertNotIn("patch", self.given.entities[key].attrs)
        written = fkp.load(os.path.join(self.d, "smelting.fkp")).entities[key]
        self.assertEqual((written.name, written.attrs["patch"]),
                         ("bulk-inserter", "my hand"))
        other = b.search("smelting", net="plates", role="carrier")[0]
        self.assertEqual(design.owners({"status": "routed", "seed": [], "ents": [mine[0], other]}),
                         {key: "designer", other.key: "toolkit"})

    def test_a_candidate_the_script_only_chose_stays_the_toolkits(self):
        b, _said = self.build(self.faster, own=False)
        lay = b.layouts["smelting"]
        self.assertEqual([e for e in lay.entities.values() if e.attrs.get("patch")], [])
        self.assertEqual(b.kept, [])
        self.assertNotEqual(lay.entities["smelt/f0"].name, "bulk-inserter")   # hands' again

    def test_an_instance_and_a_net_the_script_creates_are_source_to_the_steps_after(self):
        more = ("src2 = Chest<requester, item=iron-gear-wheel, rate=1/s> @(1, 1)\n"
                "box2 = Chest<provider> @(1, 6)\n"
                "net plates2: src2 -> box2\n")
        with open(os.path.join(self.d, "smelting.fk"), encoding="utf-8") as fh:
            before = fh.read()
        b, said = self.build(added=more)
        self.assertEqual(b.code, 0)
        flat, lay = b.flats["smelting"], b.layouts["smelting"]
        self.assertIn("box2", flat.insts)
        self.assertIn("plates2", flat.nets)
        self.assertEqual(flat.by_script, {"insts": {"src2": "more plates", "box2": "more plates"},
                                          "nets": {"plates2": "more plates"}})
        self.assertIn("box2/c0", lay.entities)                       # placed
        self.assertTrue(b.search("smelting", net="plates2", role="carrier"))   # and routed
        self.assertIn("box2/c0", fkp.load(os.path.join(self.d, "smelting.fkp")).entities)
        # the file on disk is the designer's own text, and the build does not say it moved
        with open(os.path.join(self.d, "smelting.fk"), encoding="utf-8") as fh:
            self.assertEqual(fh.read(), before)
        self.assertFalse([ln for ln in said if "smelting.fk" in ln and "changed" in ln])
        # a build without the call has neither
        b2, _ = self.build()
        self.assertNotIn("box2", b2.flats["smelting"].insts)
        self.assertEqual(b2.flats["smelting"].by_script, {})

    def test_what_add_refuses(self):
        from fkcore import fkb as fkbmod
        with script.Build(self.d, cat=CAT, echo=lambda _l: None, force=steps.Force()) as b:
            with self.assertRaises(fkbmod.FkbError):
                b.add("smelting", "x = Chest<provider> @(1, 1)\n")      # before read_surface
            b.read_surface("nauvis")
            with self.assertRaises(fkbmod.FkbError):
                b.add("nowhere", "x = Chest<provider> @(1, 1)\n")
            with self.assertRaises(fkbmod.FkbError):
                b.add("smelting", "net : ->\n")


def _spec():
    with open(spec_status.default_spec(), encoding="utf-8") as fh:
        return fh.read()


class TheDocument(unittest.TestCase):
    def test_default_policies_are_listed_in_part_11_and_nowhere_else(self):
        """SPEC T2: default policies are listed in part 11 and nowhere else."""
        text = _spec()
        parts = re.split(r"(?m)^## (\d+)\. ", text)
        where = {}
        for k in range(1, len(parts) - 1, 2):
            for pid in re.findall(r"(?m)^- \*\*([A-Z]\d+)\.", parts[k + 1]):
                where[pid] = parts[k]
        policies = sorted(p for p in where if p.startswith("P"))
        self.assertTrue(policies)
        self.assertEqual({where[p] for p in policies}, {"11"})
        self.assertEqual([p for p, part in where.items() if part == "11" and p not in policies],
                         [])

    def test_every_gap_is_listed_against_a_promise_id(self):
        """SPEC D4: where a promise is not kept, the gap is listed against the promise's id."""
        text = _spec()
        ids = set(re.findall(r"(?m)^- \*\*([A-Z]\d+)\.", text))
        gaps = text[text.index("Known gaps"):]
        rows = [ln for ln in gaps.splitlines() if ln.startswith("| ")
                and not ln.startswith(("| Promise", "|---"))]
        rows = rows[:next((k for k, ln in enumerate(rows) if not re.match(r"\| [A-Z]\d", ln)),
                          len(rows))]
        self.assertTrue(rows)
        for ln in rows:
            cell = ln.split("|")[1]
            named = re.findall(r"[A-Z]\d+", cell)
            self.assertTrue(named, ln)
            self.assertLessEqual(set(named), ids, ln)
            self.assertTrue(ln.split("|")[2].strip(), ln)


def surface():
    """The functions and data shapes a script uses, as names: what B18 calls the contract."""
    out = {"steps": {}, "Build": {}, "script": sorted(script.__all__)}
    for name in sorted(steps.__all__):
        obj = getattr(steps, name)
        if dataclasses.is_dataclass(obj):
            out["steps"][name] = ["fields"] + [f.name for f in dataclasses.fields(obj)]
        elif inspect.isfunction(obj):
            out["steps"][name] = ["args"] + list(inspect.signature(obj).parameters)
        elif inspect.isclass(obj):
            out["steps"][name] = ["class"]
        else:
            out["steps"][name] = ["value", json.loads(json.dumps(obj, default=str))]
    for name, fn in sorted(vars(script.Build).items()):
        if inspect.isfunction(fn) and not name.startswith("_"):
            out["Build"][name] = list(inspect.signature(fn).parameters)[1:]
    return out


class TheSurface(unittest.TestCase):
    """SPEC B18: the functions and data shapes a script uses are part of the contract; changing
    one is a change to the contract. The names are written down in
    ``tests/data/contract-surface.json`` and a change to them shows here."""

    def test_the_functions_and_shapes_are_the_ones_written_down(self):
        with open(SURFACE, encoding="utf-8") as fh:
            want = json.load(fh)
        got = surface()
        for part in ("steps", "Build"):
            for name in sorted(set(want[part]) | set(got[part])):
                self.assertEqual(got[part].get(name), want[part].get(name),
                                 f"{part}.{name} changed: that is a change to SPEC.md's contract "
                                 "(B18); when it is meant, python tests/test_contract.py "
                                 "--write-surface")
        self.assertEqual(got["script"], want["script"])


if __name__ == "__main__":
    if "--write-surface" in sys.argv:
        with open(SURFACE, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(surface(), fh, indent=1, sort_keys=True)
            fh.write("\n")
        sys.exit(0)
    unittest.main()
