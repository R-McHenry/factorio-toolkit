"""67-router-keep (PLAN-PASTE section 5, the router track; B8): the router keeps what stands
when nothing really changed, and lays again what did. Each case is the bootstrap's
(``lab-session\\fk-boot-w3\\FRICTION.md``, 11-11/12), cut down to a few machines.

- R1: a renamed instance keeps its routes; a module swapped for one with the same frame and
  ports keeps its outside nets (MOil -> MOil2 made w_cu stale).
- R2: a port that moved makes its outside net stale (``ann.crude`` @w8 -> @w13 left ``crude_d``
  "kept: its carriers are already laid (pinned)").
- R3: a new route never nudges a standing pole (coal2_ beside v1's chain).
- R4: ``route --keep standing``: every net with carriers standing is held unless ``--again``
  (``fk build --reroute``) names it.
- R5: a build on history names what it reused from the builds before it.
"""
import os
import shutil
import tempfile
import unittest

from fkcore import fkp
from fkcore import fkb as fkbmod, script as scriptmod
from fkcore.catalog import Catalog
from tests import plot_box

CAT = Catalog.load()

SCRIPT = ("unread hand=fast-inserter pole=medium-electric-pole\n"
          "read_surface nauvis\nread_terrain none\nelaborate\nplace --keep pinned\n"
          "route --only stale{route} --ug yellow\nfloorplan\n{cover}report_checks\nwrite_layout\n")


class _Game(unittest.TestCase):
    """A game folder in a temp dir: one plot, a build script, one source file ``t.fk``."""
    plot = "60x24"
    route_opts = ""
    cover = ""

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fkkeep-")
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.write("nauvis.surface", f"surface nauvis\nterrain none\nplace t = t origin 0,0 rot 0 box "
                                     f"{plot_box(self.plot)}\n")
        self.script()

    def script(self, route_opts=None):
        opts = self.route_opts if route_opts is None else route_opts
        self.write("nauvis.build.fkb", SCRIPT.format(route=f" {opts}" if opts else "",
                                                     cover=self.cover))

    def write(self, name, text):
        with open(os.path.join(self.dir, name), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)

    def read(self, name):
        with open(os.path.join(self.dir, name), encoding="utf-8") as fh:
            return fh.read()

    def build(self, src=None, fresh=False, extra=None):
        if src is not None:
            self.write("t.fk", src)
        code, ctx = scriptmod.run_fkb(os.path.join(self.dir, "nauvis.build.fkb"), cat=CAT,
                             echo=lambda _l: None, fresh=fresh, extra=extra, resume=False)
        if code != 0:
            last = ctx.log[-1].split()[1] if ctx.log else ""
            path = os.path.join(self.dir, "out", f"{last}.txt")
            self.fail(f"build exit {code}: {ctx.log[-1:]}\n"
                      + (self.read(path) if os.path.exists(path) else ""))
        return ctx

    def layout(self):
        return fkp.load(os.path.join(self.dir, "t.fkp"))

    def carriers(self, net, lay=None):
        lay = lay or self.layout()
        return sorted((e.name, *lay.xy(e), lay.dir(e)) for e in lay.entities.values()
                      if e.owner == f"~{net}")

    def route_txt(self):
        return self.read("out/route.txt")


# -- R2: a moved port makes its outside net stale ---------------------------------------------------
#: seedoil.fk's annex, cut down: its fluid comes in through a port on the west edge, from a pipe
#: outside (crude_d: op2 -> ann.crude)
ANNEX = """
module Annex box (0,0) (11,11) {{
  port crude : in petroleum-gas @(0, {at}, w)
  pl  = ChemPlant<recipe=plastic-bar> @(6, 5){more}
  cq  = Chest<requester, item=coal, request=20> @(2, 1)
  pbx = Chest<storage> @(9, 1)
  net g: crude -> pl
  net c: cq -> pl
  net p: pl -> pbx
}}
op2 = InfinityPipe<fluid=petroleum-gas, rate=30/s> @(0, 3)
ann = Annex @(10, 0)
net crude_d: op2 -> ann.crude
"""
#: the annex as it is after the move: a box where its inside pipe from @w3 stood
MORE = "\n  box = Chest<storage> @(1, 3)"


