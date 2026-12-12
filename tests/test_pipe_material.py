"""3.0, the pipe material (Rory, 2026-11-02: "the ability to choose material for pipes. this run
would benefit from mostly using copper pipes"): ``route --pipe`` names a material or a pipe entity,
and the pack's ``pipe`` is the default (Sea Block: copper). The base game lays iron pipes."""
import os
import shutil
import tempfile
import unittest

from fkcore import fluid_route
from fkcore import build as B, buildrun
from fkcore import pack as packmod
from fkcore.catalog import Catalog

LIQ = """module Liq box (0,0) (29,11) {
  p  = OffshorePump @(0, 5, rot 3)
  l  = Machine<entity=angels-liquifier, recipe=angels-water-mineralized> @(22, 5, rot 1)
  net w: p -> l
}
h = Liq @(2, 2)
"""


class PipeTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fkpipe-")
        self.addCleanup(shutil.rmtree, self.dir, True)
        old = os.environ.get("FK_PACK")
        self.addCleanup(lambda: os.environ.pop("FK_PACK", None) if old is None
                        else os.environ.__setitem__("FK_PACK", old))
        os.environ["FK_PACK"] = "seablock"
        for name, text in (("t.fk", LIQ),
                           ("nauvis.surface", "surface nauvis\nterrain none\n"
                                              "place t = t origin 0,0 rot 0 box 0,0 39,29\n")):
            with open(os.path.join(self.dir, name), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)

    @staticmethod
    def cat():
        return Catalog.load(packmod.path("catalog.json"))      # the pack's, whatever was imported

    def route(self, pipe=""):
        cat = self.cat()

        def steps_(game):
            d = B.read_surface(game, "nauvis", cat=cat,
                               unread={"hand": "fast-inserter", "pole": "medium-electric-pole"})
            d = B.read_terrain(d, "none")
            d = B.elaborate(d, sized=False)
            d = B.place(d)
            d = B.route(d, only="stale", ug="yellow", pipe=pipe)
            return B.write_layout(d)
        got = buildrun.call(steps_, self.dir, echo=lambda _l: None, resume=False)
        self.assertEqual(got.code, 0, got.lines())
        return {e.name for e in got.value.layouts["t"].entities.values() if e.owner == "~h/w"}

    def test_sea_block_lays_copper(self):
        names = self.route()
        self.assertTrue(names)
        self.assertLessEqual(names, {"bob-copper-pipe", "bob-copper-pipe-to-ground"})

    def test_a_material_by_name(self):
        self.assertLessEqual(self.route("stone"), {"sb-stone-pipe",
                                                          "sb-stone-pipe-to-ground"})

    def test_iron_by_name(self):
        # (a second build would keep the first one's pipes: a route that stands keeps them)
        self.assertLessEqual(self.route("iron"), {"pipe", "pipe-to-ground"})

    def test_material_words(self):
        cat = self.cat()
        self.assertEqual(fluid_route.material("bob-copper-pipe", cat),
                         ("bob-copper-pipe", "bob-copper-pipe-to-ground"))
        self.assertEqual(fluid_route.material("", cat),
                         ("bob-copper-pipe", "bob-copper-pipe-to-ground"))
        with self.assertRaises(ValueError):
            fluid_route.material("cheese", cat)

    def test_the_base_game_lays_iron(self):
        os.environ.pop("FK_PACK", None)
        self.assertEqual(fluid_route.material("", Catalog.load()), ("pipe", "pipe-to-ground"))


if __name__ == "__main__":
    unittest.main()
