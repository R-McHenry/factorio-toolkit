"""PLAN-FOOTPRINT wave 1: the footprint (fkcore.footprint): Frame's set operations, the file in
each of its forms, the expression language over a design and a terrain, the text picture, the
PNG, and the route step's --avoid / --within."""
import json
import os
import tempfile
import unittest

from fkcore import cells, centres, compose, expand, footprint as fpmod, lang, route
from fkcore import terrain as terrainmod
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate
from fkcore.frame import Frame

CAT = Catalog.load()


class FrameOpsTest(unittest.TestCase):
    def test_union_overlap_minus(self):
        a, b = Frame.from_box(0, 0, 3, 1), Frame.from_box(2, 1, 5, 2)
        self.assertEqual((a | b).area, 8 + 8 - 2)
        self.assertEqual((a & b).tiles(), {(2, 1), (3, 1)})
        self.assertEqual((a - b).area, 6)
        self.assertEqual(Frame.from_box(0, 0, 1, 0) | Frame.from_box(2, 0, 3, 0),
                         Frame.from_box(0, 0, 3, 0))           # touching runs merge

    def test_shrink_undoes_grow_on_a_solid_shape(self):
        f = Frame.from_box(0, 0, 4, 3)
        self.assertEqual(f.grow(2).shrink(2), f)
        self.assertEqual(f.shrink(1), Frame.from_box(1, 1, 3, 2))
        self.assertFalse(Frame.from_box(0, 0, 1, 8).shrink(1))

    def test_complement(self):
        f = Frame.from_tiles([(1, 1)])
        self.assertEqual(f.complement((0, 0, 2, 2)).area, 8)


class FileTest(unittest.TestCase):
    def test_round_trip_runs_and_art(self):
        f = Frame.from_polygon([(0, 0), (6, 0), (6, 4), (3, 6), (0, 4)])
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "x.fp.json")
            fpmod.save(f, p, name="x", surface="nauvis", made="box:0,0,0,0")
            g, data = fpmod.load(p)
            self.assertEqual(g, f)
            self.assertEqual(data["art"], f.rows_text())
            self.assertEqual(data["made"], "box:0,0,0,0")
            del data["runs"]                          # the art alone reads back the same
            self.assertEqual(fpmod.from_dict(data), f)

    def test_every_hand_written_form(self):
        self.assertEqual(fpmod.from_dict({"tiles": [[1, 2], [2, 2]]}).tiles(), {(1, 2), (2, 2)})
        self.assertEqual(fpmod.from_dict({"boxes": [[0, 0, 1, 0], [5, 0, 5, 0]]}).area, 3)
        self.assertEqual(fpmod.from_dict({"shape": [[0, 0], [3, 0], [3, 3], [0, 3]]}).area, 16)
        art = fpmod.from_dict({"at": [10, -3], "art": ["#.#", ".#."]})
        self.assertEqual(art.tiles(), {(10, -3), (12, -3), (11, -2)})
        with self.assertRaises(fpmod.FootprintError):
            fpmod.from_dict({"nothing": 1})
        with self.assertRaises(fpmod.FootprintError):
            fpmod.from_dict({"shape": [[0, 0], [4, 4], [4, 0], [0, 4]]})   # self-crossing


def _placed(key, name, x, y, net=None, plot="f"):
    """A composed entity at origin cell (x, y), facing north."""
    tiles = tuple(sorted(CAT.cells(name, (x, y), 0)))
    return compose.Placed(key, name, x, y, 0, {"net": net} if net else {}, plot, tiles)


def _sources(game=None):
    s = compose.Surface("nauvis")
    for p in (_placed("nauvis:f/smelt/m0", "stone-furnace", 1, 1),       # a 2x2 on 0..1, 0..1
              _placed("nauvis:f/smelt/m1", "stone-furnace", 3, 1),
              _placed("nauvis:f/~ore/b0", "transport-belt", 0, 3, net="ore"),
              _placed("nauvis:f/~ore/b1", "transport-belt", 1, 3, net="ore"),
              _placed("nauvis:f/~coal/b0", "transport-belt", 5, 3, net="coal"),
              _placed("nauvis:f/mall/a/m0", "beacon", 8, 8),                # a 3x3 on 7..9
              _placed("nauvis:f/~smelt/out/b0", "transport-belt", 5, 0, net="smelt/out")):
        s.entities[p.key] = p
    s.plots["f"] = type("P", (), {"box": lambda self: (0, 0, 11, 11)})()   # first, last cells
    t = terrainmod.from_dict({"fk_terrain": 2, "surface": "nauvis", "area": [0, 0, 11, 11],
                              "water": [[10, 0], [11, 0]], "other": [],
                              "resources": {"iron-ore": [[0, 10, 500], [1, 10, 500]]}})
    return fpmod.Sources(game, CAT, composed=s, terrain=t)


