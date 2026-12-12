"""build-power.py: the default build, with roboports and poles laid by the script's own calls
in place of the `cover robots` and `cover power` steps (TOOLKIT.md, "Power and roboports as
tools"). Copy it into the game folder and run `fk build build-power.py`."""
from fkcore import power, robots, script, stock

STOP_ON = ("malformed", "no-destination", "cannot-carry", "by-hand")
SIZED = True
#: the game lines, run after build(b) on the layout it wrote (fk build, fk apply)
GAME = ("diff --scope stale", "report_bom --stock live", "apply --scope stale")

MEDIUM, SMALL = ("medium-electric-pole",), ("small-electric-pole",)


def lay_power(b):
    """Roboports for the chests, then poles joined to the plant's: medium ones, or small ones
    where the stock is short of medium (this script's policy)."""
    have = stock.read(b.root)
    done = {}
    for factory, lay in b.layouts.items():
        rp = robots.ports(lay, b.cat, mode="logistic")
        for key, why in rp.uncovered:
            b.say(f"{factory}: no roboport reaches {key}: {why}")
        lay = lay.with_(rp)
        plant = [k for k, e in lay.entities.items()
                 if k.startswith("plant/") and e.name.endswith("electric-pole")]
        got = power.poles(lay, b.cat, kinds=MEDIUM, roots=plant)
        if got.unpowered:
            key, why = got.unpowered[0]
            b.stop(f"{factory}: {len(got.unpowered)} unpowered, first {key}: {why}")
        short = stock.short(got.bill, have)
        b.say(f"{factory}: roboports {rp.bill}; poles {got.bill}, short {short or 'nothing'} "
              f"({'no stock read' if have is None else have.where()})")
        if short:
            small = power.poles(lay, b.cat, kinds=SMALL, roots=plant)
            b.say(f"{factory}: small poles instead: {small.bill}, "
                  f"short {stock.short(small.bill, have) or 'nothing'}")
            if not small.unpowered:
                got = small
        if got.networks > 1:
            b.say(f"{factory}: the poles make {got.networks} wire networks, not one")
        done[factory] = lay.with_(got)
    b.take(layouts=done)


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
    lay_power(b)
    b.floorplan()
    b.checks()
    b.write_layout()


if __name__ == "__main__":
    import sys
    code, _ctx = script.run(build, sys.argv[1], stop_on=STOP_ON, sized=SIZED,
                            name=__file__)
    sys.exit(code)
