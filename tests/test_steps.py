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

from fkcore import fkp, steps
from fkcore import fkb as fkbmod, script as scriptmod
from fkcore import surface as surfacemod
from fkcore.catalog import Catalog
from tests import plot_box

CAT = Catalog.load()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EX = os.path.join(ROOT, "agent", "docs", "examples")

#: the build the step functions are driven through below, as a script (what scriptmod.run_fkb runs)
SCRIPT = """unread          hand=fast-inserter pole=medium-electric-pole
read_surface    nauvis
read_terrain    none
elaborate
size
place           --keep pinned
route           --hand inserter --store none
hands           minimize --allow inserter,fast-inserter,bulk-inserter --hand 1 --bulk-hand 1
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
        fh.write(f"surface nauvis\nterrain none\nplace {example} = {example} origin 0,0 rot 0 box {plot_box(plot)}\n")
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
                                      allow=["inserter", "fast-inserter", "bulk-inserter"],
                                      route_hand="inserter")
    got["tier"] = laid = steps.tier(laid.layouts, flats, CAT, allow=["yellow"])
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
        code, _ctx = scriptmod.run_fkb(os.path.join(self.a, "nauvis.build.fkb"), cat=CAT,
                              echo=lambda _l: None, resume=False)
        self.assertEqual(code, 0)
        by_steps(self.b)
        for name in ("smelting.fkp", "nauvis.fkp"):
            with open(os.path.join(self.a, name), encoding="utf-8") as fh:
                want = fh.read()
            with open(os.path.join(self.b, name), encoding="utf-8") as fh:
                self.assertEqual(fh.read(), want, name)

    def test_the_build_prints_what_the_functions_return(self):
        scriptmod.run_fkb(os.path.join(self.a, "nauvis.build.fkb"), cat=CAT, echo=lambda _l: None, resume=False)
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
        a = steps.hands(routed, flats, CAT, mode="maximize", route_hand="any",
                        allow=["inserter", "fast-inserter", "bulk-inserter"])
        b = steps.cover_power(routed, flats, CAT)
        self.assertEqual(routed, held)                        # the dict
        self.assertEqual({f: fkp.dumps(lay) for f, lay in routed.items()}, text)   # its layouts
        self.assertIsNot(a.layouts, routed)
        self.assertNotEqual(fkp.dumps(b.layouts["smelting"]), text["smelting"])
        self.assertEqual(set(steps.STEPS) - set(got), {
            "judge", "asks", "write_layout", "read_surface", "read_terrain", "report_rates",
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
        self.assertIs(fkbmod.FkbError, steps.StepError)

    def test_a_burner_with_several_fuels_names_its_fuel(self):
        # a stone furnace burns any chemical fuel, so fuel= is required and the finding lists
        # them; a biochamber burns only nutrients, which is no choice
        net = steps.elaborate(self.module("s = SmelterRow<n=2, recipe=iron-plate> @(0, 0)\n"), CAT)
        said = [c.msg for c in net.checks if c.code == "malformed"]
        self.assertTrue(any("fuel= is required: the fuel its stone-furnace burns, from " in m
                            and ", coal, " in m and ", wood, " in m
                            and "(e.g. SmelterRow<..., fuel=coal>)" in m for m in said), said)
        net = steps.elaborate(self.module(
            "s = SmelterRow<n=2, recipe=iron-plate, fuel=wood> @(0, 0)\n"
            "b = Machine<entity=biochamber, recipe=nutrients-from-spoilage> @(0, 8)\n"), CAT)
        self.assertFalse([c for c in net.checks if c.code == "malformed"])
        self.assertIn("wood", net.flats["t"].machines["s/m0"].needs)
        self.assertIn("nutrients", net.flats["t"].machines["b/m0"].needs)


class _Asks(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fksteps-")
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.flat = self.read(
            "src = Chest<requester, item=iron-plate, rate=4/s> @(0, 0)\n"
            "g1 = AsmRow<n=1, recipe=iron-gear-wheel> @(8, 0)\n"
            "g2 = AsmRow<n=1, recipe=iron-gear-wheel> @(8, 8)\n"
            "out = Chest<provider> @(18, 4)\n"
            "net fe: src -> g1, g2\nnet g: g1, g2 -> out\n")

    def read(self, text, name="t"):
        path = os.path.join(self.dir, f"{name}.fk")
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        return steps.elaborate([steps.Module(name, name, path)], CAT).flats[name]

    def table(self, text):
        return steps.asks(self.read(text), CAT)

    def figures(self, t, net):
        return {(r.connection, r.role): (None if r.rate is None else round(r.rate, 6), r.basis)
                for r in t.of(net)}

    def shape(self, flat, t, where=""):
        ends = {(r.net, r.connection, r.role, r.item) for r in t.rows}
        want = set()
        for name, net in flat.nets.items():
            want |= {(name, k, "driver", i) for k, i in net.drivers}
            want |= {(name, k, "consumer", i) for k, i in net.consumers}
        self.assertEqual(ends, want, where)
        self.assertEqual(len(t.rows), len(ends), where)
        self.assertEqual(set(t.nets), set(flat.nets), where)
        for name, tot in t.nets.items():
            put = [r.rate for r in t.of(name) if r.role == "driver" and r.rate is not None]
            take = [r.rate for r in t.of(name) if r.role == "consumer" and r.rate is not None]
            known = [sum(v) for v in (put, take) if v]
            if known:
                self.assertAlmostEqual(tot.total, min(known), 8, (where, name))
            else:
                self.assertIsNone(tot.total, (where, name))
            # an end is owed a rate only with an end across the net that is
            self.assertEqual(bool(put), bool(take), (where, name))
        for r in t.rows:
            self.assertIn(r.basis, steps.ASK_BASES, where)
            # SPEC A6: a figure above zero for every end, or the end is intermittent
            self.assertEqual(r.rate is None, r.intermittent, (where, r))
            self.assertEqual(r.intermittent, r.basis in steps.ASK_IDLE, (where, r))
            if r.rate is not None:
                self.assertGreater(r.rate, 0, (where, r))
                self.assertLess(r.rate, 1e9, (where, r))
                if r.own is not None:
                    self.assertLessEqual(r.rate, r.own, (where, r))


class AskTable(_Asks):
    """SPEC A3, N1 (the table's shape, a row per end with its role, what it attaches to, its
    item, its ask and its lane; a figure for each end and a total for each net; the build's
    route and routed-rates steps read the stored table, so a script's edit to it reaches
    routing)."""

    def test_a_row_for_each_end_and_a_total_for_each_net(self):
        t = steps.asks(self.flat, CAT)
        self.shape(self.flat, t)
        src = t.connection("fe", "src/c0", "driver")
        self.assertTrue(src.stated)
        self.assertEqual((src.item, src.kind, src.lane), ("iron-plate", "holder", None))
        self.assertIs(t.connection("fe", "src", "driver"), src)      # by the instance: its one holder
        take = [r for r in t.of("fe") if r.role == "consumer"]
        self.assertEqual(len(take), 2)
        self.assertEqual({r.basis for r in take}, {"recipe"})
        self.assertAlmostEqual(sum(r.rate for r in take), t.nets["fe"].demand)
        self.assertEqual(steps.ASK_TOLERANCE, 0.99)
        # as a router's sizing reads it: an end's items summed, intermittent ends left out
        need = steps.need_of(t)
        self.assertEqual(need[("fe", "src/c0", "out")], src.rate)
        self.assertEqual(len(need), sum(1 for r in t.rows if r.rate is not None))

    def test_and_so_in_every_example(self):
        here = os.path.join(ROOT, "agent", "docs", "examples")
        seen = ports = owed = 0
        for f in sorted(os.listdir(here)):
            if not f.endswith(".fk"):
                continue
            net = steps.elaborate([steps.Module(f[:-3], f[:-3], os.path.join(here, f))], CAT)
            for flat in net.flats.values():
                t = steps.asks(flat, CAT)
                self.shape(flat, t, f)
                seen += len(t.rows)
                owed += sum(1 for r in t.rows if r.rate is not None)
                ports += sum(1 for r in t.rows if r.kind == "port")
                self.assertEqual({c.code for c in t.checks}
                                 - {"unrated-connection", "unrated-net", "unrated-port"}, set(), f)
        self.assertGreater(seen, 3000)
        self.assertGreater(owed, 2000)
        self.assertGreater(ports, 500)

    def test_a_build_works_it_before_it_routes_and_keeps_it(self):
        """SPEC A3: computed once, before routing, and stored."""
        d = game("smelting", "26x26")
        self.addCleanup(shutil.rmtree, d, True)
        fkb = os.path.join(d, "nauvis.build.fkb")
        with open(fkb, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(SCRIPT.replace("size\n", "size\nasks\n"))
        code, ctx = scriptmod.run_fkb(fkb, CAT, echo=lambda s: None, resume=False)
        self.assertEqual(code, 0)
        t = ctx.tables["smelting"]
        flat = ctx.flats["smelting"]
        self.shape(flat, t)
        self.assertEqual([(r.net, r.connection, r.rate) for r in t.rows],
                         [(r.net, r.connection, r.rate) for r in steps.asks(flat, CAT).rows])
        with open(os.path.join(d, "out", "asks.txt"), encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("smelting: ", text)
        self.assertIn(t.lines[1], text)
        # the same script as calls: b.asks() between size and place
        from fkcore import script
        with open(fkb, encoding="utf-8") as fh:
            self.assertIn("b.asks()", script.to_python(fh.read(), fkb))

    def test_the_router_builds_to_the_stored_table_and_a_scripts_edit_reaches_it(self):
        """SPEC A3: one ask table. The route step passes the build's stored table to the
        router, so a script that edits a row routes to the edited figure; the routed rates
        are read against the same table."""
        import dataclasses
        from unittest import mock
        from fkcore import routed as routedmod, script
        d = game("smelting", "26x26")
        self.addCleanup(shutil.rmtree, d, True)
        seen, read = [], []
        real_route, real_report = steps.route, routedmod.report

        def spy(*a, **kw):
            r = real_route(*a, **kw)
            seen.append((kw.get("asks"), r.sizing.get("need", {})))
            return r

        def spy_report(r_, factory, table, cat):
            read.append(table)
            return real_report(r_, factory, table, cat)
        with script.Build(d, cat=CAT, echo=lambda _l: None, force=steps.Force()) as b:
            b.unread(hand="fast-inserter", pole="medium-electric-pole")
            b.read_surface("nauvis")
            b.read_terrain()
            b.elaborate()
            b.size()
            tables = b.asks()
            t = tables["smelting"]
            k, row = next((k, r) for k, r in enumerate(t.rows)
                          if r.role == "consumer" and r.rate is not None and r.kind == "holder")
            t.rows[k] = dataclasses.replace(row, rate=round(row.rate * 3, 3), stated=True)
            b.place(keep="pinned")
            with mock.patch.object(steps, "route", side_effect=spy):
                b.route(hand="inserter", store="none", ug="yellow")
            with mock.patch.object(routedmod, "report", side_effect=spy_report):
                b.report_rates()
        self.assertTrue(seen)
        for given, need in seen:
            self.assertIs(given, t)
            self.assertAlmostEqual(need[(row.net, row.connection, "in")], round(row.rate * 3, 3))
        self.assertEqual(read, [t])


class AsksAtNominalSpeed(_Asks):
    """SPEC A2: asks are taken at nominal machine speed, times duty= where it is written."""

    def test_a_machine_whose_supply_is_short_or_missing_is_asked_as_if_it_ran(self):
        # the gear machine needs 2 plates/s and makes 1 gear/s; the chest brings a tenth of that
        t = self.table("src = Chest<requester, item=iron-plate, rate=0.2/s> @(0, 0)\n"
                       "g = AsmRow<n=1, recipe=iron-gear-wheel, machine=assembling-machine-2> "
                       "@(8, 0)\n"
                       "out = Chest<provider, rate=5/s> @(18, 4)\n"
                       "net fe: src -> g\nnet gw: g -> out\n")
        make = t.connection("gw", "g", "driver")
        # the gears' net is asked at what the machine makes at full speed, not at the tenth the
        # plates allow (the rate model's utilisation)
        self.assertEqual((make.basis, round(make.own, 6)), ("recipe", round(make.rate, 6)))
        self.assertAlmostEqual(make.rate / t.connection("fe", "g", "consumer").own, 0.5)
        self.assertAlmostEqual(t.connection("fe", "g", "consumer").rate, 0.2)     # P1: the supply
        self.assertAlmostEqual(t.nets["gw"].total, make.rate)

    def test_duty_scales_the_ask(self):
        text = ("src = Chest<requester, item=iron-plate, rate=9/s> @(0, 0)\n"
                "g = AsmRow<n=1, recipe=iron-gear-wheel%s> @(8, 0)\n"
                "out = Chest<provider> @(18, 4)\nnet fe: src -> g\nnet gw: g -> out\n")
        full, half = self.table(text % ""), self.table(text % ", duty=0.5")
        for net in ("fe", "gw"):
            role = "consumer" if net == "fe" else "driver"
            self.assertAlmostEqual(half.connection(net, "g", role).rate,
                                   full.connection(net, "g", role).rate / 2)


class RateOnAnyEnd(_Asks):
    """SPEC A5: a designer may write ``rate=`` on any end."""

    BASE = ("src = Chest<requester, item=iron-plate, rate=4/s> @(0, 0)\n"
            "g = AsmRow<n=2, recipe=iron-gear-wheel> @(8, 0)\n"
            "out = Chest<provider> @(18, 4)\n")

    def test_on_a_consumer_it_is_the_ends_figure(self):
        t = self.table(self.BASE + "net fe: src -> g rate=0.5/s\nnet gw: g -> out rate=30/min\n")
        for r in t.of("fe"):
            if r.role == "consumer":
                self.assertEqual((r.rate, r.own, r.basis, r.stated), (0.5, 0.5, "stated", True))
        self.assertEqual(t.nets["fe"].total, 1.0)
        out = t.connection("gw", "out", "consumer")
        self.assertEqual((out.rate, out.basis), (0.5, "stated"))
        self.assertEqual(t.nets["gw"].total, 0.5)
        # the drivers: each can be asked the whole need, there is no split between them
        self.assertEqual({r.rate for r in t.of("gw") if r.role == "driver"}, {0.5})

    def test_on_a_driver_it_is_what_the_end_supplies(self):
        t = self.table(self.BASE + "net fe: src rate=1/s -> g\nnet gw: g rate=0.25/s -> out\n")
        src = t.connection("fe", "src", "driver")
        self.assertEqual((src.rate, src.own, src.basis), (1.0, 1.0, "stated"))  # over the chest's
        self.assertEqual({r.rate for r in t.of("fe") if r.role == "consumer"}, {1.0})
        self.assertEqual(t.nets["gw"].total, 0.5)
        self.assertEqual(t.connection("gw", "out", "consumer").rate, 0.5)       # the sole chest: supply

    PORTS = ("module Cell box (0,0) (11,5) {\n"
             "  port i : in iron-plate @(0, 2, w)%s\n"
             "  port o : out iron-gear-wheel @(11, 2, e)%s\n"
             "  a = Assembler<recipe=iron-gear-wheel> @(5, 2)\n"
             "  net p: i -> a\n  net q: a -> o\n}\n"
             "src = Chest<requester, item=iron-plate, rate=4/s> @(0, 0)\n"
             "c = Cell<> @(6, 0)\n"
             "out = Chest<provider> @(24, 2)\n"
             "net fe: src -> c.i%s\nnet gw: c.o -> out\n")

    def test_on_a_port_it_is_what_crosses_the_boundary(self):
        t = self.table(self.PORTS % (" rate=0.6/s", " rate=0.2/s", ""))
        for net, end, role in (("fe", "c/i", "consumer"), ("c/p", "c/i", "driver"),
                               ("c/q", "c/o", "consumer"), ("gw", "c/o", "driver")):
            r = t.connection(net, end, role)
            self.assertEqual((r.kind, r.basis, r.stated, r.own),
                             ("port", "stated", True, 0.6 if end == "c/i" else 0.2), (net, end))
        self.assertEqual(t.nets["fe"].total, 0.6)
        self.assertEqual(t.nets["gw"].total, 0.2)
        self.assertEqual(t.connection("gw", "out", "consumer").rate, 0.2)
        # the figure on the end, in the net's line, is that end's alone: the port's two sides
        # may differ and nothing reconciles them
        t = self.table(self.PORTS % (" rate=0.6/s", "", " rate=0.3/s"))
        self.assertEqual(t.connection("fe", "c/i", "consumer").rate, 0.3)
        self.assertEqual(t.connection("c/p", "c/i", "driver").own, 0.6)
        self.assertEqual(t.checks, [])

    def test_a_port_with_no_rate_takes_its_figure_from_the_net(self):
        t = self.table(self.PORTS % ("", "", ""))
        need = t.connection("c/p", "c/a", "consumer")
        self.assertEqual(need.basis, "recipe")
        got = self.figures(t, "fe")
        # outside, the port needs what the machine behind it needs; inside, it brings that
        self.assertEqual(got[("c/i", "consumer")], (round(need.rate, 6), "net"))
        self.assertEqual(self.figures(t, "c/p")[("c/i", "driver")], (round(need.rate, 6), "net"))
        make = t.connection("c/q", "c/a", "driver").rate
        self.assertEqual(self.figures(t, "gw"),
                         {("c/o", "driver"): (round(make, 6), "net"),
                          ("out/c0", "consumer"): (round(make, 6), "net")})

    def test_the_words_are_checked_where_they_are_written(self):
        for line, want in (("net fe: src -> g rate=0/s", "above zero"),
                           ("net fe: src -> g rate=1/s intermittent", "write one of them"),
                           ("net fe: src rate=1/s intermittent -> g", "write one of them")):
            path = os.path.join(self.dir, "bad.fk")
            with open(path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(self.BASE + line + "\nnet gw: g -> out\n")
            net = steps.elaborate([steps.Module("bad", "bad", path)], CAT)
            self.assertIn(want, " ".join(str(c) for c in net.checks))


class EveryEndHasAFigure(_Asks):
    """SPEC A6: every end has a figure, written or derived by policy, unless the designer marks
    it ``intermittent``; SPEC A9: an unrated consumer that shares its net is reported and
    treated as intermittent."""

    BASE = ("src = Chest<requester, item=iron-plate, rate=4/s> @(0, 0)\n"
            "g = AsmRow<n=1, recipe=iron-gear-wheel> @(8, 0)\n"
            "a = Chest<provider> @(18, 0)\nb = Chest<provider> @(18, 6)\n"
            "c = Chest<provider, rate=0.25/s> @(18, 12)\nnet fe: src -> g\n")

    def test_an_intermittent_end_is_owed_connection_only(self):
        t = self.table(self.BASE + "net gw: g -> a intermittent, c\n")
        a = t.connection("gw", "a", "consumer")
        self.assertEqual((a.rate, a.intermittent, a.stated, a.basis),
                         (None, True, True, "intermittent"))
        # the other ends' figures are worked with it not drawing
        self.assertEqual(t.connection("gw", "c", "consumer").rate, 0.25)
        self.assertEqual(t.connection("gw", "g", "driver").rate, 0.25)
        self.assertEqual(t.nets["gw"].total, 0.25)
        self.assertEqual(t.checks, [])
        self.shape(self.read(self.BASE + "net gw: g -> a intermittent, c\n", "s"), t)

    #: a module with a port in and a port out (RateOnAnyEnd.PORTS); %s after each port's side
    PORTS = RateOnAnyEnd.PORTS

    def test_a_port_marked_intermittent_is_owed_joining_only(self):
        # SPEC A6: any connection may be marked, a port too (A5: the port has its own figure)
        text = self.PORTS % ("", " intermittent", "")
        t = self.table(text)
        for net, role in (("c/q", "consumer"), ("gw", "driver")):
            r = t.connection(net, "c/o", role)
            self.assertEqual((r.kind, r.rate, r.intermittent, r.stated, r.basis, r.why),
                             ("port", None, True, True, "intermittent", "written on the port"),
                             net)
        # the other ends are worked with it not drawing: nothing across either net is owed a
        # rate, so the machine's make and the chest's take are owed connection only too
        self.assertEqual(t.connection("c/q", "c/a", "driver").basis, "idle")
        self.assertEqual(t.connection("gw", "out", "consumer").basis, "idle")
        self.assertIsNone(t.nets["gw"].total)
        # the plates' side is as before
        self.assertEqual(t.connection("fe", "c/i", "consumer").basis, "net")
        self.assertEqual(t.checks, [])
        self.shape(self.read(text, "s"), t)

    def test_a_word_on_the_end_takes_the_ports_place(self):
        # SPEC A5, A6: the figure on the end in the net's line is that row's alone
        t = self.table(self.PORTS % (" intermittent", "", " rate=0.3/s"))
        self.assertEqual((t.connection("fe", "c/i", "consumer").rate,
                          t.connection("fe", "c/i", "consumer").basis), (0.3, "stated"))
        self.assertEqual(t.connection("c/p", "c/i", "driver").basis, "intermittent")

    def test_rate_and_intermittent_on_one_port_is_an_error(self):
        path = os.path.join(self.dir, "bad.fk")
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(self.PORTS % (" rate=1/s intermittent", "", ""))
        net = steps.elaborate([steps.Module("bad", "bad", path)], CAT)
        text = " ".join(str(c) for c in net.checks)
        self.assertIn("port i: rate= says what crosses the port", text)
        self.assertIn("write one of them", text)

    def test_the_judge_owes_an_intermittent_port_joining_only(self):
        # SPEC A6 through the judge: the port's rows are asked nothing and graded on nothing;
        # the net's other rows are owed their figures with it not drawing
        text = self.PORTS % (" intermittent", "", "")
        flat = self.read(text)
        mods = [steps.Module("t", "t", os.path.join(self.dir, "t.fk"))]
        lay = steps.place({"t": flat}, mods, CAT).layouts["t"]
        r = steps.route(flat, lay, CAT)
        table = steps.asks(flat, CAT)
        j = steps.judge(flat, r.layout, CAT, table, failed=dict(r.failed))
        rows = [x for x in j.rows if x.connection == "c/i"]
        self.assertEqual(len(rows), 2)
        for x in rows:
            self.assertEqual((x.asked, x.met), (None, None), x)
        self.assertEqual(j.nets["fe"].asked, None)

    def test_a_consumer_alone_on_its_net_is_owed_the_supply(self):
        # SPEC P1
        t = self.table(self.BASE + "net gw: g -> a\n")
        make = t.connection("gw", "g", "driver")
        self.assertEqual((t.connection("gw", "a", "consumer").rate, t.connection("gw", "a", "consumer").basis),
                         (make.rate, "net"))
        self.assertEqual(t.checks, [])

    def test_a_source_with_no_rate_supplies_the_need(self):
        # SPEC P1
        t = self.table("src = Chest<requester, item=iron-plate> @(0, 0)\n"
                       "g = AsmRow<n=2, recipe=iron-gear-wheel> @(8, 0)\n"
                       "out = Chest<provider> @(18, 4)\nnet fe: src -> g\nnet gw: g -> out\n")
        src = t.connection("fe", "src", "driver")
        self.assertEqual((src.basis, src.own), ("net", None))
        self.assertAlmostEqual(src.rate, sum(r.rate for r in t.of("fe") if r.role == "consumer"))

    def test_an_unrated_consumer_sharing_its_net_is_found_and_intermittent(self):
        # SPEC A9
        t = self.table(self.BASE + "net gw: g -> a, b, c\n")
        self.assertEqual({r.connection.split("/")[0]: (r.basis, r.intermittent)
                          for r in t.of("gw") if r.role == "consumer"},
                         {"a": ("unrated", True), "b": ("unrated", True), "c": ("stated", False)})
        self.assertEqual(sorted(c.code for c in t.checks), ["unrated-connection"] * 2)
        self.assertIn("write rate= or intermittent", t.checks[0].msg)
        self.assertEqual(t.nets["gw"].total, 0.25)

    def test_a_net_with_no_rate_on_either_side_is_found(self):
        t = self.table("src = Chest<requester, item=iron-plate> @(0, 0)\n"
                       "out = Chest<provider> @(18, 4)\nnet fe: src -> out\n")
        self.assertEqual([c.code for c in t.checks], ["unrated-net"])
        self.assertEqual({(r.basis, r.intermittent) for r in t.rows}, {("idle", True)})
        self.assertIsNone(t.nets["fe"].total)


class UnratedPortAloneAndInPlace(_Asks):
    """SPEC A8: an unrated port's figure has one derivation, P1 over both its nets, for its
    module judged alone and in place; where the two figures differ, a finding advises rate=."""

    RIB = ("module Rib box (0,0) (15,9) {\n"
           "  port iron : in iron-plate @w\n"
           "  port gear : out iron-gear-wheel @e\n"
           "  g = AsmRow<n=1, recipe=iron-gear-wheel> @(2, 1)\n"
           "  net fe: iron -> g\n"
           "  net g: g -> gear\n"
           "}\n"
           "feed = Chest<requester, item=iron-plate, rate=%s> @(0, 14)\n"
           "rib = Rib @(40, 10)\n"
           "box = Chest<provider> @(70, 10)\n"
           "net ore: feed -> rib.iron\n"
           "net out: rib.gear -> box\n")

    def test_a_port_whose_outer_net_is_the_smaller_is_found(self):
        t = self.table(self.RIB % "1/s")
        # in place the feed's 1/s caps the port; alone the gear machine's need, 2/s
        self.assertEqual(t.connection("rib/fe", "rib/iron", "driver").rate, 1.0)
        (c,) = [c for c in t.checks if c.code == "unrated-port"]
        self.assertEqual(c.where, "port rib/iron")
        self.assertIn("1/s in place", c.msg)
        self.assertIn("2/s with its module judged alone", c.msg)
        self.assertIn("write rate= on the port", c.msg)

    def test_no_finding_where_both_figures_agree_or_the_port_is_rated(self):
        t = self.table(self.RIB % "40/s")
        self.assertEqual([c for c in t.checks if c.code == "unrated-port"], [])
        t = self.table((self.RIB % "1/s").replace("in iron-plate @w", "in iron-plate @w rate=1/s"))
        self.assertEqual([c for c in t.checks if c.code == "unrated-port"], [])


class SplitAndRounding(_Asks):
    """SPEC A5: the words on the ends of a ``split`` net reach the nets it becomes; the table's
    figures are rounded at its edge."""

    def test_rate_and_intermittent_reach_a_split_nets_nets(self):
        flat = self.read(
            'q = Chest<requester, item="iron-plate,copper-plate", rate=9/s> @(5, 5)\n'
            "n = Assembler<recipe=iron-gear-wheel> @(5, 2)\n"
            "s = Assembler<recipe=copper-cable> @(5, 8)\n"
            "net all items iron-plate, copper-plate split: q rate=0.5/s -> n, s intermittent\n")
        self.assertEqual(sorted(flat.nets), ["all_copper_plate", "all_iron_plate"])
        t = steps.asks(flat, CAT)
        for net, item in (("all_iron_plate", "iron-plate"), ("all_copper_plate", "copper-plate")):
            self.assertEqual({k[2] for k in flat.nets[net].stated}, {item})
            self.assertEqual(list(flat.nets[net].stated.values()), [0.5])
        q = t.connection("all_iron_plate", "q", "driver")
        self.assertEqual((q.rate, q.basis), (0.5, "stated"))
        self.assertEqual({k[2] for k in flat.nets["all_copper_plate"].intermittent},
                         {"copper-plate"})
        self.assertEqual(flat.nets["all_iron_plate"].intermittent, set())
        w = t.connection("all_copper_plate", "s", "consumer")
        self.assertEqual((w.rate, w.basis), (None, "intermittent"))
        self.assertEqual(t.connection("all_iron_plate", "n", "consumer").rate, 0.5)
        self.assertEqual([c.code for c in t.checks], [])

    def test_figures_are_rounded_at_the_tables_edge(self):
        # thirds and sevenths through a conduit: the sums are float shares
        t = self.table(
            "src = Chest<requester, item=iron-plate> @(0, 0)\n"
            "g = AsmRow<n=3, recipe=iron-gear-wheel> @(8, 0)\n"
            "h = AsmRow<n=7, recipe=iron-gear-wheel, duty=0.3> @(8, 12)\n"
            "out = Chest<provider> @(30, 4)\nnet fe: src -> g, h\nnet gw: g, h -> out\n")
        figs = [v for r in t.rows for v in (r.rate, r.own) if v is not None]
        figs += [v for n in t.nets.values() for v in (n.supply, n.demand, n.total)
                 if v is not None]
        self.assertTrue(figs)
        self.assertEqual(figs, [round(v, steps.ASK_DIGITS) for v in figs])
        self.assertEqual(steps.need_of(t), {k: round(v, steps.ASK_DIGITS)
                                            for k, v in steps.need_of(t).items()})



class OneToleranceInOnePlace(unittest.TestCase):
    """SPEC A7 and C7: the ask, oracle and judge tolerances are held in fkcore.tolerances, and
    every comparison reads them from there."""

    def test_the_judges_read_the_one_ask_tolerance(self):
        from fkcore import flowcut, tolerances
        self.assertIs(steps.ASK_TOLERANCE, tolerances.ASK)
        self.assertIs(flowcut.SLACK, tolerances.ASK)

    def test_the_corpus_tool_reads_all_three(self):
        import sys
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "tools"))
        import corpus
        from fkcore import tolerances
        self.assertEqual((corpus.MET, corpus.ORACLE_TOL, corpus.JUDGE_TOL),
                         (tolerances.ASK, tolerances.ORACLE, tolerances.JUDGE))

    def test_the_other_tools_hold_no_tolerance_of_their_own(self):
        """SPEC A7 and C7: the tools that compare an ask or a measurement read the tolerances
        from fkcore/tolerances.py; none writes 0.99, 0.95 or 0.05 itself (float-noise epsilons
        such as 1e-9 are not tolerances). fuzz_bench, which runs other checkouts, reads the
        file by path."""
        import re
        import sys
        from fkcore import tolerances
        tools = os.path.join(ROOT, "tools")
        for name in ("corpus.py", "hourglass_oracle.py",
                     "oracle_pool_bench.py", "fuzz_bench.py"):
            with open(os.path.join(tools, name), encoding="utf-8") as fh:
                code = "\n".join(ln.split("#", 1)[0] for ln in fh.read().splitlines())
            self.assertEqual(re.findall(r"(?<![\w.])0\.(?:99|95|05)(?!\d)", code), [], name)
        sys.path.insert(0, tools)
        import fuzz_bench
        self.assertEqual(fuzz_bench.ASK, tolerances.ASK)


if __name__ == "__main__":
    unittest.main()