class ExpressionTest(unittest.TestCase):
    def test_atoms(self):
        src = _sources()
        self.assertEqual(fpmod.evaluate("net:ore", src).tiles(), {(0, 3), (1, 3)})
        self.assertEqual(fpmod.evaluate("net:f/ore", src).tiles(), {(0, 3), (1, 3)})
        self.assertEqual(fpmod.evaluate("net:*", src).area, 4)
        self.assertEqual(fpmod.evaluate("inst:smelt", src).area, 8 + 1)   # its own net's belt
        self.assertEqual(fpmod.evaluate("inst:mall", src).area, 9)      # any depth
        self.assertEqual(fpmod.evaluate("entity:beacon", src).area, 9)
        self.assertEqual(fpmod.evaluate("water", src).tiles(), {(10, 0), (11, 0)})
        self.assertEqual(fpmod.evaluate("ore:iron-ore", src).area, 2)
        self.assertEqual(fpmod.evaluate("plot:f", src).area, 144)
        self.assertEqual(fpmod.evaluate("tiles:1,1;2,2", src).area, 2)
        self.assertEqual(fpmod.evaluate("design", src).area, 8 + 4 + 9)

    def test_operators_left_to_right_and_grow(self):
        src = _sources()
        self.assertEqual(fpmod.evaluate("net:ore + net:coal", src).area, 3)
        self.assertEqual(fpmod.evaluate("box:0,0,3,3 - inst:smelt", src).area, 8)
        self.assertEqual(fpmod.evaluate("box:0,0,3,3 & net:*", src).tiles(), {(0, 3), (1, 3)})
        self.assertEqual(fpmod.evaluate("net:coal^1", src).area, 9)
        self.assertEqual(fpmod.evaluate("(net:coal + net:ore)^1 - net:*", src).area,
                         fpmod.evaluate("(net:coal + net:ore)^1", src).area - 3)
        self.assertEqual(fpmod.evaluate("net:smelt/*", src).tiles(), {(5, 0)})
        self.assertEqual(fpmod.evaluate("box:0,0,4,4^-1", src), Frame.from_box(1, 1, 3, 3))
        # a minus inside a name is a name, the operator stands alone
        self.assertEqual(fpmod.parse("ore:iron-ore - water"),
                         ("-", ("atom", "ore:iron-ore"), ("atom", "water")))

    def test_free_is_the_area_minus_design_and_blocked(self):
        src = _sources()
        src.area = (0, 0, 11, 11)
        self.assertEqual(fpmod.evaluate("free", src).area, 144 - 21 - 2)

    def test_errors_say_what(self):
        src = _sources()
        for bad in ("net:ore -", "( net:ore", "net:ore net:coal", "nope:x", "box:1,2"):
            with self.assertRaises(fpmod.FootprintError, msg=bad):
                fpmod.evaluate(bad, src)

    def test_a_saved_name_reads_its_file(self):
        with tempfile.TemporaryDirectory() as d:
            fpmod.save(Frame.from_box(0, 0, 2, 3), fpmod.path_for(d, "room"), name="room")
            src = _sources(d)
            self.assertEqual(fpmod.evaluate("room - net:ore", src).area, 12 - 2)