class MovedPortTest(_Game):
    def test_a_moved_fluid_port_routes_its_outside_net_again(self):
        # the annex was built with the port at @w9 once (fk-s3: its store entry), so the move
        # back lays its insides from the compiled store, and only the outside net is in question
        moved = ANNEX.format(at=9, more=MORE)
        self.build(moved)
        self.build(ANNEX.format(at=3, more=""))
        self.assertIn("connected", self.read("out/report_checks.txt"))
        before = self.carriers("crude_d")
        self.assertTrue(before)
        self.build(moved)
        txt = self.route_txt()
        self.assertNotIn("kept      crude_d", txt)
        self.assertIn("crude_d: routed again: its connection ann/crude moved", txt)
        self.assertNotEqual(self.carriers("crude_d"), before)
        self.assertNotIn("no-route", self.read("out/report_checks.txt"))

    def test_a_moved_belt_port_is_patched_to_where_it_stands(self):
        moved = GEARS.format(at=7, more=GMORE)
        self.build(moved)
        self.build(GEARS.format(at=2, more=""))
        before = self.carriers("fe")
        self.build(moved)
        txt = self.route_txt()
        self.assertNotIn("kept      fe:", txt)
        self.assertNotEqual(self.carriers("fe"), before)
        self.assertNotIn("no-route", self.read("out/report_checks.txt"))


#: the same with a belt: plates in through a port on the west edge
GEARS = """
module Gears box (0,0) (11,9) {{
  port fe : in iron-plate @(0, {at}, w)
  g   = Assembler<recipe=iron-gear-wheel> @(6, 4){more}
  out = Chest<storage> @(10, 1)
  net a: fe -> g
  net b: g -> out
}}
src = Chest<requester, item=iron-plate, rate=1/s> @(0, 4)
gm  = Gears @(12, 0)
net fe: src -> gm.fe
"""
GMORE = "\n  box = Chest<storage> @(1, 2)"


# -- R1: a rename keeps its routes; a same-port swap keeps its outside nets --------------------------
#: two sealed gear modules fed from one belt, and their gears out to one chest
TWO = """
module Gears box (0,0) (11,9) {
  port fe : in iron-plate @(0, 4, w)
  port g  : out iron-gear-wheel @(11, 4, e)
  m = Assembler<recipe=iron-gear-wheel> @(6, 4)
  box = Chest<storage> @(9, 1)
  net a: fe -> m
  net b: m -> g
  net c: m -> box
}
module Gears2 box (0,0) (11,9) {
  port fe : in iron-plate @(0, 4, w)
  port g  : out iron-gear-wheel @(11, 4, e)
  m = Assembler<recipe=iron-gear-wheel> @(6, 4)
  box = Chest<storage> @(9, 1)
  box2 = Chest<storage> @(1, 8)
  net a: fe -> m
  net b: m -> g
  net c: m -> box
}
src = Chest<requester, item=iron-plate, rate=1/s> @(0, 4)
NAME = KIND @(12, 0)
dst = Chest<storage> @(30, 4)
net fe: src -> NAME.fe
net g: NAME.g -> dst
"""


def two(name="gm", kind="Gears"):
    return TWO.replace("NAME", name).replace("KIND", kind)


