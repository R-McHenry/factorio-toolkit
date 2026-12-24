"""Rail ports, train nets, the track laid for them, its signals, and the judge of them (SPEC part 21, RL1-RL14)."""
import os
import unittest

from fk.design.edit import add_instance, remove_instance
from fk.design.elaborate import elaborate
from fk.facts.catalog import Catalog
from fk.judge.calls import judge
from fk.asks.step import asks
from fk.lang.parser import FkSyntaxError, parse
from fk.lang.unparse import text_of
from fk.layout import text
from fk.layout.invariants import invariants
from fk.rail import ports as P
from fk.rail import track as T
from fk.rail.drive import Ways
from fk.rail.lay import lay_tracks
from fk.rail.route import NoRoute, route
from tests.test_design_elaborate import codes, compile

CAT = Catalog.load()
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KIT = """
interface Road { come: in track   go: out track @4 }
interface Line { line: track }
interface Way { come: in track   go: out track @4 }
module Straight<n> box (0, 0) (2 * $n - 1, 7) {
  plug w: Road @(0, 6, w)
  plug e: Road @(2 * $n - 1, 1, e)
  track main wait: w, e
}
module Turn box (0, 0) (35, 34) {
  plug w: Road @(0, 6, w)
  plug s: Road @(33, 34, s)
  track rail: w, s
}
module Single<n> box (0, 0) (2 * $n - 1, 3) {
  plug w: Line @(0, 2, w)
  plug e: Line @(2 * $n - 1, 1, e)
  track main: w, e
}
module Rock box (0, 0) (9, 9) { }
module Bare box (0, 0) (9, 7) {
  plug w: Road @(0, 6, w)
}
"""


def lay(source, ents=None, **kw):
    d = compile(KIT + source, files=ents)
    return d, lay_tracks(d, d.layout, **kw)


def verdict(d, layout):
    return judge(d, layout, asks(d))


def signals(t):
    """{(x, y, direction): kind} of the signals of a layout, as the game has them."""
    return {P.centre(e, t.layout.node, CAT): e.name for e in t.layout.entities.values() if "signal" in e.name}


def only(result, code):
    return [f for f in result.findings if f.code == code]