class PictureTest(unittest.TestCase):
    def test_text(self):
        f = Frame.from_box(0, 0, 2, 1)
        rows = fpmod.render_text([("x", f)], (0, 0, 3, 1), 1)
        self.assertEqual(rows[1:], ["0 ###.", "1 ###."])
        rows = fpmod.render_text([("x", f)], (0, 0, 3, 1), 2)
        self.assertEqual(rows[1:], ["0 #+"])
        two = fpmod.render_text([("a", f), ("b", Frame.from_box(2, 0, 3, 0))], (0, 0, 3, 1), 1)
        self.assertEqual(two[1:], ["0 11*2", "1 111."])

    def test_png(self):
        with tempfile.TemporaryDirectory() as d:
            path, px = fpmod.render_png(os.path.join(d, "a.png"),
                                        [("a", Frame.from_box(0, 0, 2, 2))], (0, 0, 9, 9),
                                        design=Frame.from_box(5, 5, 5, 5), title="t")
            with open(path, "rb") as fh:
                self.assertEqual(fh.read(8), b"\x89PNG\r\n\x1a\n")
            self.assertEqual(px, 16)


BASE = """
ore   = MinerRow<n=2, resource=iron-ore>  @(16, 6, rot 2)
coal  = MinerRow<n=1, resource=coal>      @(26, 3, rot 2)
smelt = SmelterRow<n=2, recipe=iron-plate, fuel=coal> @(6, 12)
pipes = AsmRow<n=1, recipe=pipe>           @(6, 24)
net ore_: ore -> smelt
net fuel: coal -> smelt
net plate: smelt -> pipes
"""


def _build():
    """The netlist and its layout as the router takes it (game centres: ``centres.enter``)."""
    f = lang.parse(BASE, "t.fk")
    flat = elaborate(f, dict(f.modules), CAT, "t")
    lay, _notes = expand.expand_factory(flat, CAT)
    return flat, centres.enter(lay, CAT)


def _tiles(r, net):
    out = set()
    for k, e in r.layout.entities.items():
        if k.startswith(f"~{net}/"):
            out |= set(CAT.tiles(e.name, e.x, e.y, e.dir or 0))
    return out


class RouteRegionTest(unittest.TestCase):
    def test_avoid_moves_a_route_off_the_tiles(self):
        flat, lay = _build()
        plain = route.route_layout(flat, lay, CAT)
        self.assertEqual(plain.failed, {})
        was = _tiles(plain, "plate")
        ends = {tuple(t) for t in route.jobs(flat, lay, CAT)["plate"].ends()}
        keep_off = Frame.from_tiles(was - ends)
        flat, lay = _build()
        r = route.route_layout(flat, lay, CAT,
                               regions=centres.regions_in([("avoid", keep_off, "test", ("plate",))]))
        self.assertEqual(r.failed, {}, r.lines)
        self.assertFalse(_tiles(r, "plate") & set(keep_off), "a plate carrier on an avoided tile")
        self.assertEqual(_tiles(r, "ore_"), _tiles(plain, "ore_"))     # --for: plate only

    def test_within_keeps_a_route_inside(self):
        flat, lay = _build()
        plain = route.route_layout(flat, lay, CAT)
        room = Frame.from_tiles(_tiles(plain, "plate")).grow(1)
        flat, lay = _build()
        r = route.route_layout(flat, lay, CAT, regions=centres.regions_in([("within", room, "test", ("plate",))]))
        self.assertEqual(r.failed, {}, r.lines)
        ends = Frame.from_tiles(tuple(t) for t in
                                route.jobs(flat, lay, CAT)["plate"].ends()).grow(2)
        self.assertLessEqual(_tiles(r, "plate"), set(room | ends))

    def test_within_far_away_leaves_only_the_room_beside_the_ends(self):
        # plate's ends are 6 tiles apart: grown by 2 they leave a 1-tile gap a tunnel jumps
        flat, lay = _build()
        far = Frame.from_box(60, 60, 61, 61)
        r = route.route_layout(flat, lay, CAT, regions=centres.regions_in([("within", far, "test", ("plate",))]))
        ends = Frame.from_tiles(tuple(t) for t in
                                route.jobs(flat, lay, CAT)["plate"].ends()).grow(2)
        self.assertLessEqual(_tiles(r, "plate"), set(ends))
        self.assertNotIn("ore_", r.failed)
        # a belt net with ends far apart and no room between them fails
        r = route.route_layout(*_build(), CAT, regions=centres.regions_in([("within", far, "test", ("ore_",))]))
        self.assertIn("ore_", r.failed)

    def test_region_ground_never_blocks_a_nets_ends(self):
        flat, lay = _build()
        js = route.jobs(flat, lay, CAT)
        ends = {tuple(t) for t in js["plate"].ends()}
        everything = Frame.from_box(-20, -20, 79, 79)
        of = route._region_ground(flat, js, centres.regions_in([("avoid", everything, "t", ())]))
        self.assertFalse(of("plate") & ends)
        self.assertTrue(of("fuel"))


