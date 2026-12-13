"""Writes ground.txt, the story's terrain file (Z1-Z3): the ground of a private game made by
setup.lua (the same file the plan runs at its start), read back with the toolkit's terrain
read. What the ground means for the factory is build.py's business (Z4).

    python story/ground.py [FOLDER]        # default C:\\fk\\.game\\story-ground

The game is a planner game of its own in FOLDER, started fresh, stopped after.
"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))                                   # the repo

from fk.api import start_planner                                            # noqa: E402
from fk.terrain.file import save                                           # noqa: E402
from fk.terrain.read import read_terrain                                   # noqa: E402

#: the box read: the whole factory, both fields and both smelters, with room around
FLOOR = (-70, -60, 130, 50)


def main(folder):
    shutil.rmtree(folder, ignore_errors=True)                  # a fresh map, made by setup.lua
    game = start_planner(folder)
    try:
        with open(os.path.join(HERE, "setup.lua"), encoding="utf-8") as f:
            print(game.lua(f.read()).strip(), flush=True)
        t = read_terrain(game, FLOOR)
    finally:
        game.stop()
    save(t, os.path.join(HERE, "ground.txt"))
    n = lambda g: sum(len(v) for v in g.values())          # noqa: E731
    print(f"ground.txt: {n(t.resources)} ore cells, {len(t.cliffs)} cliffs, "
          f"{n(t.blocked)} blocked cells, {len(t.ungenerated)} ungenerated cells")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else
                  os.path.join(os.path.dirname(HERE), ".game", "story-ground")))
