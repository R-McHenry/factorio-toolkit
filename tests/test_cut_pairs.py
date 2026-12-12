"""5.0.22 (exp10, 12-09): a piece cut from a routed world, and a stack's open chain end.

1. A lane pair's branch (``~ore_|fuel/rb0 net=fuel``) in one piece and the pair's trunk in
   another: the branch's piece names a net none of its own rows carries. The cut records it
   (``net ore_``, ``stage.settings_of`` / ``stage.piece_nets``) from the whole it is cut from, so
   the piece passes the layout check; a piece broken in itself still fails it.
2. An out port no carrier takes from (a stack's last cell's chain end with a drill outside): the
   module's belt pointing across the edge ends its net there, as at an empty outside tile
   (``cu_burn/2/c``: "the growth leaves c_in -> c_out apart", even rerouted whole).
3. A build script lays one net anew: ``route(d, ..., again="NET")``.

Offline: three small builds, a second or two each."""
from tests import plot_box
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
import dataclasses  # noqa: E402
import shutil  # noqa: E402
import tempfile  # noqa: E402

from fkcore import build as fb, buildrun  # noqa: E402
from fkcore import centres, connect, expand, fkp, stage, steps  # noqa: E402
from fkcore.catalog import Catalog  # noqa: E402
from test_stage_cut import routed  # noqa: E402

CAT = Catalog.load()
PAIR = "~ore_|fuel"
EX = os.path.join(ROOT, "agent", "docs", "examples")