class TheGrid(unittest.TestCase):
    def test_RL1_each_rail_has_one_place_on_the_grid(self):
        self.assertEqual(len(T.PLACE), 24)
        for (h, s) in T.D.STEP:
            p, j = T.step(T.Joint(*T.SPOT[h % 8], h), s)
            self.assertEqual(T.off_grid(p), (0, 0))
            self.assertTrue(T.on_grid(j))

    def test_RL1_G9_a_module_of_rails_turns_with_its_place(self):
        want = None
        for k, (x, y) in enumerate(((0, 1), (0, 0), (1, 0), (1, 1))):
            d, t = lay(f"a = Turn @({x}, {y}, rot {k})\n")
            self.assertEqual(codes(d, "rail-grid"), [])
            got = set()
            for e in t.layout.entities.values():
                cx, cy, q = P.centre(e, d.root, CAT)
                cx, cy = T.turn(cx - x - 0.5, cy - y - 0.5, -k)
                q = (q - 4 * k) % 16
                got.add((e.key, cx, cy, q % 8 if e.name in T.SYMMETRIC else q))
            want = want or got
            self.assertEqual(got, want)

    def test_RL2_a_rail_port_off_the_grid_names_the_instance_and_its_place(self):
        d = compile(KIT + "a = Straight<n=15> @(0, 0)\n")
        f, = only(d, "rail-grid")
        self.assertEqual((f.where, f.advice), ("a", "@(0, 1)"))
        self.assertFalse(f.warning)
        self.assertEqual(codes(compile(KIT + "a = Straight<n=15> @(0, 1)\n"), "rail-grid"), [])

    def test_RL2_a_turned_instance_is_told_its_place_too(self):
        d = compile(KIT + "a = Straight<n=15> @(0, 1, rot 1)\n")
        f, = only(d, "rail-grid")
        self.assertEqual(only(compile(KIT + "a = Straight<n=15> " + f.advice + "\n"), "rail-grid"), [])

    def test_RL2_the_outermost_instance_a_tile_off_is_named(self):
        src = KIT + "module Two {\n  a = Straight<n=15> @(0, 1)\n  b = Straight<n=15> @a.e by w\n}\n"
        d = compile(src + "x = Two @(1, 0, rot 1)\n")
        good = compile(src + "x = Two @(0, 0, rot 1)\n")
        self.assertEqual([f.where for f in only(d, "rail-grid")] + [f.where for f in only(good, "rail-grid")], ["x"])

    def test_RL2_rails_on_two_grids_are_told_so(self):
        d = compile("module M box (0, 0) (9, 9) {\n  l = Literal<file=\"r.ent\"> @(0, 0)\n}\na = M @(0, 0)\n",
                    files={"r.ent": "straight-rail 0,1 E\nstraight-rail 3,1 E\n"})
        f, = only(d, "rail-grid")
        self.assertIn("no one grid", f.msg)

    def test_RL2_I1_the_writer_refuses_rails_off_the_grid(self):
        good = text.loads("fkp 3 t\ninst a module origin 0,0 rot 0\ne a/1 straight-rail 0,1 E\n")
        bad = text.loads("fkp 3 t\ninst a module origin 0,0 rot 0\ne a/1 straight-rail 1,1 E\n")
        self.assertEqual(invariants(good, CAT), ())
        f, = invariants(bad, CAT)
        self.assertIn("@(1, 0)", f.msg)

    def test_RL2_a_paste_a_tile_off_is_refused(self):
        from fk.game import write
        lay_ = text.loads("fkp 3 t\ninst a module origin 0,0 rot 0\ne a/1 straight-rail 0,1 E\n")

        class Game:                                     # nothing of the game may be asked
            free = True
            record = None

        said = []
        old, write._finish = write._finish, lambda game, what, detail, **kw: said.append(kw) or kw
        try:
            write.paste(Game(), lay_, (3, 0, 0), catalog=CAT)
        finally:
            write._finish = old
        f, = said[0]["findings"]
        self.assertEqual((f.code, f.advice), ("rail-grid", "@4,0"))

    def test_RL3_a_signal_stands_where_the_game_lets_it(self):
        # the cell beside a curve that a belt could not take, and the same signal a tile nearer the rail
        p = T.Piece("curved-rail-a", 1, 4, 0)
        near = sorted((x, y) for x, y in T.cells(p) if not T.hits(p, x + 0.5, y + 0.5))
        self.assertTrue(near)
        ox, oy = CAT.origin_of(p.name, p.x, p.y, p.d)
        on = next((x, y) for x, y in T.cells(p) if T.hits(p, x + 0.5, y + 0.5))
        head = f"fkp 3 t\ninst a module origin 0,0 rot 0\ne a/1 curved-rail-a {ox},{oy}\n"
        for (x, y), n in ((near[0], 0), (on, 1)):
            got = invariants(text.loads(head + f"e a/2 rail-signal {x},{y}\n"), CAT)
            self.assertEqual(len(got), n, got)
        self.assertTrue(invariants(text.loads(head + f"e a/2 transport-belt {near[0][0]},{near[0][1]}\n"), CAT))


