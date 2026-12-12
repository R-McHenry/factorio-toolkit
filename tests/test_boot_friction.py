"""The bootstrap stages' FRICTION.md (lab-session\\fk-boot-w3, 11-11): checks that were missing.

- ``crowded-connections``: six nets ended at one 1x1 chest and two came back ``no-route ... 0 segments``
  with no reason; a 1x1 entity has four side tiles for hands.
- ``report_bom`` says which items nothing built in the design makes (the stages ran on the kit's
  long-handed inserters until they ran out)."""
import json
import os
import shutil
import tempfile
import unittest

from fkcore import lang
from fkcore import build as fb, buildrun
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate

CAT = Catalog.load()


def flat_of(text):
    f = lang.parse(text, "t.fk")
    return elaborate(f, dict(f.modules), CAT, "t")


def gears_into_one_chest(n):
    return "box = Chest<provider> @(10, 10)\n" + "".join(
        f"a{i} = Assembler<recipe=iron-gear-wheel> @({i * 5}, 0)\nnet n{i}: a{i} -> box\n"
        for i in range(n))


class CrowdedEndsTest(unittest.TestCase):
    def test_six_nets_into_a_chest_is_said(self):
        got = [str(c) for c in flat_of(gears_into_one_chest(6)).checks
               if c.code == "crowded-connections"]
        self.assertEqual(len(got), 1)
        self.assertIn("6 nets connect at this 1x1 passive-provider-chest", got[0])
        self.assertIn("4 side tiles", got[0])
        self.assertIn("one sushi belt can carry them all", got[0])

    def test_the_sushi_merge_is_given_and_routes(self):
        # Rory 11-11: check that there is an easy way to merge them into a sushi net into the chest
        recipes = ["iron-gear-wheel", "copper-cable", "iron-stick", "iron-gear-wheel",
                   "copper-cable", "pipe"]
        head = "box = Chest<provider> @(14, 12)\n" + "".join(
            f"a{i} = Assembler<recipe={r}> @({i * 5}, 0)\n" for i, r in enumerate(recipes))
        src = head + "".join(f"net n{i}: a{i} -> box\n" for i in range(6))
        (c,) = [c for c in flat_of(src).checks if c.code == "crowded-connections"]
        line = str(c).split("`")[1]
        self.assertEqual(line, "net n0 items iron-gear-wheel, copper-cable, iron-stick, pipe: "
                               "a0, a1, a2, a3, a4, a5 -> box")
        from fkcore import centres, connect, expand, route
        flat = flat_of(head + line + "\n")
        self.assertFalse([c for c in flat.checks if c.code == "crowded-connections"])
        lay, _notes = expand.expand_factory(flat, CAT)
        r = route.route_layout(flat, centres.enter(lay, CAT), CAT)
        rep = connect.connect(r.layout, CAT, connect.endpoints(flat))
        self.assertEqual(rep.nets["n0"].status, "connected")

    def test_four_fit(self):
        self.assertFalse([c for c in flat_of(gears_into_one_chest(4)).checks
                          if c.code == "crowded-connections"])


class NoMakerBomTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fkbootfr-")
        self.addCleanup(shutil.rmtree, self.dir, True)
        files = {
            "t.fk": "src = Chest<requester, item=iron-plate, rate=1/s> @(0, 2)\n"
                    "gear = Assembler<recipe=iron-gear-wheel> @(13, 3)\n"
                    "dst = Chest<provider> @(24, 2)\n"
                    "net fe: src -> gear\nnet g: gear -> dst\n",
            "nauvis.surface": "surface nauvis\nterrain none\nplace t = t origin 0,0 rot 0 box 0,0 33,9\n",
            "stock.json": json.dumps({"transport-belt": 100, "fast-inserter": 1})}
        for name, text in files.items():
            with open(os.path.join(self.dir, name), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)

    def test_the_bill_says_what_nothing_makes(self):
        def script(game):
            b = fb.read_surface(game, "nauvis", cat=CAT,
                                unread={"hand": "fast-inserter", "pole": "medium-electric-pole"})
            b = fb.read_terrain(b, "none")
            b = fb.elaborate(b, sized=False)
            b = fb.place(b)
            b = fb.route(b, only="stale", ug="yellow")
            b = fb.floorplan(b)
            b = fb.report_bom(b, stock="stock.json")
            return fb.write_layout(b)
        ctx = buildrun.call(script, self.dir, echo=lambda _l: None, resume=False)
        self.assertEqual(ctx.code, 0, ctx.log)
        with open(os.path.join(self.dir, "out", "report_bom.txt"), encoding="utf-8") as fh:
            bom = fh.read()
        self.assertRegex(bom, r"(fast|long-handed)-inserter +\d+  have \d  no maker")
        self.assertIn("items come only from stock or the network", bom)
        # (which hands come short is the route's: 5.0 prices a long hand against a short one,
        # f652a77, and lays one fast hand here, which the stock has; the long ones are short)
        short = [str(c) for _s, c in ctx.found if c.code == "short-stock" and "inserter" in c.where]
        self.assertTrue(short and all("nothing built in the design makes it" in s for s in short),
                        short)


