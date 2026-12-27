"""Terrain (SPEC part 20: Z1-Z4), with no game: the terrain file's data and text, the read from a
game through a scripted ``lua`` reply, and that no step reads a terrain file on its own.

The live read (the game's chunks, entities and tick the same after, a chunk not generated listed
as ungenerated) is ``tests/test_game_live_p26.py``
``test_Z1_Z2_a_terrain_read_gives_the_ground_in_cells_and_changes_nothing``.
"""
import ast
import os
import re
import tempfile
import unittest

from fk.report import Misuse
from fk.terrain import Terrain, dumps, load, loads, save
from fk.terrain import read as TR

def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FK = os.path.join(ROOT, "fk")


def sample():
    return Terrain("nauvis", (0, 0, 9, 9),
                   blocked={"water": {(1, 1), (2, 1), (3, 1), (5, 4)}, "deepwater": {(9, 9)}},
                   resources={"iron-ore": {(4, 4): 1200, (5, 5): 800}},
                   cliffs={(7, 0)}, trees={(0, 8), (2, 8)},
                   rocks={"big-rock": {(6, 6)}}, nests={"biter-spawner": {(8, 2)}},
                   ungenerated={(0, 9), (1, 9)})


class TerrainFile(unittest.TestCase):
    def test_Z1_the_file_holds_every_kind_of_ground_the_spec_names(self):
        text = dumps(sample())
        words = {line.split()[0] for line in text.splitlines()}
        self.assertEqual(words, {"terrain", "blocked", "resource", "cliff", "tree", "rock",
                                 "nest", "ungenerated"})

    def test_Z3_one_call_gives_the_contents_and_the_text_reads_back_the_same(self):
        t = sample()
        self.assertEqual(loads(dumps(t)), t)
        with tempfile.TemporaryDirectory() as d:
            p = save(t, os.path.join(d, "g.terrain"))
            self.assertEqual(load(p), t)
            with open(p, encoding="utf-8") as f:
                self.assertEqual(f.read(), dumps(t))

    def test_Z3_the_file_is_plain_text_a_player_reads(self):
        text = dumps(sample())
        self.assertTrue(text.startswith("terrain 1 nauvis 0,0,9,9\n"))
        self.assertIn("blocked water 1,1+3 5,4+1", text)
        self.assertIn("resource iron-ore 4,4=1200 5,5=800", text)
        self.assertIn("nest biter-spawner 8,2", text)
        text.encode("ascii")                                    # nothing but plain text

    def test_Z1_G1_every_position_written_is_a_whole_cell(self):
        text = dumps(sample())
        self.assertNotRegex(text, r"\d\.\d")
        for line in text.splitlines()[1:]:
            for tok in line.split()[1:]:
                if "," in tok:
                    self.assertRegex(tok, r"^-?\d+,-?\d+(\+\d+|=\d+)?$")

    def test_Z1_G1_a_fractional_position_in_a_file_is_refused_naming_the_line(self):
        for bad in ("terrain 1 nauvis 0,0,9,9\ntree 1.5,2\n",
                    "terrain 1 nauvis 0,0,9,9\nblocked water 0.5,1+2\n",
                    "terrain 1 nauvis 0,0.5,9,9\n",
                    "terrain 1 nauvis 0,0,9,9\nresource iron-ore 1,2.5=10\n"):
            with self.assertRaises(ValueError) as cm:
                loads(bad)
            self.assertIn("terrain line", str(cm.exception))

    def test_Z1_cells_are_held_as_whole_number_pairs(self):
        t = loads(dumps(sample()))
        cells = set(t.cliffs) | set(t.trees) | set(t.ungenerated)
        for group in (t.blocked, t.rocks, t.nests):
            for v in group.values():
                cells |= set(v)
        for v in t.resources.values():
            cells |= set(v)
        self.assertTrue(cells)
        for c in cells:
            self.assertEqual([type(v) for v in c], [int, int], c)

    def test_Z4_blocking_is_a_convenience_that_draws_no_conclusion(self):
        # the tiles that block, as the file lists them: nothing added from trees, rocks, ore
        t = sample()
        self.assertEqual(t.blocking(), frozenset({(1, 1), (2, 1), (3, 1), (5, 4), (9, 9)}))


