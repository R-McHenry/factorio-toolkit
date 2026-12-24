"""W1: a game is written only by the paste and the named calls of part 18 (X10 to X14).

Two checks. In the source: the Lua that changes a game's world (creating, destroying, ordering
out or upgrading an entity, inserting items, wiring, research) is found only in
``fk/game/write.py`` and the Lua files it sends, and in the library's Lua files that only the
generic call (X14) runs; every other module that holds a part-18 game
sends no such Lua, and the planner's play calls ``fk.game.write`` for each of its actions. On a
fake game: a read, a comparison and the views send only Lua that changes nothing, and each
write call logs itself (X16), so a write never goes unseen.

The oracle (part O) and the picture viewer build their own private measuring or viewing games,
which are not a game of part 18; they are left out of the source check (decided: NOTES).
"""
import os
import re
import unittest

from fk.game import read as R, write as W, compare as Cm, views as V
from fk.geom import Node
from fk.layout import Layout
from tests import _fake_link as F
from tests.test_game_read import at, CAT

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fk")

#: Lua that changes the world of a game
WRITES = re.compile(r"create_entity|order_deconstruction|cancel_deconstruction|order_upgrade|"
                    r"\.destroy\(|\.die\(|build_blueprint|build_from_cursor|\.revive\(|"
                    r"\.insert\{|connect_to\(|disconnect_from\(|add_research|\.mine\{|"
                    r"set_tiles\(|\.direction\s*=|(?<!gwrite)\.set_recipe\(")

#: where world-changing Lua may stand: the write module and the Lua it sends
ALLOWED = {"game/write.py", "game/lua/paste.lua", "game/lua/remove.lua",
           "game/lua/paste_entity.lua", "game/lua/edit.lua", "game/lua/carry.lua",
           "game/lua/research.lua", "game/lua/foundation.lua"}
#: the Lua of the one read, which has the game write a blueprint into an inventory of its own
READS = ("game/lua/read.lua", "game/lua/said.lua")
#: Lua files of the library, run only by the generic Lua call (X14: `game --file`, the kickoff),
#: which W1 names: the kit, the spider's calls, the platform's calls
X14_FILES = ("library/kit/", "library/spider.lua", "library/platform.lua", "library/train.lua")
#: private games that are not a game of part 18 (the oracle's stand-in, the picture viewer),
#: and the planner's own scenario (its map before the first tick)
PRIVATE = ("oracle/", "picture/", "planner/scenario/")


def sources():
    for d, dirs, names in os.walk(ROOT):
        dirs[:] = [x for x in dirs if x not in ("__pycache__", "data", "target")]
        for n in names:
            if n.endswith((".py", ".lua")):
                p = os.path.join(d, n)
                yield os.path.relpath(p, ROOT).replace(os.sep, "/"), p


def scene():
    return F.dump(at("wooden-chest", (0, 0)), at("inserter", (1, 0), 4),
                  at("transport-belt", (2, 0), 4), tick=1234)


class Source(unittest.TestCase):

    def test_W1_world_writing_lua_stands_only_in_the_write_module(self):
        bad = []
        for rel, path in sources():
            if rel in ALLOWED or rel.startswith(PRIVATE) or rel.startswith(X14_FILES):
                continue
            with open(path, encoding="utf-8") as f:
                for n, line in enumerate(f, 1):
                    if WRITES.search(line) and not _harmless(rel, line):
                        bad.append(f"{rel}:{n}: {line.strip()}")
        self.assertEqual(bad, [])

    def test_W1_the_read_lua_writes_only_its_own_script_inventory(self):
        for name in READS:
            with open(os.path.join(ROOT, *name.split("/")), encoding="utf-8") as f:
                text = f.read()
            lines = [ln for ln in text.splitlines() if WRITES.search(ln)]
            self.assertTrue(lines)
            self.assertTrue(all(re.match(r"\s*inv\.", ln) for ln in lines), lines)
            self.assertIn("game.create_inventory", text)

    def test_W1_the_play_writes_through_fk_game_write(self):
        with open(os.path.join(ROOT, "planner", "play.py"), encoding="utf-8") as f:
            text = f.read()
        self.assertIn("gwrite.", text)
        for call in re.findall(r"(?<![\w.])game\.lua\(", text):
            self.fail(f"play sends Lua of its own: {call}")


def _harmless(rel, line):
    """A line that names a write verb without sending it: Python docstrings and comments of
    fk.game that describe the write calls, and the read's own script inventory."""
    s = line.strip()
    if rel in READS and s.startswith("inv."):
        return True
    if rel.endswith(".py") and (s.startswith("#") or "``" in s or s.startswith('"""')):
        return True
    return False


class Calls(unittest.TestCase):

    def game(self, **kw):
        g = F.FakeGame(**kw)
        self.addCleanup(g.cleanup)
        return g

    def test_W1_a_read_a_compare_and_the_views_send_no_write(self):
        g = self.game(dump=scene())
        rd = R.read(g, (0, 0, 5, 5), catalog=CAT)
        lay = Layout(name="w", node=Node("w"))
        lay = lay.with_entities(add=[lay.entity("s/c", "wooden-chest", 0, 0, None, ())])
        Cm.compare(rd, lay, catalog=CAT)
        V.census(rd, lay, catalog=CAT)
        V.inspect(rd, lay)
        self.assertTrue(g.sent)
        for code in g.sent:
            body = re.sub(r"\binv\.(insert\{|destroy\()", "", code)      # the read's own inventory
            self.assertIsNone(WRITES.search(body), code[:200])
        self.assertEqual(g.log_rows(), [])          # no write was logged: none was made

    def test_W1_X16_every_named_call_is_logged_with_its_name(self):
        g = self.game()
        W.turn(g, (0, 0), "inserter", 4)
        W.set_recipe(g, (0, 0), "assembling-machine-1", "iron-gear-wheel")
        W.upgrade(g, (0, 0), "transport-belt", "fast-transport-belt")
        W.add_wire(g, ((0, 0), "wooden-chest"), ((3, 0), "wooden-chest"), "red")
        W.cut_wire(g, ((0, 0), "wooden-chest"), ((3, 0), "wooden-chest"), "red")
        self.assertEqual([r["call"] for r in g.log_rows()],
                         ["turn", "recipe", "upgrade", "wire", "cut"])
        for code in g.sent_of("edit"):
            self.assertIn("-- The named free actions", code)


if __name__ == "__main__":
    unittest.main()
