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

from fkcore import fkp, power, robots, script, stage

STOP_ON = ("malformed", "no-destination", "cannot-carry", "by-hand")
SIZED = True
GAME = ("diff --scope stale", "report_bom --stock live", "apply --scope stale")

MEDIUM = ("medium-electric-pole",)
FACTORY = "world"
#: (name, cut): each stage holds more than the one before; the last holds everything
STAGES = [
    ("s1-smelt", dict(without=("gears", "box"), cells={"fur": 1})),
    ("s2-gears", dict(cells={"fur": 1})),
    ("s3-full", dict()),
]


def lay_stages(b):
    lay, flat = b.layouts[FACTORY], b.flats[FACTORY]
    lay = lay.with_([], without=[k for k in lay.entities if k.startswith(("power/", "robots/"))])
    plant = [k for k, e in lay.entities.items()
             if k.startswith("plant/") and e.name.endswith("electric-pole")]
    out = os.path.join(b.root, "out", "stages")
    os.makedirs(out, exist_ok=True)
    grid = []                                    # the poles and roboports laid so far
    covers = {}
    last, before = lay, {}
    for name, how in STAGES:
        st = stage.cut(lay, flat, b.cat, **how)
        for key, why in st.starved:
            b.say(f"{name}: starved {key}: {why}")
        for key, why in st.trees:
            b.say(f"{name}: fluid tree {key}: {why}")
        here = st.layout.with_(grid)             # an earlier stage's grid stands in this one
        here.covers.update(covers)
        rp = robots.ports(here, b.cat, mode="logistic")
        here = here.with_(rp)
        got = power.poles(here, b.cat, kinds=MEDIUM, roots=plant)
        if got.unpowered:
            key, why = got.unpowered[0]
            b.stop(f"{name}: {len(got.unpowered)} unpowered, first {key}: {why}")
        here = here.with_(got)
        grid += list(rp.new) + list(got.new)
        covers.update({k: c for k, c in here.covers.items() if k in ("power", "robots")})
        fkp.save(here, os.path.join(out, f"{name}.fkp"), b.cat)
        more = {k: n - before.get(k, 0) for k, n in st.bill.items() if n > before.get(k, 0)}
        b.say(f"{name}: {st.counts['built']} rows built, {st.counts['rows']} cut (dnp), "
              f"{len(st.left_out)} left out; builds {more or 'nothing'} more than the stage "
              f"before, and roboports {rp.bill or 'none'}, poles {got.bill or 'none'} more")
        last, before = here, st.bill
    b.take(layouts={FACTORY: last})


def build(b):
    b.unread(hand="fast-inserter", pole="medium-electric-pole")
    b.read_surface("nauvis")
    b.read_terrain("map")
    b.run_models(stale=True)
    b.elaborate()
    b.size()
    b.report_rates()
    b.asks()
    b.place(keep="pinned")
    b.route(only="stale", retry_failed="changed", failed="keep", effort="normal", hand="any",
            ug="yellow")
    b.hands("minimize", allow="inserter,fast-inserter,bulk-inserter")
    b.tier("minimize", allow="yellow")
    b.judge()
    lay_stages(b)
    b.floorplan()
    b.checks()
    b.write_layout()


if __name__ == "__main__":
    import sys
    code, _ctx = script.run(build, sys.argv[1], stop_on=STOP_ON, sized=SIZED,
                            name=__file__)
    sys.exit(code)
