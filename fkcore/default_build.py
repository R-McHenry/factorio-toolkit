"""The default build (SPEC B5): what ``fk build`` runs in a game folder that has no build script
of its own. Copy it beside the game's source as ``<surface>.build.py`` and change it.

    fk build nauvis.build.py [--fresh]      # under fk build: saved steps, progress, the verdict
    python nauvis.build.py GAME [--fresh]   # the same calls, nothing saved or said

Each step takes the step data the one before returned (``d``) and returns new step data: the
script holds it, may look at it or change it, and passes it on (``fkcore.build``). The build
reads source files and writes layouts (SPEC B2): ``fk diff`` and ``fk apply`` hold the layout it
wrote against a game.
"""
import os
import sys

from fkcore.build import *  # noqa: F403 - the steps


def build(game, fresh=False):
    # unread: what "any" takes where no stock was read (out/avail.json): a run reads it before
    # its first build, so this holds only in a lab or a copy of a game folder without out/
    d = read_surface(game, "nauvis", fresh=fresh,
                     unread={"hand": "fast-inserter", "pole": "medium-electric-pole"})
    d = read_terrain(d, "map")            # the bare world: ore, water, cliffs
    d = run_models(d)
    d = elaborate(d)                      # the source -> netlists and their checks
    d = size(d)                           # n=auto rows: the fewest machines for the targets
    d = report_rates(d)                   # the nominal rate model, asserts, targets
    d = asks(d)                           # the ask table: a figure for each connection
    d = place(d)                          # every instance by its @(x, y) hint
    d = stock(d, "before_route")
    # keep every route that still fits and route the rest; a net that fails keeps the route
    # that stood; hands of the lowest kind the network can build; ribbon tunnels yellow
    d = route(d, only="stale", retry_failed="changed", failed="keep", effort="normal",
              hand="any", ug="yellow")
    # each short hand raised only where the flow needs it, to the kinds allowed
    d = hands(d, "minimize", allow=["inserter", "fast-inserter", "bulk-inserter"])
    d = tier(d, "minimize", allow=["yellow"])     # the belt tier of each lane
    d = judge(d)                          # the routes against the ask table: the verdict
    d = cover_robots(d, "logistic")       # roboports over the logistic chests (before power)
    d = cover_power(d, pole="any")        # poles the network can build
    d = stock(d, "after_cover")
    d = floorplan(d)                      # the plots composed: one owner of every tile
    d = checks(d)                         # every check of DEFAULT_CHECKS, and the build's own
    d = write_layout(d)                   # the .fkp files: the design the next build keeps to
    report_rates(d, later=True)           # again, routed: a report, never a stop
    return d


if __name__ == "__main__":
    game = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
    build(game, fresh="--fresh" in sys.argv[2:])
