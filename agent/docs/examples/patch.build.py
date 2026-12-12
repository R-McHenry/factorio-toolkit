"""patch.build.py: the steps ore-patch.fk and mixed-patch.fk need (EXAMPLES.md chapter 3): the
terrain the surface names, then size and place. In a run the template's nauvis.build.py has the
same steps (read_terrain(d, "map"): name the fixture game\\map.terrain.json, or change the call)
and `fk build` runs them."""
import sys

from fkcore.build import *  # noqa: F403 - the steps


def build(game):
    d = read_surface(game, "nauvis",
                     unread={"hand": "fast-inserter", "pole": "medium-electric-pole"})
    d = read_terrain(d, "patch")
    d = elaborate(d)
    d = size(d)
    return place(d)


if __name__ == "__main__":
    build(sys.argv[1])
