"""The default build (B5): what ``fk build`` runs when there is no script. An ordinary shipped
script, short enough to read and copy: copy it beside your source and change it.

    fk build factory.fk             # this script, on factory.fk
    python default_build.py factory.fk
"""
import os
import sys

from fk.api import *  # noqa: F401,F403 - the steps


def build(source, out=None):
    # the force (F2): `fk build --research none|all|NAME,...` states it; this build assumes none
    if force_stated() is None:
        raise NoForce("the default build needs the force's research: run "
                      "`fk build SOURCE.fk --research none|all|NAME,NAME`",
                      advice="fk build " + os.path.basename(source) + " --research none")
    # --out of `fk build` when there is one, else `out` beside the source
    out = out or out_dir(os.path.join(os.path.dirname(os.path.abspath(source)), "out"))
    name = os.path.splitext(os.path.basename(source))[0]
    committed = os.path.join(out, name + ".fkp")

    d = elaborate(source)                         # the source -> the design
    t = asks(d)                                   # a figure for each connection (P1)
    standing = standing_layout(d, committed)      # the design's entities and the routes that stand
    p = plan_routes(d, standing, t)               # decide what stands, grows, or routes fresh
    r = route(d, p.layout, t, plan=p)             # default effort: inserters only (P2)
    lay = r.layout
    j = judge(d, lay, t, routed=r, options=Options())   # the verdict, under the default effort
    w = place_wires(d, lay)                         # the written wires
    lay = w.layout
    robots = place_roboports(lay, "logistic")        # roboports over the logistic chests
    lay = merge(lay, robots.layout)
    power = place_poles(lay, ids=power_ids(d, lay),   # one network for each power net id,
                        switches=power_switches(d))  # wired to its side of each switch (Q12)
    lay = merge(lay, power.layout)
    checks(d, lay)                                # every shipped check
    write_layout(lay, committed)
    return j


if __name__ == "__main__":
    build(sys.argv[1])