class RailPorts(unittest.TestCase):
    def test_RL4_the_two_kinds_and_no_other(self):
        f = parse(KIT)
        self.assertEqual([ln.way for ln in f.interfaces[0].lanes], ["in", "out"])
        self.assertEqual([ln.way for ln in f.interfaces[1].lanes], ["both"])
        text_ = text_of(f)
        self.assertEqual(text_of(parse(text_)), text_)
        for bad in ("a: out track  b: in track @4", "a: in track  b: out track @3", "a: track @2",
                    "a: in track", "a: in track  b: out iron-plate @4", "a: track rate=1/s"):
            with self.assertRaises(FkSyntaxError) as got:
                parse("interface R { " + bad + " }")
            self.assertIn("RL4", str(got.exception))

    def test_RL4_track_is_still_a_name(self):
        parse("track = M @(0, 0)\nnet a: track.o -> b.i\n")

    def test_RL5_where_the_track_crosses(self):
        d = compile(KIT + "a = Straight<n=15> @(0, 1)\n")
        self.assertEqual(P.joints(d.rail_ports["a.e"], d.root), [("in", (30, 3, 4)), ("out", (30, 7, 4))])
        self.assertEqual(P.joints(d.rail_ports["a.w"], d.root), [("in", (0, 7, 12)), ("out", (0, 3, 12))])

    def test_RL5_M46_both_kinds_are_their_own_mates(self):
        d = compile(KIT + "a = Straight<n=15> @(0, 1)\nb = Straight<n=15> @a.e by e\n"
                          "c = Single<n=9> @(2, 40, rot 1)\ne = Single<n=9> @c.e by e\n")
        self.assertEqual(only(d, "mate") + only(d, "face-touch") + only(d, "rail-grid"), [])
        self.assertEqual(P.joints(d.rail_ports["b.e"], d.root), [("in", (30, 7, 12)), ("out", (30, 3, 12))])

    def test_RL5_M48_a_size_that_fits(self):
        d = compile(KIT + "a = Straight<n=15> @(0, 1)\nb = Straight<n=15> @(80, 1)\n"
                          "c = Straight<n=fit> @a.e by w to b.w by e\n")
        self.assertEqual(only(d, "mate"), [])
        self.assertEqual(dict(d.instances["c"].params)["n"], 25)

    def test_RL5_M49_ports_that_touch_and_do_not_meet(self):
        for other in ("b = Straight<n=15> @(30, 5)\n",                                # out of line
                      "module Odd box (0, 0) (9, 7) {\n  plug w: Way @(0, 6, w)\n}\nb = Odd @(30, 1)\n"):
            d = compile(KIT + "a = Straight<n=15> @(0, 1)\n" + other)
            self.assertEqual(len(only(d, "face-touch")), 1, other)

    def test_RL5_a_port_at_an_angle_is_not_supported(self):
        with self.assertRaises(FkSyntaxError) as got:
            parse("module M { plug a: Road @(0, 0, ne) }")
        self.assertIn("not supported yet", str(got.exception))

    def test_RL5_a_port_off_the_edge_of_its_box(self):
        d = compile(KIT + "module M box (0, 0) (9, 9) {\n  plug a: Road @(0, 3, w)\n}\nm = M @(0, 0)\n")
        self.assertEqual(len(only(d, "port-off-edge")), 1)