class FakeGame:
    """``game.lua`` answering ``lua_read`` scripts: chunk (0, 0) generated, others not; a reply is
    built from ``items`` {kind: [line, ...]} and cut into slices of ``per`` items."""

    def __init__(self, items, per=1000):
        self.items, self.per, self.scripts = items, per, []

    def lua(self, script):
        self.scripts.append(script)
        m = re.search(r"local x0, y0, x1, y1 = (-?\d+), (-?\d+), ", script)
        cx, cy = int(m.group(1)) // 32, int(m.group(2)) // 32
        if (cx, cy) != (0, 0):
            return "ungenerated\n"
        kind = re.search(r'local kind, start, budget = "(\w+)", (\d+)', script)
        k, start = kind.group(1), int(kind.group(2))
        have = self.items.get(k, [])
        part = have[start:start + self.per]
        tail = "done" if start + self.per >= len(have) else f"next {start + self.per}"
        return "\n".join(["ok"] + part + [tail]) + "\n"


class ReadFromAGame(unittest.TestCase):
    ITEMS = {"blocked": ["water 3 4 2"],
             "resource": ["iron-ore 10.5000 11.5000 700", "copper-ore 12.5000 11.5000 50"],
             "cliff": ["20.0000 20.0000"],
             "tree": ["5.5000 6.5000", "5.9000 6.1000"],
             "rock": ["big-rock 8.5000 8.5000"],
             "nest": ["biter-spawner 25.5000 25.5000"]}

    def test_Z2_an_area_in_a_terrain_out_with_every_position_a_cell(self):
        g = FakeGame(self.ITEMS)
        t = TR.read_terrain(g, "0,0,40,31", surface="nauvis")
        self.assertIsInstance(t, Terrain)
        self.assertEqual(t.box, (0, 0, 40, 31))
        self.assertEqual(t.blocked, {"water": frozenset({(3, 4), (4, 4)})})
        self.assertEqual(t.resources, {"iron-ore": {(10, 11): 700}, "copper-ore": {(12, 11): 50}})
        self.assertEqual(t.trees, frozenset({(5, 6)}))
        self.assertEqual(t.rocks, {"big-rock": frozenset({(8, 8)})})
        self.assertEqual(t.nests, {"biter-spawner": frozenset({(25, 25)})})
        self.assertEqual(t.cliffs, frozenset({(20, 20)}))
        # Z1: the cells of the chunk not generated (x 32..40) are listed, and only they
        self.assertEqual(t.ungenerated, frozenset((x, y) for x in range(32, 41)
                                                  for y in range(0, 32)))

    def test_Z1_Z2_a_rock_is_every_cell_its_box_overlaps(self):
        """Z1 Z2: a huge rock off the grid; its cells are clipped to the box asked, and a file
        of centre cells alone still reads."""
        items = dict(self.ITEMS, rock=["huge-rock 8.5000 8.5000 7.0000 7.4000 10.0000 9.6000",
                                       "big-rock 30.9000 1.5000 29.9000 0.6000 31.9000 2.5000"])
        t = TR.read_terrain(FakeGame(items), (0, 0, 30, 31))
        self.assertEqual(t.rocks["huge-rock"],
                         frozenset((x, y) for x in (7, 8, 9) for y in (7, 8, 9)))
        self.assertEqual(t.rocks["big-rock"], frozenset((x, y) for x in (29, 30) for y in (0, 1, 2)))
        self.assertEqual(loads(dumps(t)).rocks, t.rocks)
        old = loads("terrain 1 nauvis 0,0,9,9\nrock huge-rock 4,4\n")
        self.assertEqual(old.rocks, {"huge-rock": frozenset({(4, 4)})})

    def test_Z2_a_long_answer_is_taken_in_slices_and_loses_nothing(self):
        items = dict(self.ITEMS, tree=[f"{x}.5000 1.5000" for x in range(30)])
        t = TR.read_terrain(FakeGame(items, per=7), (0, 0, 31, 31))
        self.assertEqual(t.trees, frozenset((x, 1) for x in range(30)))

    def test_Z2_the_read_asks_nothing_of_a_chunk_not_generated(self):
        g = FakeGame(self.ITEMS)
        TR.read_terrain(g, (40, 40, 50, 50))
        self.assertEqual(len(g.scripts), 1)          # one question: generated? no -> nothing more

    def test_Z2_the_lua_changes_nothing_and_generates_no_chunk(self):
        changing = ("create_entity", "set_tiles", "request_to_generate", "force_generate",
                    "destroy", "delete_chunk", "set_chunk_generated", ".insert", "teleport",
                    "order_deconstruction", "regenerate", "clear_items", "script.on_",
                    "game.tick_paused", "game.speed")
        for kind in TR.KINDS:
            code = TR.lua_read("nauvis", (0, 0, 31, 31), kind)
            for word in changing:
                self.assertNotIn(word, code, f"{kind}: {word}")
            self.assertLess(code.index("is_chunk_generated"), code.index("find_"))

    def test_Z2_a_bad_area_is_a_misuse(self):
        for bad in ("0,0,5", "a,b,c,d", (5, 0, 1, 1), "0.5,0,3,3"):
            with self.assertRaises(Misuse):
                TR.read_terrain(FakeGame({}), bad)


