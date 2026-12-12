"""The default build, as a script (SPEC B5): the steps ``fk build`` runs, in order, with the
options it runs them with. Copy it beside a game's source and change it; ``fkcore.script``
says what a ``Build`` is and what each call takes.

    python -m fkcore.default_build GAME_FOLDER

The build reads source files and writes layouts (SPEC B2): ``fk diff`` and ``fk apply`` hold
the layout it wrote against a game.
"""
from fkcore import script

#: the findings that stop the build (SPEC J6): source that does not parse or elaborate, and a
#: layout the writer refuses. Every other finding is reported and the build goes on; a script
#: of your own names more codes here
STOP_ON = ("malformed",)


def build(b):
    # what any takes where no stock was read (out/avail.json): a run reads it before its first
    # build, so this holds only in a lab or a copy of a game folder without out/
    b.unread(hand="fast-inserter", pole="medium-electric-pole")
    b.read_surface("nauvis")              # the surface file: factories, plots, claims, policy
    b.read_terrain("map")                 # the bare world: ore, water, cliffs
    b.run_models(stale=True)
    b.elaborate()                         # the source -> netlists and their checks
    b.size()                              # n=auto rows: the fewest machines for the targets
    b.report_rates()                      # the nominal rate model, asserts, targets
    b.asks()                              # the ask table: a figure for each connection of each net
    b.place(keep="pinned")                # every instance by its @(x, y) hint
    b.stock("before_route")
    # keep every route that still fits and route the rest; a net that fails keeps the route
    # that stood; hands of the lowest kind the network can build; ribbon tunnels of the belt
    # tiers the tier step allows (yellow)
    b.route(only="stale", retry_failed="changed", failed="keep", effort="normal", hand="any",
            ug="yellow")
    # each short hand raised only where the flow needs it, to the kinds allowed
    b.hands("minimize", allow="inserter,fast-inserter,bulk-inserter")
    b.tier("minimize", allow="yellow")    # the belt tier of each lane
    b.judge()                             # the routes against the table; the verdict line
    b.cover_robots()                      # roboports over the logistic chests (before power)
    b.cover_power(pole="any")             # poles the network can build
    b.stock("after_cover")
    b.floorplan()                         # the plots composed: one owner of every tile
    b.checks()                            # steps.DEFAULT_CHECKS, and what b.find added
    b.write_layout()                      # the .fkp files: the design the next build keeps to
    b.stop_on(*STOP_ON)
    b.report_rates(later=True)            # again, routed: the lanes and inserters as laid


if __name__ == "__main__":
    import sys
    code, _b = script.run(build, sys.argv[1], name="default_build.py", stop_on=STOP_ON)
    sys.exit(code)
