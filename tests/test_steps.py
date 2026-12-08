"""fkcore.steps: each build step is a function from named data to named data (docs/STEP-DATA.md).

A build driven by the step functions alone, with no ``flow.Ctx`` and no build script, lays what
``fk build`` lays from the same source; the steps print nothing, write nothing before
``write_layout`` and leave their arguments as they were; what is wrong with a design comes back as
rows, and only a misuse of a call raises."""
import contextlib
import io
import os
import shutil
import tempfile
import unittest

from fkcore import flow, fkp, steps
from fkcore import surface as surfacemod
from fkcore.catalog import Catalog

CAT = Catalog.load()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EX = os.path.join(ROOT, "agent", "docs", "examples")

#: the build the step functions are driven through below, as a script (what flow.run runs)
SCRIPT = """read_surface    nauvis
read_terrain    none
elaborate
size
place           --keep pinned
route           --hand inserter --store none
hands           minimize --hand 1 --bulk-hand 1
tier            minimize --allow yellow
cover robots
cover power     --pole medium-electric-pole
floorplan
report_checks
write_layout
"""


def game(example, plot):
    d = tempfile.mkdtemp(prefix="fksteps-")
    for f in os.listdir(EX):
        if f.endswith((".fk", ".json")):
            shutil.copy(os.path.join(EX, f), d)
    with open(os.path.join(d, "nauvis.surface"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(f"surface nauvis\nterrain none\nplace {example} = {example} plot 0,0 {plot}\n")
    with open(os.path.join(d, "nauvis.build.fkb"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(SCRIPT)
    return d


def tree(d):
    """Every file under ``d`` with its size and modification time."""
    out = {}
    for base, _dirs, files in os.walk(d):
        for f in files:
            p = os.path.join(base, f)
            st = os.stat(p)
            out[os.path.relpath(p, d)] = (st.st_size, st.st_mtime_ns)
    return out


def by_steps(d, write=True):
    """SCRIPT's build as calls of fkcore.steps. -> the result of every step, by name."""
    sf = surfacemod.load(os.path.join(d, "nauvis.surface"))
    mods = steps.modules_of(sf, d)
    got = {}
    got["elaborate"] = net = steps.elaborate(mods, CAT)
    got["size"] = sized = steps.size(net.flats, mods, CAT, surface=sf)
    flats = sized.flats
    got["place"] = placed = steps.place(flats, mods, CAT)
    layouts = dict(placed.layouts)
    got["route"] = {}
    for factory, lay in placed.layouts.items():
        r = steps.route(flats[factory], lay, CAT, hand="inserter", pinned_hand=True,
                        hand_size=(1, 1))
        got["route"][factory] = r
        layouts[factory] = r.layout
    got["hands"] = laid = steps.hands(layouts, flats, CAT, hand=1, bulk_hand=1,
                                      route_hand="inserter")
    got["tier"] = laid = steps.tier(laid.layouts, flats, CAT)
    got["cover_robots"] = laid = steps.cover_robots(laid.layouts, flats, CAT, surface=sf)
    got["cover_power"] = laid = steps.cover_power(laid.layouts, flats, CAT, surface=sf)
    got["floorplan"] = plan = steps.floorplan(sf, laid.layouts, flats, CAT)
    got["checks"] = steps.checks(plan.layouts, flats, CAT, composed=plan.composed, surface=sf)
    if write:
        got["write_layout"] = steps.write_layout(plan.layouts, mods, CAT, root=d, surface=sf,
                                                 surface_layout=plan.surface_layout)
    return got


class StepsAreFunctions(unittest.TestCase):
    """SPEC B7 and B8: every step is a function that takes documented data and returns
    documented data, and the build's command prints what the functions return."""

    def setUp(self):
        self.a = game("smelting", "26x26")
        self.b = game("smelting", "26x26")
        self.addCleanup(shutil.rmtree, self.a, True)
        self.addCleanup(shutil.rmtree, self.b, True)

    def test_the_step_functions_lay_what_the_build_lays(self):
        code, _ctx = flow.run(os.path.join(self.a, "nauvis.build.fkb"), cat=CAT,
                              echo=lambda _l: None)
        self.assertEqual(code, 0)
        by_steps(self.b)
        for name in ("smelting.fkp", "nauvis.fkp"):
            with open(os.path.join(self.a, name), encoding="utf-8") as fh:
                want = fh.read()
            with open(os.path.join(self.b, name), encoding="utf-8") as fh:
                self.assertEqual(fh.read(), want, name)

    def test_the_build_prints_what_the_functions_return(self):
        flow.run(os.path.join(self.a, "nauvis.build.fkb"), cat=CAT, echo=lambda _l: None)
        got = by_steps(self.b, write=False)
        for step in ("elaborate", "size", "place", "tier", "cover_robots", "cover_power",
                     "floorplan"):
            with open(os.path.join(self.a, "out", f"{step}.txt"), encoding="utf-8") as fh:
                text = fh.read().splitlines()
            lines = got[step].lines
            self.assertEqual(text[1:1 + len(lines)], lines, step)

    def test_no_step_prints_or_writes_before_write_layout(self):
        """SPEC B7: a step returns its data; nothing is printed and no file is a side channel
        (the route step is given no store and no callbacks here: docs/STEP-DATA.md, route)."""
        before = tree(self.b)
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            got = by_steps(self.b, write=False)
        self.assertEqual(out.getvalue() + err.getvalue(), "")
        self.assertEqual(tree(self.b), before)
        with contextlib.redirect_stdout(out):
            mods = steps.modules_of(surfacemod.load(os.path.join(self.b, "nauvis.surface")),
                                    self.b)
            w = steps.write_layout(got["floorplan"].layouts, mods, CAT, root=self.b)
        self.assertEqual(out.getvalue(), "")
        self.assertEqual([(os.path.basename(p), kind) for p, kind, _n in w.files],
                         [("smelting.fkp", "factory")])
        self.assertEqual(sorted(set(tree(self.b)) - set(before)), ["smelting.fkp"])

    def test_a_step_leaves_its_arguments_as_they_were(self):
        """SPEC B13: a step's result is a value; the layouts handed in are not changed, so a
        script can hold several candidates."""
        got = by_steps(self.b, write=False)
        routed = {f: r.layout for f, r in got["route"].items()}
        flats = got["size"].flats
        text = {f: fkp.dumps(lay) for f, lay in routed.items()}
        held = dict(routed)
        a = steps.hands(routed, flats, CAT, mode="maximize", route_hand="any")
        b = steps.cover_power(routed, flats, CAT)
        self.assertEqual(routed, held)                        # the dict
        self.assertEqual({f: fkp.dumps(lay) for f, lay in routed.items()}, text)   # its layouts
        self.assertIsNot(a.layouts, routed)
        self.assertNotEqual(fkp.dumps(b.layouts["smelting"]), text["smelting"])
        self.assertEqual(set(steps.STEPS) - set(got), {"asks", "write_layout"})


class FindingsAreData(unittest.TestCase):
    """SPEC B16: toolkit calls report design problems as data; a call raises only for a broken
    invariant or a misuse of the call."""

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fksteps-")
        self.addCleanup(shutil.rmtree, self.dir, True)

    def module(self, text, name="t"):
        path = os.path.join(self.dir, f"{name}.fk")
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        return [steps.Module(name, name, path)]

    def test_a_source_that_does_not_parse_is_a_finding(self):
        net = steps.elaborate(self.module("a = Chest<requester, item=iron-plate @(0, 0)\n"), CAT)
        self.assertEqual(net.failed, "t")
        self.assertEqual([c.code for c in net.checks], ["malformed"])
        self.assertEqual(net.flats, {})

    def test_a_missing_source_is_a_finding(self):
        net = steps.elaborate([steps.Module("t", "t", os.path.join(self.dir, "none.fk"))], CAT)
        self.assertEqual((net.failed, net.checks[0].code), ("t", "malformed"))

    def test_a_net_that_cannot_be_routed_is_a_row(self):
        """SPEC J2: a net that cannot be routed is reported with a reason, never raised."""
        # the consumer is walled in two chests deep: no belt and no hand reaches it
        ring = "".join(f"w{i} = Chest<storage> @({x}, {y})\n" for i, (x, y) in enumerate(
            (x, y) for x in range(8, 13) for y in range(8, 13) if (x, y) != (10, 10)))
        mods = self.module("src = Chest<requester, item=iron-plate, rate=1/s> @(0, 0)\n"
                           "dst = Chest<provider> @(10, 10)\n" + ring + "net a: src -> dst\n")
        net = steps.elaborate(mods, CAT)
        placed = steps.place(net.flats, mods, CAT)
        r = steps.route(net.flats["t"], placed.layouts["t"], CAT)
        self.assertEqual(list(r.failed), ["a"])
        self.assertTrue(r.failed["a"])
        found = steps.checks({"t": r.layout}, net.flats, CAT)
        self.assertIn("no-route", {c.code for c in found.checks})

    def test_a_misuse_raises_step_error(self):
        mods = self.module("src = Chest<requester, item=iron-plate, rate=1/s> @(0, 0)\n"
                           "dst = Chest<provider> @(6, 0)\nnet a: src -> dst\n")
        net = steps.elaborate(mods, CAT)
        lays = steps.place(net.flats, mods, CAT).layouts
        with self.assertRaises(steps.StepError):
            steps.hands(lays, net.flats, CAT, allow=["long-handed-inserter"])
        with self.assertRaises(steps.StepError):
            steps.tier(lays, net.flats, CAT, mode="fastest")
        with self.assertRaises(steps.StepError):
            steps.cover_power(lays, net.flats, CAT, pole="iron-chest")
        with self.assertRaises(steps.StepError):
            steps.cover_robots(lays, net.flats, CAT, trim="sometimes")
        self.assertIs(flow.FlowError, steps.StepError)


class AskTable(unittest.TestCase):
    """SPEC A3 (the table's shape only, for now): a figure for each end and a total for each
    net. The figures are the router's own of today (docs/STEP-DATA.md, asks)."""

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fksteps-")
        self.addCleanup(shutil.rmtree, self.dir, True)
        path = os.path.join(self.dir, "t.fk")
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("src = Chest<requester, item=iron-plate, rate=4/s> @(0, 0)\n"
                     "g1 = AsmRow<n=1, recipe=iron-gear-wheel> @(8, 0)\n"
                     "g2 = AsmRow<n=1, recipe=iron-gear-wheel> @(8, 8)\n"
                     "out = Chest<provider> @(18, 4)\n"
                     "net fe: src -> g1, g2\nnet g: g1, g2 -> out\n")
        self.mods = [steps.Module("t", "t", path)]
        self.flat = steps.elaborate(self.mods, CAT).flats["t"]

    def test_a_row_for_each_end_and_a_total_for_each_net(self):
        t = steps.asks(self.flat, CAT)
        ends = {(r.net, r.end, r.role) for r in t.rows}
        want = set()
        for name, net in self.flat.nets.items():
            want |= {(name, k, "driver") for k, _i in net.drivers}
            want |= {(name, k, "consumer") for k, _i in net.consumers}
        self.assertEqual(ends, want)
        self.assertEqual(len(t.rows), len(ends))
        self.assertEqual(set(t.nets), set(self.flat.nets))
        for name, tot in t.nets.items():
            put = [r.ask for r in t.of(name) if r.role == "driver" and r.ask is not None]
            take = [r.ask for r in t.of(name) if r.role == "consumer" and r.ask is not None]
            known = [sum(v) for v in (put, take) if v]
            self.assertEqual(tot.total, min(known) if known else None, name)
        self.assertTrue(t.end("fe", "src/c0", "driver").stated)
        self.assertIsNone(t.end("fe", "src", "driver"))
        take = [r for r in t.of("fe") if r.role == "consumer"]
        self.assertEqual(len(take), 2)
        self.assertFalse(any(r.stated for r in take))
        self.assertAlmostEqual(sum(r.ask for r in take), t.nets["fe"].demand)
        self.assertGreater(t.nets["fe"].demand, 0)

    def test_the_figures_are_the_ones_the_router_routes_with(self):
        lay = steps.place({"t": self.flat}, self.mods, CAT).layouts["t"]
        r = steps.route(self.flat, lay, CAT)
        need = r.sizing["need"]
        t = steps.asks(self.flat, CAT)
        got = {(x.net, x.end, "out" if x.role == "driver" else "in"): x.ask
               for x in t.rows if x.ask is not None}
        self.assertEqual(got, dict(need))
        self.assertTrue(need)


if __name__ == "__main__":
    unittest.main()
