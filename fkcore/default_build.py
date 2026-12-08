"""The default build, as a script (SPEC B5): the steps ``fk build`` runs, in order, with the
options it runs them with. Copy it beside a game's source and change it; ``fkcore.script``
says what a ``Build`` is and what each call takes.

    python -m fkcore.default_build GAME_FOLDER

``kickoff/template/game/nauvis.build.fkb`` is the same build as a ``.fkb`` file; a test holds
the two equal (``fkcore.script.calls``).
"""
from fkcore import script

#: the findings that stop the build: malformed data; a maker whose product reaches no sink; a
#: machine on a net whose items it takes none of; a paste over something changed by hand
STOP_ON = ("malformed", "no-destination", "cannot-carry", "by-hand")


def build(b):
    b.read_surface("nauvis")              # the surface file: factories, plots, claims, policy
    b.read_terrain("map")                 # the bare world: ore, water, cliffs
    b.run_models(stale=True)
    b.elaborate()                         # the source -> netlists and their checks
    b.size()                              # n=auto rows: the fewest machines for the targets
    b.report_rates()                      # the nominal rate model, asserts, targets
    b.asks()                              # the ask table: a figure for each end of each net
    b.place(keep="pinned")                # every instance by its @(x, y) hint
    b.stock("before_route")
    # keep every route that still fits and route the rest; a net that fails keeps the route
    # that stood; hands of the lowest kind the network can build
    b.route(only="stale", retry_failed="changed", failed="keep", effort="normal", hand="any")
    b.hands("minimize")                   # each short hand raised only where the flow needs it
    b.tier("minimize", allow="yellow")    # the belt tier of each lane
    b.judge()                             # the routes against the table; the verdict line
    b.cover_robots()                      # roboports over the logistic chests (before power)
    b.cover_power(pole="any")             # poles the network can build
    b.stock("after_cover")
    b.floorplan()                         # the plots composed: one owner of every tile
    b.checks()                            # steps.DEFAULT_CHECKS, and what b.find added
    b.diff(scope="stale")                 # what stands in the game, against the design
    b.report_bom(stock="live")            # still to build, against the network's stock
    b.write_layout()                      # the .fkp files: the design the next build keeps to
    b.apply(scope="stale")                # the paste
    b.stop_on(*STOP_ON)
    b.report_rates(later=True)            # again, routed: the lanes and inserters as laid


if __name__ == "__main__":
    import sys
    code, _ctx = script.run(build, sys.argv[1], name="default_build.py", stop_on=STOP_ON)
    sys.exit(code)