class RenameTest(_Game):
    def nets(self, lay=None):
        lay = lay or self.layout()
        out = {}
        for e in lay.entities.values():
            if e.owner.startswith("~"):
                out.setdefault(e.owner[1:], []).append((e.name, *lay.xy(e), lay.dir(e)))
        return {n: sorted(v) for n, v in out.items()}

    def test_a_renamed_sealed_instance_keeps_every_route(self):
        self.build(two("gm"))
        before = self.nets()
        self.build(two("gm2"))
        txt = self.route_txt()
        self.assertIn("t: 0 routed", txt)
        self.assertIn("gm -> gm2", self.read("out/place.txt"))
        after = self.nets()
        self.assertEqual(sorted(after), sorted(n.replace("gm/", "gm2/") for n in before))
        for net, ents in before.items():
            self.assertEqual(after[net.replace("gm/", "gm2/")], ents, net)
        self.assertNotIn("no-route", self.read("out/report_checks.txt"))

    def test_a_renamed_plain_instance_keeps_its_nets(self):
        src = ("src = Chest<requester, item=iron-plate, rate=1/s> @(0, 2)\n"
               "NAME = Assembler<recipe=iron-gear-wheel> @(13, 3)\n"
               "dst = Chest<provider> @(28, 2)\nnet fe: src -> NAME\nnet g: NAME -> dst\n")
        self.build(src.replace("NAME", "gear"))
        before = self.nets()
        self.build(src.replace("NAME", "cog"))
        self.assertIn("t: 0 routed", self.route_txt())
        self.assertEqual(self.nets(), before)

    def test_a_module_swapped_for_one_with_the_same_frame_and_ports_keeps_its_outside_nets(self):
        self.build(two("mo", "Gears"))
        before = self.nets()
        self.build(two("mo", "Gears2"))                     # MOil -> MOil2
        txt = self.route_txt()
        self.assertNotIn("stale     fe:", txt)
        self.assertNotIn("stale     g:", txt)
        self.assertIn("kept      fe:", txt)
        self.assertIn("kept      g:", txt)
        after = self.nets()
        self.assertEqual(after["fe"], before["fe"])
        self.assertEqual(after["g"], before["g"])
        self.assertNotIn("no-route", self.read("out/report_checks.txt"))


def nets_of(lay):
    out = {}
    for e in lay.entities.values():
        if e.owner.startswith("~"):
            out.setdefault(e.owner[1:], []).append((e.name, *lay.xy(e), lay.dir(e)))
    return {n: sorted(v) for n, v in out.items()}


# -- R4: route --keep standing ------------------------------------------------------------------------
#: Gears with its ports on other tiles (a swap that moves them: not R1's same-port case)
MOVED = TWO.replace("module Gears2 box (0,0) (11,9) {\n  port fe : in iron-plate @(0, 4, w)\n"
                    "  port g  : out iron-gear-wheel @(11, 4, e)",
                    "module Gears2 box (0,0) (11,9) {\n  port fe : in iron-plate @(0, 7, w)\n"
                    "  port g  : out iron-gear-wheel @(11, 7, e)")


class KeepStandingTest(_Game):
    route_opts = "--keep standing"

    def test_a_stale_fluid_net_is_held_and_fails(self):
        moved = ANNEX.format(at=9, more=MORE)
        self.build(moved)
        self.build(ANNEX.format(at=3, more=""))
        before = self.carriers("crude_d")
        self.build(moved)
        txt = self.route_txt()
        self.assertIn("standing  crude_d: was its connection ann/crude moved", txt)
        self.assertIn("FAILED    crude_d: held (route --keep standing)", txt)
        self.assertNotIn("routed    crude_d", txt)
        self.assertEqual(self.carriers("crude_d"), before)
        self.assertIn("no-route t net crude_d", self.read("out/report_checks.txt"))
        # --again (fk build --reroute) lays it anew
        self.script("--keep standing --again crude_d")
        self.build()
        self.assertIn("routed    crude_d", self.route_txt())
        self.assertNotIn("no-route", self.read("out/report_checks.txt"))

    def test_a_module_that_moved_its_ports_gets_its_outside_nets_patched_not_laid_again(self):
        self.build(MOVED.replace("NAME", "mo").replace("KIND", "Gears"))
        before = nets_of(self.layout())
        self.build(MOVED.replace("NAME", "mo").replace("KIND", "Gears2"))
        txt = self.route_txt()
        self.assertNotIn("stale     fe:", txt)
        self.assertNotIn("routed    fe:", txt)
        self.assertNotIn("routed    g:", txt)
        self.assertIn("standing  fe: was mo changed kind", txt)
        # fe's consumer moved: patched to where it stands, what still serves kept
        self.assertIn("patched   fe:", txt)
        after = nets_of(self.layout())
        self.assertTrue(set(after["fe"]) & set(before["fe"]))
        # g's only driver moved: nothing of its route joins a driver now, so it stands and fails
        self.assertIn("FAILED    g: held (route --keep standing)", txt)
        self.assertEqual(after["g"], before["g"])
        checks = self.read("out/report_checks.txt")
        self.assertNotIn("no-route t net fe", checks)
        self.assertIn("no-route t net g", checks)

    def test_without_it_the_same_build_lays_them_again(self):
        self.script("")
        self.build(MOVED.replace("NAME", "mo").replace("KIND", "Gears"))
        self.build(MOVED.replace("NAME", "mo").replace("KIND", "Gears2"))
        self.assertIn("stale     fe: routed again: mo changed kind", self.route_txt())

    def test_a_bad_word_is_refused(self):
        self.script("--keep everything")
        self.write("t.fk", two())
        with self.assertRaises(fkbmod.FkbError):
            scriptmod.run_fkb(os.path.join(self.dir, "nauvis.build.fkb"), cat=CAT, echo=lambda _l: None, resume=False)