class TrainNets(unittest.TestCase):
    def test_RL6_a_line_has_ports_and_nothing_else(self):
        for bad in ("a.e -> b.w", "a.e rate=1/s"):
            with self.assertRaises(FkSyntaxError) as got:
                parse("track main: " + bad)
            self.assertIn("RL6", str(got.exception))
        d = compile(KIT + "a = Straight<n=15> @(0, 1)\ntrack main: a.x\nnet i: a.e -> a.w\n")
        self.assertEqual(len(only(d, "no-rail-port")), 1)
        self.assertEqual(len(only(d, "face-net")), 1)

    def test_RL7_names_are_a_modules_own_and_nets_join_where_ports_meet(self):
        d = compile(KIT + "a = Straight<n=15> @(0, 1)\nb = Turn @a.e by w\nc = Straight<n=15> @(100, 101)\n"
                          "track whole: b.s, c.w\n")
        self.assertEqual({t.net: t.joined for t in d.tracks},
                         {"a/main": "whole", "b/rail": "whole", "c/main": "whole", "whole": "whole", "a-e": "whole"})
        self.assertEqual([t.net for t in d.tracks if t.made], ["a-e"])

    def test_RL7_lines_of_one_name_are_one_net(self):
        d = compile(KIT + "a = Straight<n=15> @(0, 1)\nb = Straight<n=15> @(100, 1)\nc = Straight<n=15> @(200, 1)\n"
                          "track whole: a.e, b.w\ntrack whole: b.e, c.w\n")
        self.assertEqual(only(d, "track-joined"), [])
        self.assertEqual({t.joined for t in d.tracks}, {"whole"})

    def test_RL7_a_name_is_a_train_net_or_a_net_of_items(self):
        d = compile(
            "import Assembler from \"machines.fk\"\n" + KIT + "a = Straight<n=15> @(0, 1)\ntrack main: a.e\n"
            "g = Assembler<entity=assembling-machine-1, recipe=iron-gear-wheel> @(-20, 30)\n"
            "h = Assembler<entity=assembling-machine-1, recipe=transport-belt> @(-10, 30)\nnet main: g.take -> h.feed\n")
        self.assertEqual([f.where for f in only(d, "net-name")], ["main"])
        self.assertEqual({t.net for t in d.tracks}, {"a/main"})

    def test_RL8_two_names_that_end_up_joined(self):
        src = KIT + "a = Straight<n=15> @(0, 1)\nb = Straight<n=15> @(100, 1)\nc = Straight<n=15> @(200, 1)\n"
        d = compile(src + "track north: a.e, b.w\ntrack south: b.e, c.w\n")
        f, = only(d, "track-joined")
        self.assertIn("north and south", f.msg)
        self.assertIn("b.w, b.e", f.msg)
        self.assertEqual(only(compile(src + "track north: a.e, b.w\ntrack south: c.w\n"), "track-joined"), [])

    def test_RL8_two_networks_that_the_rails_join(self):
        ents = {"r.ent": "\n".join(f"straight-rail {x},1 E" for x in range(0, 10, 2))}
        d = compile(KIT + """module Dumb box (0, 0) (9, 3) {
  l = Literal<file="r.ent"> @(0, 0)
  plug w: Line @(0, 1, w)
  plug e: Line @(9, 0, e)
}
m = Dumb @(1, 0)
track north: m.w
track south: m.e
""", files=ents)
        t = lay_tracks(d, d.layout)
        f, = only(verdict(d, t.layout), "track-joined")
        self.assertIn("north and south", f.msg)
        self.assertIn("m.w", f.msg)

    def test_RL7_B12_an_instance_added_and_removed(self):
        with_file = compile(KIT + "a = Straight<n=15> @(0, 1)\n")
        d = remove_instance(with_file, "a")
        self.assertEqual((dict(d.rail_ports), d.tracks), ({}, ()))