def game(example="smelting", plot="26x26"):
    """A game folder with the example files and a paper surface placing ``example``."""
    d = tempfile.mkdtemp(prefix="fkcutpairs-")
    for f in os.listdir(EX):
        if f.endswith((".fk", ".json")):
            shutil.copy(os.path.join(EX, f), d)
    with open(os.path.join(d, "nauvis.surface"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(f"surface nauvis\nterrain none\nplace {example} = {example} origin 0,0 rot 0 "
                 f"box {plot_box(plot)}\n")
    return d


def read(d, *path):
    with open(os.path.join(d, *path), encoding="utf-8") as fh:
        return fh.read()


def shared_belt():
    with open(os.path.join(ROOT, "agent", "docs", "examples", "shared-belt.fk"),
              encoding="utf-8") as fh:
        return routed(fh.read(), "26x23", files=("prelude.fk",))


class PieceOfAPair(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lay, cls.flat = shared_belt()
        # the coal's piece: its drills and the pair's rows that carry only fuel (the branch)
        cls.coal = sorted(k for k, e in cls.lay.entities.items()
                          if k.startswith("coal/")
                          or (k.startswith(PAIR + "/") and e.net == "fuel"))
        cls.rest = sorted(set(cls.lay.entities) - set(cls.coal))

    def test_the_feeders_and_the_trunk_land_in_different_pieces(self):
        self.assertTrue(any(k.startswith(PAIR + "/") for k in self.coal))
        self.assertFalse(any(self.lay.entities[k].net == "ore_|fuel" for k in self.coal))
        self.assertTrue(any(self.lay.entities[k].net == "ore_|fuel" for k in self.rest))

    def test_a_bare_copy_of_the_rows_fails_the_check(self):
        bare = self.lay.copy(entities={k: self.lay.entities[k] for k in self.coal})
        problems = fkp.invariants(bare, CAT)
        self.assertTrue(problems)
        self.assertTrue(all("owner ~ore_|fuel is not a net of this factory" in p
                            for p in problems), problems)

    def test_the_cut_pieces_pass_and_record_the_net_of_the_whole(self):
        a = stage.settings_of(self.lay, self.coal)
        b = stage.settings_of(self.lay, self.rest)
        self.assertEqual(a.nets, ["ore_"])
        self.assertEqual(b.nets, [])                 # the trunk's piece carries both itself
        self.assertEqual(fkp.invariants(a, CAT), [])
        self.assertEqual(fkp.invariants(b, CAT), [])
        text = fkp.dumps(a, CAT)                     # the writer takes it, and reads it back
        self.assertIn("\nnet ore_\n", text)
        self.assertEqual(fkp.dumps(fkp.loads(text)), text)
        self.assertEqual(stage.piece_nets(self.lay, self.coal), ["ore_"])
        # a piece of the piece keeps it; the whole itself records nothing
        self.assertEqual(stage.settings_of(a, [PAIR]).nets, ["ore_"])
        self.assertEqual(stage.piece_nets(self.lay, self.lay.entities), [])

    def test_a_piece_broken_in_itself_still_fails(self):
        a = stage.settings_of(self.lay, self.coal)
        rb0 = a.entities[PAIR + "/rb0"]
        # a branch of a pair whose other net the whole has nowhere
        stray = self.lay.entity("~iron|fuel/rb0", "transport-belt", 30, 30, 0, {"net": "fuel"})
        got = stage.settings_of(self.lay.with_([stray]), self.coal + [stray.key])
        self.assertNotIn("iron", got.nets)
        self.assertIn("~iron|fuel/rb0: owner ~iron|fuel is not a net of this factory",
                      fkp.invariants(got, CAT))
        # two on one tile, three lanes, no net: as in any layout
        two = a.with_([a.entity(PAIR + "/x0", "transport-belt", *a.xy(rb0), 0, {"net": "fuel"})])
        self.assertTrue(any("is already" in p for p in fkp.invariants(two, CAT)))
        three = a.copy(entities=dict(a.entities))
        three.entities[rb0.key] = dataclasses.replace(rb0, attrs={"net": "ore_|fuel|x"})
        self.assertTrue(any("two lanes" in p for p in fkp.invariants(three, CAT)))
        # the strict check (the factory's own nets given) is the source's, record or not
        self.assertTrue(fkp.invariants(a, CAT, nets=["fuel"]))
        self.assertEqual(fkp.invariants(a, CAT, nets=list(self.flat.nets)), [])

    def test_a_net_line_is_read_once(self):
        with self.assertRaisesRegex(fkp.FkpError, "given twice"):
            fkp.loads("fkp 2 factory t\nnet a\nnet a\n")
        with self.assertRaisesRegex(fkp.FkpError, "net <name>"):
            fkp.loads("fkp 2 factory t\nnet a b\n")


# -- 2. an out port no carrier takes from ----------------------------------------------------------
def port_graph(outside, belt_dir="S"):
    """A module's belt on the inside tile 0,0 of an out port whose outside tile is 0,1."""
    rows = [f"e ~c/b0 transport-belt 0,0 {belt_dir} net=c"]
    if outside == "drill":
        rows.append("e x/m0 electric-mining-drill 0,2 S")              # tiles -1..1, 1..3
    elif outside:
        rows.append(f"e ~o/b0 transport-belt 0,1 {outside} net=o")
    lay = fkp.loads("fkp 2 factory t\n" + "\n".join(rows) + "\n")
    pe = expand.PortEdge(inside=(0, 0), outside=(0, 1), src=(0, 0), dst=(0, 1))
    return connect.graph(centres.enter(lay, CAT), CAT, {"cell/c_out": pe})


def reaches_port(g):
    return "cell/c_out" in {k for k, _v in g.succ.get("~c/b0", ())}


class OpenOutPort(unittest.TestCase):
    def test_a_drill_outside_takes_nothing_and_the_belt_still_ends_the_net(self):
        self.assertTrue(reaches_port(port_graph(None)))
        g = port_graph("drill")
        self.assertTrue(reaches_port(g))
        self.assertEqual(g.succ.get("cell/c_out", []), [])        # the drill is no end of it

    def test_a_belt_facing_past_the_edge_does_not(self):
        self.assertFalse(reaches_port(port_graph("drill", belt_dir="E")))
        self.assertFalse(reaches_port(port_graph("drill", belt_dir="N")))

    def test_rotated_the_same(self):
        for d, inside, outside, drill in (("N", (0, 0), (0, -1), (0, -2)),
                                          ("E", (0, 0), (1, 0), (2, 0)),
                                          ("W", (0, 0), (-1, 0), (-2, 0))):
            lay = fkp.loads("fkp 2 factory t\n"
                            f"e ~c/b0 transport-belt 0,0 {d} net=c\n"
                            f"e x/m0 electric-mining-drill {drill[0]},{drill[1]} S\n")
            pe = expand.PortEdge(inside=inside, outside=outside, src=inside, dst=outside)
            g = connect.graph(centres.enter(lay, CAT), CAT, {"cell/c_out": pe})
            self.assertTrue(reaches_port(g), d)

    def test_a_carrier_outside_must_still_take_from_it(self):
        # FRICTION 11-11: a belt outside that does not take the items (facing back at the
        # port) leaves the port unfed, drill or no drill elsewhere
        self.assertFalse(reaches_port(port_graph("N")))
        self.assertTrue(reaches_port(port_graph("S")))


STACK = """module Cell box (0,0) (3,2) {
  port c_in  : in  coal @(0, 0, n)
  port c_out : out coal @(0, 2, s)
  stack c_in -> c_out
  box = Chest<storage> @(2, 1)
  net c: c_in -> box, c_out
}
q = Chest<requester, item=coal, rate=1/s> @(0, 0)
s = Stack<cell=Cell, n=2> @(0, 2)
m = Assembler<recipe=iron-gear-wheel> @(1, 9)
net f: q -> s.c_in
"""


class StackEndAgainstAMachine(unittest.TestCase):
    def test_the_last_cells_chain_end_routes_with_a_machine_outside(self):
        lay, flat = routed(STACK, "12x14", files=())
        self.assertIn("s/1/c", flat.nets)
        rep = steps.connect_layout(lay, CAT, connect.endpoints(flat),
                                   expand.port_edges(flat, lay, CAT))
        self.assertEqual(rep.nets["s/1/c"].status, "connected", rep.nets["s/1/c"])
        self.assertEqual(fkp.invariants(lay, CAT, nets=flat.nets), [])


# -- 3. one net laid anew from a build script ------------------------------------------------------
class RouteAgain(unittest.TestCase):
    def test_route_again_lays_the_named_net_anew(self):
        d = game()
        self.addCleanup(__import__("shutil").rmtree, d, True)

        def build(game, again=()):
            b = fb.read_surface(game, "nauvis", cat=CAT, force=steps.Force(),
                                unread={"hand": "fast-inserter", "pole": "medium-electric-pole"})
            b = fb.read_terrain(b)
            b = fb.elaborate(b, sized=False)
            b = fb.place(b)
            b = fb.route(b, only="stale", again=again, ug="yellow")
            return fb.write_layout(b)
        got = buildrun.call(build, d, echo=lambda _l: None, resume=False)
        self.assertEqual(got.code, 0, got.log)
        net = sorted(got.value.flats["smelting"].nets)[0]
        got = buildrun.call(build, d, echo=lambda _l: None, resume=False)
        self.assertNotIn(f"{net}: routed again", read(d, "out", "route.txt"))
        got = buildrun.call(build, d, net, echo=lambda _l: None, resume=False)
        self.assertEqual(got.code, 0, got.log)
        txt = read(d, "out", "route.txt")
        self.assertIn(f"again={net!r}", txt)
        self.assertIn(f"{net}: routed again: asked (route(again=...))", txt)


if __name__ == "__main__":
    unittest.main()