class NoStepReadsTerrain(unittest.TestCase):
    """Z4: no step reads a terrain file on its own. The modules that may import ``fk.terrain``
    are the package itself, ``fk.picture`` (V3 draws the ground), ``fk.api`` (Z3's one call)
    and ``fk.cli`` (``fk terrain read``)."""

    ALLOWED = ("fk/terrain/", "fk/picture/", "fk/api.py", "fk/cli.py")

    def importers(self):
        out = []
        for d, _sub, files in os.walk(FK):
            for fn in files:
                if not fn.endswith(".py"):
                    continue
                p = os.path.join(d, fn)
                rel = os.path.relpath(p, ROOT).replace(os.sep, "/")
                with open(p, encoding="utf-8") as f:
                    tree = ast.parse(f.read(), p)
                for node in ast.walk(tree):
                    names = []
                    if isinstance(node, ast.Import):
                        names = [a.name for a in node.names]
                    elif isinstance(node, ast.ImportFrom):
                        mod = node.module or ""
                        if node.level:
                            pkg = rel.split("/")[:-1]                   # the file's package
                            pkg = pkg[:len(pkg) - (node.level - 1)]
                            mod = ".".join(pkg + ([mod] if mod else []))
                        names = [mod] + [f"{mod}.{a.name}" for a in node.names]
                    if any(n == "fk.terrain" or n.startswith("fk.terrain.") for n in names):
                        out.append(rel)
        return sorted(set(out))

    def test_Z4_no_step_imports_the_terrain_package(self):
        bad = [p for p in self.importers() if not p.startswith(self.ALLOWED)]
        self.assertEqual(bad, [])

    def test_Z4_the_sweep_sees_an_import_where_there_is_one(self):
        self.assertIn("fk/api.py", self.importers())

    def test_Z4_Z5_the_router_and_covers_take_cells_not_a_terrain(self):
        import inspect
        from fk.router.options import Options
        fields = getattr(Options, "__dataclass_fields__", {})
        self.assertFalse([f for f in fields if "terrain" in f.lower()], fields)
        from fk import covers
        for name in dir(covers):
            fn = getattr(covers, name)
            if callable(fn) and name.startswith("cover"):
                params = inspect.signature(fn).parameters
                self.assertFalse([p for p in params if "terrain" in p.lower()], name)

    def test_Z4_a_terrain_file_beside_the_source_changes_no_step(self):
        """A terrain file in the design's folder is read by nothing: the route is the same with
        and without it."""
        from fk.layout import text as fkp_text
        from tests._judgekit import asks, cat, route
        from fk.design import elaborate
        src = ('import Chest from "machines.fk"\n'
               'module Src<item> box (0, 0) (0, 0) {\n  c = Chest @(0, 0)\n'
               '  port take: out $item @cells (0, 0)\n}\n'
               'module Dst<item> box (0, 0) (0, 0) {\n  c = Chest @(0, 0)\n'
               '  port fill: in $item @cells (0, 0)\n}\n'
               'a = Src<item=iron-plate> @(0, 0)\nb = Dst<item=iron-plate> @(6, 0)\n'
               'net n: a.take rate=1/s -> b.fill rate=1/s\n')
        wall = Terrain("nauvis", (-5, -5, 12, 5),
                       blocked={"water": {(x, y) for x in range(1, 6) for y in range(-5, 6)}},
                       resources={})
        places = []
        for with_file in (False, True):
            with tempfile.TemporaryDirectory() as d:
                p = os.path.join(d, "t.fk")
                with open(p, "w", encoding="utf-8") as f:
                    f.write(src)
                if with_file:
                    for name in ("t.terrain", "terrain.txt", "ground.terrain"):
                        save(wall, os.path.join(d, name))
                des = elaborate(p, catalog=cat())
                r = route(des, table=asks(des))
                places.append(fkp_text.dumps(r.layout, cat()))
        self.assertEqual(places[0], places[1])


if __name__ == "__main__":
    unittest.main()