class Laying(unittest.TestCase):
    TWO = "a = Straight<n=15> @(0, 1)\nb = Straight<n=15> @(100, 61)\n"

    def test_RL9_track_is_laid_between_two_ports_and_inside_a_module(self):
        d, t = lay(self.TWO + "track main: a.e, b.w\n")
        self.assertEqual({r.net: r.state for r in t.lines_laid}, {"a/main": "laid", "b/main": "laid", "main": "laid"})
        self.assertEqual({e.owner for e in t.layout.entities.values()}, {"~main"})
        self.assertEqual(invariants(t.layout, CAT), ())
        self.assertTrue(verdict(d, t.layout).verdict.complete)

    def test_RL9_M14_it_keeps_off_what_stands_and_out_of_other_boxes(self):
        d, t = lay(self.TWO + "r = Rock @(60, 20)\ns = Rock @(60, 2)\ntrack main: a.e, b.w\n", keep_off={(80, y) for y in range(0, 40)})
        self.assertEqual([r.state for r in t.lines_laid], ["laid"] * 3)
        cells = {c for e in t.layout.entities.values() if CAT.is_rail(e.name) for c in t.layout.cells(CAT, e)}
        boxes = {(x, y) for x in range(60, 70) for y in (*range(20, 30), *range(2, 12))} | {(80, y) for y in range(0, 40)}
        self.assertFalse(cells & boxes)

    def test_RL9_it_stays_in_the_designs_box(self):
        src = self.TWO.replace("61", "1") + "r = Rock @(60, 0)\ntrack main: a.e, b.w\n"
        d, t = lay("box (0, 0) (140, 9)\n" + src)
        self.assertEqual(len(only(t, "no-track")), 1)
        d, t = lay("box (0, -40) (140, 40)\n" + src)
        self.assertEqual(only(t, "no-track"), [])
        self.assertEqual(invariants(t.layout, CAT), ())

    def test_RL9_laid_again_it_is_the_same(self):
        d, t = lay(self.TWO + "track main: a.e, b.w\n")
        self.assertEqual(lay_tracks(d, t.layout).layout.entities, t.layout.entities)
        d, t = lay("a = Rock @(0, 0)\n")
        self.assertIs(t.layout, d.layout)

    def test_RL10_what_it_cannot_lay_is_said(self):
        d, t = lay(self.TWO + "c = Straight<n=15> @(0, 101)\ntrack main: a.e, b.w, c.e\n")
        self.assertIn("junction", only(t, "no-track")[0].msg)
        self.assertFalse(verdict(d, t.layout).verdict.complete)
        d, t = lay("a = Straight<n=15> @(0, 1)\nb = Single<n=9> @(100, 1)\ntrack main: a.e, b.w\n")
        self.assertIn("one track", only(t, "no-track")[0].msg)
        d, t = lay(self.TWO + "r = Rock @(33, -1)\ntrack main: a.e, b.w\n")
        self.assertIn("the port at 30,7", only(t, "no-track")[0].msg)

    def test_RL11_RL12_the_signals_of_a_meeting(self):
        d, t = lay("a = Straight<n=15> @(0, 1)\nb = Straight<n=8> @a.e by w\n")
        self.assertEqual(signals(t), {(29.5, 8.5, 12): "rail-chain-signal",         # into b, 16 tiles: no train fits
                                      (30.5, 1.5, 4): "rail-signal"})               # into a, 30 tiles
        self.assertEqual([f.where for f in only(t, "track-short")], ["b/main"])
        d, t = lay("a = Straight<n=15> @(0, 1)\nb = Straight<n=8> @a.e by w\n", train=16)
        self.assertEqual(set(signals(t).values()), {"rail-signal"})

    def test_RL11_RL12_a_track_used_both_ways(self):
        d, t = lay("a = Single<n=20> @(0, 1)\nb = Single<n=20> @a.e by w\n")
        got = signals(t)
        self.assertEqual(set(got.values()), {"rail-chain-signal"})
        (x, y, a), (x2, y2, b) = sorted(got)
        self.assertEqual((x, abs(y - y2), (a + 8) % 16), (x2, 3, b))                # exactly opposite

    def test_RL12_signals_along_a_long_track(self):
        d, t = lay("a = Straight<n=15> @(0, 1)\nb = Straight<n=15> @(160, 1)\ntrack main: a.e, b.w\n")
        along = sorted(x for (x, _y, q) in signals(t) if q == 12)
        self.assertEqual(len(along), 6)
        self.assertTrue(all(b - a >= 24 for a, b in zip(along, along[1:])), along)
        self.assertEqual(set(signals(t).values()), {"rail-signal"})

    def test_RL12_a_signal_written_at_a_port(self):
        ents = {"r.ent": "\n".join(f"straight-rail {x},{y} E" for x in range(0, 30, 2) for y in (2, 6)) + "\nrail-signal 29,7 W\n"}
        d, t = lay("""module Mine box (0, 0) (29, 7) {
  l = Literal<file="r.ent"> @(0, 0)
  plug w: Road @(0, 6, w)
  plug e: Road @(29, 1, e)
  track main wait: w, e
}
a = Mine @(0, 1)
b = Straight<n=15> @a.e by w
""", ents=ents)
        self.assertEqual(only(d, "rail-grid"), [])
        f, = only(t, "track-signal")
        self.assertIn("a/l/31", f.msg)

    def test_RL12_no_room_for_a_signal(self):
        d, t = lay("a = Straight<n=15> @(0, 1)\nb = Straight<n=15> @a.e by w\n", keep_off={(30, 1)})
        f, = only(t, "track-signal")
        self.assertIn("30,1", f.msg)

    def test_RL9_RL12_the_example_network(self):
        d = elaborate(os.path.join(HERE, "examples", "rails", "network.fk"))
        t = lay_tracks(d, d.layout)
        self.assertEqual((d.findings, t.findings), ((), ()))
        self.assertEqual(len(t.layout.entities), 259)
        self.assertTrue(verdict(d, t.layout).verdict.complete)
        W = Ways(t.layout, CAT)
        # out of the junction a train may wait, into it it may not
        self.assertEqual({n: W.signals and t.layout.entities[W.signal(j)].name for n, j in (
            ("out", P.leaves(d.rail_ports["t.n"], d.root)), ("in", P.enters(d.rail_ports["t.n"], d.root)))},
            {"out": "rail-signal", "in": "rail-chain-signal"})