CELLS = """
module Gears box (0,0) (19,9) {
  c = Chest<requester, item=iron-plate, rate=1> @(1, 1)
  a = Assembler<recipe=iron-gear-wheel> @(9, 2)
  b = Chest<provider> @(18, 5)
  net fe: c -> a
  net g: a -> b
}
ga = Gears @(0, 0)
gb = Gears @(0, 12)
"""

PIPES = """
gas  = InfinityPipe<fluid=petroleum-gas, rate=30/s> @(1, 1)
plas = ChemPlant<recipe=plastic-bar> @(10, 4)
cq   = Chest<requester, item=coal, request=20> @(6, 4)
pbx  = Chest<storage> @(13, 4)
net gas_: gas -> plas
net c: cq -> plas
net p: plas -> pbx
"""


def _laid(text):
    f = lang.parse(text, "t.fk")
    flat = elaborate(f, dict(f.modules), CAT, "t")
    return flat, centres.enter(expand.expand_factory(flat, CAT)[0], CAT)


class Wave2RegionTest(unittest.TestCase):
    """PLAN-FOOTPRINT wave 2: nets inside sealed modules (their unit keys on the region), fluid
    nets, and the negotiation are given the regions too."""

    def test_a_sealed_units_net_keeps_off_and_its_key_holds_the_region(self):
        plain = route.route_layout(*_laid(CELLS), CAT)
        self.assertEqual(plain.failed, {})
        self.assertEqual(plain.compiled["ga"]["key"], plain.compiled["gb"]["key"])   # twins
        flat, lay = _laid(CELLS)
        ends = {tuple(t) for t in route.jobs(flat, lay, CAT)["ga/g"].ends()}
        off = Frame.from_tiles(_tiles(plain, "ga/g") - ends)
        r = route.route_layout(flat, lay, CAT, regions=[("avoid", off, "t", ("ga/g",))])
        self.assertEqual(r.failed, {}, r.lines)
        self.assertFalse(_tiles(r, "ga/g") & set(off))
        # ga keys on its region now: no longer gb's twin, and a store entry made without the
        # region is never taken for it
        self.assertNotEqual(r.compiled["ga"]["key"], r.compiled["gb"]["key"])
        self.assertEqual(r.compiled["gb"]["key"], plain.compiled["gb"]["key"])
        self.assertEqual(route._region_part(lambda n, ends=None: frozenset(), ["ga/g"],
                                            (0, 0, 20, 10, ()), 0), [])

    def test_a_fluid_net_keeps_off(self):
        plain = route.route_layout(*_laid(PIPES), CAT)
        self.assertEqual(plain.failed, {}, plain.lines)
        was = _tiles(plain, "gas_")
        self.assertTrue(was)
        mid = sorted(was)[len(was) // 2]
        off = Frame.from_tiles([mid]).grow(1)
        r = route.route_layout(*_laid(PIPES), CAT, regions=[("avoid", off, "t", ("gas_",))])
        self.assertEqual(r.failed, {}, r.lines)
        self.assertFalse(_tiles(r, "gas_") & set(off))
        self.assertNotEqual(_tiles(r, "gas_"), was)

    def test_negotiate_keeps_off_too(self):
        flat, lay = _build()
        plain = route.route_layout(flat, lay, CAT)
        ends = {tuple(t) for t in route.jobs(flat, lay, CAT)["plate"].ends()}
        off = Frame.from_tiles(_tiles(plain, "plate") - ends)
        from fkcore import unitroute
        real, seen = unitroute.negotiate, []

        def spy(state, order, *a, **kw):
            seen.extend(order)
            return real(state, order, *a, **kw)
        unitroute.negotiate = spy
        try:
            r = route.route_layout(*_build(), CAT, regions=[("avoid", off, "t", ("plate",))])
        finally:
            unitroute.negotiate = real
        self.assertIn("plate", seen)                  # every build negotiates (5.0, W8)
        self.assertNotIn("plate", r.failed, r.lines)
        self.assertFalse(_tiles(r, "plate") & set(off))


class LayoutRegionTest(unittest.TestCase):
    """PLAN-FOOTPRINT wave 2: ``fk layout --avoid / --within`` on mall.fk with its hints
    stripped (test_layout's): no instance placed on the kept-out tiles."""

    def _covered(self, path):
        from fkcore import layout as layoutmod
        from fkcore.elaborate import elaborate_file
        built = layoutmod.build_spec(elaborate_file(path, CAT), CAT, plot=(0, 0, 33, 43))
        out = set()
        for si in built.spec.insts:
            if si.at is not None:
                x, y, rot = si.at
                out |= {(x + dx, y + dy) for dx, dy in si.shapes[int(rot) % 4][0]}
        return out

    def _mall(self):
        import shutil
        from tests.test_layout import stripped_mall
        d = tempfile.mkdtemp(prefix="fkfp-layout-")
        self.addCleanup(shutil.rmtree, d, True)
        return stripped_mall(d)

    def test_avoid_and_within_keep_the_instances_off(self):
        from fkcore import layout as layoutmod
        from fkcore.elaborate import elaborate_file
        for kw in ({"avoid": "box:0,0,33,13"}, {"within": "box:0,14,33,43"}):
            path = self._mall()
            lines, code = layoutmod.layout_file(path, elaborate_file(path, CAT), CAT, write=True,
                                                plot=(0, 0, 33, 43), sweeps=6, **kw)
            self.assertEqual(code, 0, lines)
            mode = next(iter(kw))
            self.assertTrue(any(f"--{mode} box:" in ln and "34 x" not in ln for ln in lines), lines)
            got = self._covered(path)
            self.assertTrue(got)
            self.assertFalse({t for t in got if t[1] < 14}, (kw, lines))

    def test_within_at_the_top_level_needs_a_plot(self):
        from fkcore import layout as layoutmod
        from fkcore.elaborate import elaborate_file
        path = self._mall()
        with self.assertRaises(ValueError):
            layoutmod.footprint_ground(path, elaborate_file(path, CAT), CAT, within="box:0,0,8,8")
        tiles, lines = layoutmod.footprint_ground(path, elaborate_file(path, CAT), CAT,
                                                  avoid="box:0,0,2,1")
        self.assertEqual(tiles, Frame.from_box(0, 0, 2, 1).tiles())
        self.assertIn("6 tiles", lines[-1])


class SourceRegionTest(unittest.TestCase):
    """PLAN-FOOTPRINT wave 2: footprints written in the source, on a copy of redgreen (whose gear
    route runs along y=31 from x=15 to 40, pinned from the committed main.fkp): a surface file's
    ``keep-out`` line and ``claim`` box, the factory file's top-level ``keep-out "EXPR"``, and a
    net line's ``avoid "EXPR"`` each move the pinned gear route off the box."""
    BOX = (24, 29, 31, 33)                       # its first and last cells

    def _game(self, surface_more="", fk_edit=None):
        import shutil
        d = tempfile.mkdtemp(prefix="fkfp-src-")
        self.addCleanup(shutil.rmtree, d, True)
        shutil.copytree(os.path.join(os.path.dirname(__file__), "..", "games", "redgreen"), d,
                        dirs_exist_ok=True)
        if surface_more:
            with open(os.path.join(d, "nauvis.surface"), "a", encoding="utf-8") as fh:
                fh.write("\n" + surface_more + "\n")
        if fk_edit:
            p = os.path.join(d, "main.fk")
            with open(p, encoding="utf-8") as fh:
                text = fh.read()
            with open(p, "w", encoding="utf-8", newline="") as fh:
                fh.write(fk_edit(text))
        return d

    def _gear(self, d):
        from fkcore import buildrun
        ran = buildrun.run(os.path.join(d, "nauvis.build.py"), d, until="route",
                           echo=lambda _l: None, resume=False)
        self.assertEqual(ran.code, 0, ran.error)
        lay = ran.load("route").layouts["main"]
        tiles = {t for e in lay.entities.values() if e.owner == "~gear"
                 for t in lay.cells(CAT, e)}
        with open(os.path.join(d, "out", "route.txt"), encoding="utf-8") as fh:
            text = fh.read()
        return tiles, text

    def _off(self, tiles):
        return {t for t in tiles if cells.in_box(self.BOX, t)}

    def test_plain_gear_crosses_the_box(self):
        tiles, _text = self._gear(self._game())
        self.assertTrue(self._off(tiles))

    def test_surface_keep_out_line(self):
        tiles, text = self._gear(self._game("keep-out box:24,29,31,33"))
        self.assertTrue(tiles)
        self.assertFalse(self._off(tiles), text)
        self.assertIn("keep-out box:24,29,31,33 (surface file:", text)
        self.assertIn("stale     gear: routed again: its route stands on", text)

    def test_surface_claim_box(self):
        tiles, text = self._gear(self._game('claim road box 24,29 31,33 "a road"'))
        self.assertFalse(self._off(tiles), text)
        self.assertIn("claim road (24,29 31,33): kept clear (a road)", text)

    def test_fk_top_level_keep_out(self):
        d = self._game(fk_edit=lambda s: s + '\nkeep-out "box:24,29,31,33"\n')
        tiles, text = self._gear(d)
        self.assertFalse(self._off(tiles), text)
        self.assertIn("(main.fk:", text)
        # the next build keeps the new route: its ends are never counted as kept-out tiles
        again, text2 = self._gear(d)
        self.assertEqual(again, tiles)
        self.assertIn("kept      gear: its carriers are already laid (pinned)", text2)
        self.assertNotIn("stale     gear", text2)

    def test_net_line_avoid(self):
        import re
        tiles, text = self._gear(self._game(fk_edit=lambda s: re.sub(
            r"(net gear:[^\n]*)", r'\1 avoid "box:24,29,31,33"', s)))
        self.assertFalse(self._off(tiles), text)
        self.assertIn("net gear avoid box:24,29,31,33", text)

    def test_keep_out_in_a_module_and_live_are_refused(self):
        with self.assertRaises(lang.FkSyntaxError):
            lang.parse('module M box (0,0) (3,3) {\n  keep-out "water"\n}\n', "t.fk")
        from fkcore import buildrun
        d = self._game("keep-out live")
        ran = buildrun.run(os.path.join(d, "nauvis.build.py"), d, until="route",
                           echo=lambda _l: None, resume=False)
        self.assertEqual(ran.code, 2, ran.error)              # a StepError: refused
        self.assertIn("live", ran.error)


class LookFootprintTest(unittest.TestCase):
    """PLAN-FOOTPRINT wave 2: ``fk look --fp EXPR`` draws a footprint as a layer of its own (~ on
    free ground, @ over what stands), and ``--layers frames`` / ``terrain`` are footprints."""

    def _look(self, *args):
        import subprocess
        import sys
        game = os.path.join(os.path.dirname(__file__), "..", "games", "redgreen")
        root = os.path.join(os.path.dirname(__file__), "..")
        p = subprocess.run([sys.executable, "-m", "fkcore", "look", game, *args], cwd=root,
                           capture_output=True, text=True, timeout=120)
        return p.returncode, p.stdout, p.stderr

    def test_fp_layer_text(self):
        code, out, err = self._look("--area", "10,26,45,35", "--fp", "box:20,29,39,32")
        self.assertEqual(code, 0, err)
        rows = out.split("fp box:20,29,39,32: design, x 10..45, y 26..35\n", 1)[1].splitlines()
        self.assertEqual(rows[3], "   29 ...v.v....@~~~~~~@@@@@@~~~~~~~..v<<<")   # y 29: x 20..39
        self.assertIn("fp box:20,29,39,32: 80 tiles, 80 of this look's cells; ~ on free ground, "
                      "@ over what stands", out)

    def test_frames_layer_and_refusals(self):
        code, out, err = self._look("--area", "0,0,79,59", "--zoom", "4", "--layers", "frames")
        self.assertEqual(code, 0, err)
        self.assertIn("fp frame:*:", out)
        code, _out, err = self._look("--fp", "live")
        self.assertNotEqual(code, 0)
        self.assertIn("draws no live footprint", err)


if __name__ == "__main__":
    unittest.main()
