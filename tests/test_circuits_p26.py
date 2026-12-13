"""Y15 without a game: nothing reacts in the game after a write to keep the wires right.

Nothing the toolkit puts in a game registers a handler that could react to a write: the planner's
scenario registers only its start-up, the Lua each write sends registers nothing, and generic Lua
that would register one is refused. (The game half of Y15 and Y16 is in
tests\\test_game_live_p26.py.)
"""
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HANDLER = re.compile(r"script\s*\.\s*(on_\w+)|commands\s*\.\s*add_command")


def lua_files(*parts):
    folder = os.path.join(ROOT, "fk", *parts)
    for d, _dirs, files in os.walk(folder):
        for f in files:
            if f.endswith(".lua"):
                yield os.path.join(d, f)


class NothingReacts(unittest.TestCase):

    def test_Y15_the_planner_scenario_registers_only_its_start_up(self):
        """Y15, X15: the planner game's scenario registers on_init and on_configuration_changed
        and no event a write could raise."""
        found = set()
        for p in lua_files("planner", "scenario", "fk-planner"):
            with open(p, encoding="utf-8") as f:
                for m in HANDLER.finditer(f.read()):
                    found.add(m.group(1) or "add_command")
        self.assertEqual(found, {"on_init", "on_configuration_changed"})

    def test_Y15_no_write_sends_lua_that_registers_a_handler(self):
        """Y15: the Lua of every write and read (fk\\game\\lua) registers no handler and no
        command, so nothing stays behind in the game to change wires after a write."""
        files = list(lua_files("game", "lua"))
        self.assertTrue(files)
        for p in files:
            with open(p, encoding="utf-8") as f:
                self.assertIsNone(HANDLER.search(f.read()), p)

    def test_Y15_X15_generic_lua_that_would_react_is_refused(self):
        """Y15, X15: ``write.lua`` refuses text that registers a handler (it could rewire poles
        after a write); the fake game is never called."""
        from fk.game import write as gwrite
        from fk.report import Misuse

        class Game:
            def lua(self, code):
                raise AssertionError("sent to the game")
        for code in ("script.on_event(defines.events.on_built_entity, function() end)",
                     "script.on_nth_tick(60, function() end)",
                     "commands.add_command('x', '', function() end)"):
            with self.assertRaises(Misuse, msg=code):
                gwrite.lua(Game(), code)


if __name__ == "__main__":
    unittest.main()