class Judging(unittest.TestCase):
    SRC = "a = Straight<n=15> @(0, 1)\nb = Straight<n=15> @a.e by w\nc = Straight<n=15> @(120, 1)\ntrack main: b.e, c.w\n"

    def test_RL13_a_rail_taken_out(self):
        d, t = lay(self.SRC)
        self.assertTrue(verdict(d, t.layout).verdict.complete)
        W = Ways(t.layout, CAT)
        j = P.leaves(d.rail_ports["b.e"], d.root)
        for _ in range(4):
            (j, key), = W.on[j]
        got = verdict(d, t.layout.with_entities(remove=[key]))
        f, = only(got, "no-drive")
        self.assertIn("b.e to c.w: the track stops at 66,7", f.msg)
        self.assertNotIn("c.w to b.e", f.msg)
        self.assertFalse(got.verdict.complete)
        self.assertEqual(got.verdict.unresolved, 1)

    def test_RL13_a_signal_the_wrong_way(self):
        d, t = lay(self.SRC)
        W = Ways(t.layout, CAT)
        j = P.leaves(d.rail_ports["b.e"], d.root)
        e = t.layout.entities[W.signal(j)]
        x, y, q = T.signal(j.back)
        bad = t.layout.entity(e.key, e.name, *CAT.origin_of(e.name, x, y, q), q)
        f = only(verdict(d, t.layout.with_entities(add=[bad])), "no-drive")
        self.assertTrue(any("for the other way alone" in g.msg and "b.e to c.w" in g.msg for g in f), f)

    def test_RL13_nothing_laid_is_not_routed(self):
        d = compile(KIT + self.SRC)
        got = verdict(d, d.layout)
        self.assertEqual(got.verdict.unrouted, 4)                       # the three roads and the line between

    def test_RL14_a_port_with_no_rail(self):
        d, t = lay("a = Straight<n=15> @(0, 1)\nb = Bare @a.e by w\n")
        got = verdict(d, t.layout)
        self.assertEqual({f.where for f in only(got, "track-end")}, {"b.w"})
        self.assertFalse(got.verdict.complete)


class TheRouter(unittest.TestCase):
    def test_RL9_G26_turned_it_finds_the_same_track(self):
        a, b = ((1, 0, 0), (-3, 0, 0)), ((61, -60, 0), (57, -60, 0))
        wall = {(x, y) for x in range(10, 40) for y in range(-40, -20)}
        want = route(a, b, frozenset(wall))
        for k in range(1, 4):
            t = lambda js: tuple(T.turned(T.Joint(*j), k) for j in js)                          # noqa: E731
            got = route(t(a), t(b), frozenset(T.turned_cells(wall, k)))
            self.assertEqual([[T.turned(p, -k) for p in ps] for ps in got.pieces], [list(ps) for ps in want.pieces])

    def test_RL10_a_closed_port_is_told(self):
        box = {(x, y) for x in range(-12, 14) for y in range(-14, 12) if max(abs(x), abs(y)) > 9}
        with self.assertRaises(NoRoute) as got:
            route((1, 0, 0), (101, -100, 0), frozenset(box))
        self.assertIn("out of the port at 1,0", str(got.exception))
        with self.assertRaises(NoRoute) as got:
            route((101, 100, 0), (1, 0, 0), frozenset(box))
        self.assertIn("into the port at 1,0", str(got.exception))


if __name__ == "__main__":
    unittest.main()
