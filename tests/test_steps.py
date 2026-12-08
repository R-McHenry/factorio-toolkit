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
    got["place"] = placed = steps.place(sized.flats, mods, CAT)
    flats = placed.flats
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
        flats = got["place"].flats
        text = {f: fkp.dumps(lay) for f, lay in routed.items()}
        held = dict(routed)
        a = steps.hands(routed, flats, CAT, mode="maximize", route_hand="any")
        b = steps.cover_power(routed, flats, CAT)
        self.assertEqual(routed, held)                        # the dict
        self.assertEqual({f: fkp.dumps(lay) for f, lay in routed.items()}, text)   # its layouts
        self.assertIsNot(a.layouts, routed)
        self.assertNotEqual(fkp.dumps(b.layouts["smelting"]), text["smelting"])
        self.assertEqual(set(steps.STEPS) - set(got), {
            "asks", "write_layout", "read_surface", "read_terrain", "report_rates",
            "report_bom"})


class CandidatesAreValues(unittest.TestCase):
    """SPEC B13: a step's result is a value a script may hold several of."""

    def setUp(self):
        self.d = game("smelting", "26x26")
        self.addCleanup(shutil.rmtree, self.d, True)
        sf = surfacemod.load(os.path.join(self.d, "nauvis.surface"))
        self.mods = steps.modules_of(sf, self.d)
        self.net = steps.elaborate(self.mods, CAT)

    def test_two_routes_of_the_same_inputs_are_equal_and_leave_them_as_they_were(self):
        placed = steps.place(self.net.flats, self.mods, CAT)
        flat, lay = placed.flats["smelting"], placed.layouts["smelting"]
        text = fkp.dumps(lay)
        tiles, nets = dict(flat.port_tiles), {n: (list(x.drivers), list(x.consumers))
                                              for n, x in flat.nets.items()}
        a = steps.route(flat, lay, CAT, hand="inserter", pinned_hand=True, hand_size=(1, 1))
        b = steps.route(flat, lay, CAT, hand="inserter", pinned_hand=True, hand_size=(1, 1))
        self.assertTrue(a.routed)
        self.assertEqual(fkp.dumps(a.layout), fkp.dumps(b.layout))
        self.assertEqual((a.routed, a.failed, a.kept), (b.routed, b.failed, b.kept))
        self.assertIsNot(a.layout, lay)
        self.assertEqual(fkp.dumps(lay), text)                         # the layout given
        self.assertEqual(dict(flat.port_tiles), tiles)                 # the netlist given
        self.assertEqual({n: (list(x.drivers), list(x.consumers))
                          for n, x in flat.nets.items()}, nets)

    def test_a_placement_has_port_tables_of_its_own(self):
        given = self.net.flats["smelting"]
        tiles, recs = dict(given.port_tiles), dict(given.port_records)
        a = steps.place(self.net.flats, self.mods, CAT)
        b = steps.place(self.net.flats, self.mods, CAT)
        self.assertIsNot(a.flats["smelting"], given)
        self.assertIsNot(a.flats["smelting"].port_tiles, b.flats["smelting"].port_tiles)
        self.assertEqual((dict(given.port_tiles), dict(given.port_records)), (tiles, recs))
        self.assertEqual(fkp.dumps(a.layouts["smelting"]), fkp.dumps(b.layouts["smelting"]))


