"""The default compile (B5): what ``fk compile`` runs when there is no script. An ordinary shipped
script, short enough to read and copy: copy it beside your source and change it.

    fk compile factory.fk             # this script, on factory.fk
    python default_compile.py factory.fk
"""
import os
import sys

from fk.api import *  # noqa: F401,F403 - the steps


def compile(source, out=None):
    # the force (F2): `fk compile --research none|all|NAME,...` states it; this compile assumes none
    if force_stated() is None:
        raise NoForce("the default compile needs the force's research: run "
                      "`fk compile SOURCE.fk --research none|all|NAME,NAME`",
                      advice="fk compile " + os.path.basename(source) + " --research none")
    # --out of `fk compile` when there is one, else `out` beside the source
    out = out or out_dir(os.path.join(os.path.dirname(os.path.abspath(source)), "out"))
    name = os.path.splitext(os.path.basename(source))[0]
    committed = os.path.join(out, name + ".fkp")

    d = elaborate(source)                         # the source -> the design
    t = asks(d)                                   # a figure for each connection (P1)
    standing = standing_layout(d, committed)      # the design's entities and the routes that stand
    tracks = lay_tracks(d, standing)              # the rails first: belts go round and under them
    p = plan_routes(d, tracks.layout, t)          # decide what stands, grows, or routes fresh
    r = route(d, p.layout, t, plan=p)             # default effort: inserters only (P2)
    lay = r.layout
    j = judge(d, lay, t, routed=r, options=Options())   # the verdict, under the default effort
    w = place_wires(d, lay)                         # the written wires
    lay = w.layout
    own = [k for k, e in lay.entities.items() if e.name == "roboport"]
    robots = place_roboports(lay, "logistic", standing=own)     # roboports over the logistic chests the design's own do not reach
    lay = merge(lay, robots.layout)
    power = place_poles(lay, ids=power_ids(d, lay),   # one network for each power net id,
                        switches=power_switches(d))  # wired to its side of each switch (Q12)
    lay = merge(lay, power.layout)
    checks(d, lay)                                # every shipped check
    write_layout(lay, committed)
    return j


if __name__ == "__main__":
    compile(sys.argv[1])
