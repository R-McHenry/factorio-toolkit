"""build-stages.py: the default build routed once, then cut into stages by the script's own calls
(TOOLKIT.md, "Stages as a cut"). Each stage is one ``stage.cut`` of the routed layout: every row
at its place under its key, the parts the stage does not hold yet ``dnp=1``; its roboports and
poles are laid by ``robots.ports`` and ``power.poles``, an earlier stage's kept as they stand.
The grid is laid anew each build, stage by stage (a build does not carry the last build's
poles and roboports over; any the routed layout holds are taken out first): the same design
gives the same grid under the same keys.
Each stage is written as a plain ``.fkp`` file, out\\stages\\<name>.fkp (``fkp.save``); the last
stage is the whole design, which ``write_layout`` commits as ever.

Copy it into the game folder and run `fk build build-stages.py`. STAGES is this script's plan,
written for a small smelting factory east of the kit (the names are world.fk's instances): edit
it for your own design."""
import os
import sys

from fkcore import fkp, power, robots, stage
from fkcore.build import *  # noqa: F403 - the steps

MEDIUM = ("medium-electric-pole",)
FACTORY = "world"
#: (name, cut): each stage holds more than the one before; the last holds everything
STAGES = [
    ("s1-smelt", dict(without=("gears", "box"), cells={"fur": 1})),
    ("s2-gears", dict(cells={"fur": 1})),
    ("s3-full", dict()),
]


def lay_stages(d):
    """Each stage cut from the routed layout, its grid laid, written. -> the draft with the last
    stage (the whole design) taken."""
    lay, flat = d.layouts[FACTORY], d.flats[FACTORY]
    lay = lay.with_([], without=[k for k in lay.entities if k.startswith(("power/", "robots/"))])
    plant = [k for k, e in lay.entities.items()
             if k.startswith("plant/") and e.name.endswith("electric-pole")]
    out = os.path.join(d.root, "out", "stages")
    os.makedirs(out, exist_ok=True)
    grid = []                                    # the poles and roboports laid so far
    covers = {}
    last, before = lay, {}
    for name, how in STAGES:
        st = stage.cut(lay, flat, d.cat, **how)
        for key, why in st.starved:
            say(f"{name}: starved {key}: {why}")
        for key, why in st.trees:
            say(f"{name}: fluid tree {key}: {why}")
        here = st.layout.with_(grid)             # an earlier stage's grid stands in this one
        here.covers.update(covers)
        rp = robots.ports(here, d.cat, mode="logistic")
        here = here.with_(rp)
        got = power.poles(here, d.cat, kinds=MEDIUM, roots=plant)
        if got.unpowered:
            key, why = got.unpowered[0]
            stop(d, f"{name}: {len(got.unpowered)} unpowered, first {key}: {why}")
        here = here.with_(got)
        grid += list(rp.new) + list(got.new)
        covers.update({k: c for k, c in here.covers.items() if k in ("power", "robots")})
        fkp.save(here, os.path.join(out, f"{name}.fkp"), d.cat)
        more = {k: n - before.get(k, 0) for k, n in st.bill.items() if n > before.get(k, 0)}
        say(f"{name}: {st.counts['built']} rows built, {st.counts['rows']} cut (dnp), "
            f"{len(st.left_out)} left out; builds {more or 'nothing'} more than the stage "
            f"before, and roboports {rp.bill or 'none'}, poles {got.bill or 'none'} more")
        last, before = here, st.bill
    return take(d, layouts={FACTORY: last})


def build(game):
    d = read_surface(game, "nauvis",
                     unread={"hand": "fast-inserter", "pole": "medium-electric-pole"})
    d = stop_on(d, "no-destination", "cannot-carry")
    d = read_terrain(d, "map")
    d = run_models(d)
    d = elaborate(d)
    d = size(d)
    d = report_rates(d)
    d = asks(d)
    d = place(d)
    d = route(d, only="stale", retry_failed="changed", failed="keep", effort="normal",
              hand="any", ug="yellow")
    d = hands(d, "minimize", allow=["inserter", "fast-inserter", "bulk-inserter"])
    d = tier(d, "minimize", allow=["yellow"])
    d = judge(d)
    d = lay_stages(d)
    d = floorplan(d)
    d = checks(d)
    return write_layout(d)


if __name__ == "__main__":
    build(sys.argv[1])