# -- R3: a new route never nudges a standing pole ----------------------------------------------------
#: two sealed gear modules (so cover power lays its poles by unit, then joins them with a last
#: pass over the top level), and a top-level feed for the second
POLES = two("gm").replace("gm = Gears @(12, 0)", "gm = Gears @(12, 0)\nhm = Gears @(44, 0)") + """
hsrc = Chest<requester, item=iron-plate, rate=1/s> @(34, 12)
net hfe: hsrc -> hm.fe
"""
#: v2's coal2_: a new net laid across the top level, beside the standing poles
COAL2 = POLES + """
c1 = Chest<requester, item=copper-plate, rate=1/s> @(2, 14)
c2 = Chest<storage> @(40, 16)
net cu: c1 -> c2
"""


class StandingPolesTest(_Game):
    plot = "70x30"
    cover = "cover power\n"

    def poles(self):
        lay = self.layout()
        return sorted((e.name, *lay.xy(e)) for e in lay.entities.values()
                      if e.owner == "power")

    def test_a_new_net_moves_no_standing_pole(self):
        self.build(POLES)
        before = self.poles()
        self.build(COAL2)
        after = self.poles()
        self.assertEqual(sorted(set(before) - set(after)), [])     # main: 3 of 10 moved
        self.assertGreater(len(after), len(before))                # the new chest is powered
        txt = self.read("out/cover_power.txt")
        # every one is kept as pinned: the top level's and, since 91-stage-cover, each unit's
        # own (they were laid again on their spots, and not counted)
        self.assertIn(f"{len(before)} kept where they stand", txt)
        self.assertNotIn("NO_POWER", self.read("out/report_checks.txt"))



# -- R5: a build on history names what it reused --------------------------------------------------
class HistoryTest(_Game):
    def test_a_build_on_history_names_what_it_reused(self):
        self.build(two("gm"))
        self.assertIn("t: reused   nothing: every net was laid this build", self.route_txt())
        # one more consumer of g: g is patched, fe stands, gm's insides stand
        more = two("gm").replace("net g: gm.g -> dst", "net g: gm.g -> dst, dst2") \
            + "dst2 = Chest<storage> @(30, 8)\n"
        self.build(more)
        txt = self.route_txt()
        self.assertIn("t: reused   4 routes as earlier builds laid them; 1 patched onto what "
                      "stood. A clean build (fk build --fresh)", txt)
        # the same source built clean reads none of it
        self.build(fresh=True)
        self.assertIn("t: reused   nothing: fk build --fresh reads no earlier build",
                      self.route_txt())

    def test_a_build_on_its_own_history_lays_what_a_clean_one_lays(self):
        self.build(two("gm"), fresh=True)
        clean = nets_of(self.layout())
        self.build()
        self.assertEqual(nets_of(self.layout()), clean)
        self.assertIn("t: 0 routed", self.route_txt())


if __name__ == "__main__":
    unittest.main()