FRESH_SCRIPT = """import sys

from fkcore.build import *  # noqa: F403 - the steps


def build(game, fresh=False):
    d = read_surface(game, "nauvis", fresh=fresh,
                     unread={"hand": "fast-inserter", "pole": "medium-electric-pole"})
    d = read_terrain(d, "none")
    d = elaborate(d, sized=False)
    d = place(d)
    d = route(d, only="stale", ug="yellow")
    d = floorplan(d)
    d = checks(d)
    return write_layout(d)


if __name__ == "__main__":
    build(sys.argv[1], fresh="--fresh" in sys.argv[2:])
"""


class FreshBuildTest(unittest.TestCase):
    """Rory 11-11, "build fresh sounds very good": the route is path-dependent (the bootstrap's
    Oil2 routed 11/11 over its own last routes and failed two nets from a clean slate), so one flag
    builds a module as if nothing stood before."""

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fkfresh-")
        self.addCleanup(shutil.rmtree, self.dir, True)
        files = {
            "t.fk": "mine = MinerRow<n=1, resource=iron-ore> @(0, 0)\n"
                    "dst  = Chest<provider>                  @(20, 3)\n"
                    "net p: mine -> dst\n",
            "nauvis.surface": "surface nauvis\nterrain none\nplace t = t origin 0,0 rot 0 box 0,0 29,11\n",
            "nauvis.build.py": FRESH_SCRIPT}
        for name, text in files.items():
            with open(os.path.join(self.dir, name), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)

    def build(self, fresh=False):
        ctx = buildrun.run(os.path.join(self.dir, "nauvis.build.py"), self.dir,
                           ["--fresh"] if fresh else [], echo=lambda _l: None, resume=False)
        self.assertEqual(ctx.code, 0, ctx.log)
        with open(os.path.join(self.dir, "out", "route.txt"), encoding="utf-8") as fh:
            return fh.read()

    def test_fresh_reads_nothing_of_before(self):
        self.build()
        self.assertIn("kept      p: its carriers are already laid (pinned)", self.build())
        txt = self.build(fresh=True)
        self.assertIn("fresh (fk build --fresh)", txt)
        self.assertIn("t: 1 routed, 0 kept", txt)

    def test_the_command_has_the_flag(self):
        from fkcore.__main__ import main
        import io
        from contextlib import redirect_stdout
        with redirect_stdout(io.StringIO()):
            self.assertEqual(main(["build", os.path.join(self.dir, "nauvis.build.py"),
                                   "--fresh"]), 0)


class PortFeedTest(unittest.TestCase):
    """A route's last belt beside a port's belt, facing the way it came, is no feed (Sci's cu port:
    ``~w_cu/b271`` E under ``~sci/s_cu/b0`` N, counted connected, and Sci never saw copper)."""

    def graph_of(self, outside_dir):
        from fkcore import centres, connect, expand, fkp
        lay = fkp.loads("fkp 2 factory t\n"
                        f"e ~w/b0 transport-belt 0,1 {outside_dir} net=w\n"
                        "e sci/b0 transport-belt 0,0 N net=s\n")
        port = expand.PortEdge(inside=(0, 0), outside=(0, 1), src=(0, 1), dst=(0, 0))
        return connect.graph(centres.enter(lay, CAT), CAT, {"sci.cu": port})

    def test_a_belt_heading_into_the_port_feeds_it(self):
        g = self.graph_of("N")
        self.assertIn(("sci.cu", "belt"), set(g.succ.get("~w/b0", ())))
        self.assertIn(("sci/b0", "belt"), set(g.succ.get("sci.cu", ())))

    def test_a_belt_facing_past_the_port_does_not(self):
        g = self.graph_of("E")
        self.assertNotIn("sci.cu", {k for k, _v in g.succ.get("~w/b0", ())})
        self.assertIn(("sci/b0", "belt"), set(g.succ.get("sci.cu", ())))   # its own side stands


if __name__ == "__main__":
    unittest.main()