class ReadsAndReportsAreSteps(unittest.TestCase):
    """SPEC B8: each step is a function; the surface, the terrain, the rates and the bill too."""

    def setUp(self):
        self.d = game("smelting", "26x26")
        self.addCleanup(shutil.rmtree, self.d, True)

    def test_they_return_their_data(self):
        sf = steps.read_surface(self.d, "nauvis")
        self.assertEqual([m.factory for m in sf.modules], ["smelting"])
        self.assertEqual((sf.surface.name, sf.previous), ("nauvis", {}))
        self.assertTrue(sf.lines[0].startswith("surface nauvis:"))
        paper = steps.read_terrain(self.d, "none")
        self.assertEqual((paper.terrain, paper.blocked, paper.checks), (None, set(), []))
        gone = steps.read_terrain(self.d, "map")
        self.assertEqual([c.code for c in gone.checks], ["no-terrain"])
        net = steps.elaborate(sf.modules, CAT)
        rates_ = steps.report_rates(net.flats, CAT, surface=sf.surface)
        self.assertEqual(set(rates_.models), {"smelting"})
        self.assertEqual((rates_.routed, rates_.routed_made), ({}, None))
        self.assertGreater(rates_.made["iron-plate"], 0)
        placed = steps.place(net.flats, sf.modules, CAT)
        with self.assertRaises(steps.StepError):                # routed rates need the hands
            steps.report_rates(placed.flats, CAT, layouts=placed.layouts)
        laid = steps.report_rates(placed.flats, CAT, layouts=placed.layouts,
                                  force=steps.Force(2, 4, note="hands 2 and 4"))
        self.assertEqual(set(laid.routed), {"smelting"})
        self.assertEqual(laid.lines[-1], "hands 2 and 4")
        bom = steps.report_bom(placed.layouts, placed.flats, CAT)
        self.assertEqual(sum(bom.need.values()), len(placed.layouts["smelting"].entities))
        short = steps.report_bom(placed.layouts, placed.flats, CAT, stock={}, stock_name="x")
        self.assertEqual({c.code for c in short.checks}, {"short-stock"})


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
        ends = {(r.net, r.end, r.role, r.item) for r in t.rows}
        want = set()
        for name, net in self.flat.nets.items():
            want |= {(name, k, "driver", i) for k, i in net.drivers}
            want |= {(name, k, "consumer", i) for k, i in net.consumers}
        self.assertEqual(ends, want)
        self.assertEqual(len(t.rows), len(ends))
        self.assertEqual(set(t.nets), set(self.flat.nets))
        for name, tot in t.nets.items():
            put = [r.rate for r in t.of(name) if r.role == "driver" and r.rate is not None]
            take = [r.rate for r in t.of(name) if r.role == "consumer" and r.rate is not None]
            known = [sum(v) for v in (put, take) if v]
            self.assertEqual(tot.total, min(known) if known else None, name)
        for r in t.rows:
            self.assertIn(r.basis, steps.ASK_BASES)
            self.assertEqual(r.rate is None, r.basis == "none", r)
            self.assertEqual(r.stated, r.basis == "stated", r)
            self.assertFalse(r.intermittent)
        src = t.end("fe", "src/c0", "driver")
        self.assertTrue(src.stated)
        self.assertEqual((src.item, src.kind, src.lane), ("iron-plate", "holder", None))
        self.assertIs(t.end("fe", "src", "driver"), src)      # by the instance: its one holder
        take = [r for r in t.of("fe") if r.role == "consumer"]
        self.assertEqual(len(take), 2)
        self.assertEqual({r.basis for r in take}, {"recipe"})
        self.assertAlmostEqual(sum(r.rate for r in take), t.nets["fe"].demand)
        self.assertGreater(t.nets["fe"].demand, 0)
        self.assertEqual(t.end("g", "out", "consumer").basis, "sole")
        self.assertEqual(steps.ASK_TOLERANCE, 0.99)

    def test_an_unrated_consumer_sharing_its_net_is_marked_and_found(self):
        path = os.path.join(self.dir, "u.fk")
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("src = Chest<requester, item=iron-plate, rate=4/s> @(0, 0)\n"
                     "g1 = AsmRow<n=2, recipe=iron-gear-wheel> @(8, 0)\n"
                     "a = Chest<provider> @(18, 0)\nb = Chest<provider> @(18, 6)\n"
                     "c = Chest<provider, rate=0.5/s> @(18, 12)\n"
                     "net fe: src -> g1\nnet g: g1 -> a, b, c\n")
        flat = steps.elaborate([steps.Module("u", "u", path)], CAT).flats["u"]
        t = steps.asks(flat, CAT)
        self.assertEqual({r.end.split("/")[0]: r.basis for r in t.of("g") if r.role == "consumer"},
                         {"a": "share", "b": "share", "c": "stated"})
        self.assertEqual(sorted(c.code for c in t.checks), ["unrated-end"] * 2)
        self.assertIn("write rate= or intermittent", t.checks[0].msg)

    def test_the_figures_are_the_ones_the_router_routes_with(self):
        lay = steps.place({"t": self.flat}, self.mods, CAT).layouts["t"]
        r = steps.route(self.flat, lay, CAT)
        need = r.sizing["need"]
        self.assertTrue(need)
        self.assertEqual(_summed(steps.asks(self.flat, CAT)), _rounded(need))

    def test_and_so_in_every_example(self):
        # SPEC A3: the router's sizing (route._sizing) is this table, an end's items summed
        # (steps.need_of), and ports are rows
        from fkcore import route
        here = os.path.join(ROOT, "agent", "docs", "examples")
        seen = ports = 0
        for f in sorted(os.listdir(here)):
            if not f.endswith(".fk"):
                continue
            net = steps.elaborate([steps.Module(f[:-3], f[:-3], os.path.join(here, f))], CAT)
            for flat in net.flats.values():
                need, _hand = route._sizing(flat, CAT, ctx=route.RouteCtx())
                t = steps.asks(flat, CAT)
                self.assertEqual(steps.need_of(t), need, f)
                self.assertEqual(_summed(t), _rounded(need), f)
                seen += len(t.rows)
                ports += sum(1 for r in t.rows if r.kind == "port")
                self.assertEqual({r.end for r in t.rows if r.kind == "port"},
                                 {k for n in flat.nets.values()
                                  for k, _i in n.drivers + n.consumers if k in flat.ports}, f)
        self.assertGreater(seen, 200)
        self.assertGreater(ports, 0)


def _rounded(need):
    return {k: round(v, 9) for k, v in need.items()}


def _summed(table):
    got = {}
    for x in table.rows:
        if x.rate is not None:
            k = (x.net, x.end, "out" if x.role == "driver" else "in")
            got[k] = got.get(k, 0.0) + x.rate
    return _rounded(got)


if __name__ == "__main__":
    unittest.main()
