"""build-power.py: the default build, with roboports and poles laid by the script's own calls
in place of the cover_robots and cover_power steps (TOOLKIT.md, "Power and roboports as
tools"). Copy it into the game folder and run `fk build build-power.py`."""
import sys

from fkcore import power, robots, stock as stockmod
from fkcore.build import *  # noqa: F403 - the steps

MEDIUM, SMALL = ("medium-electric-pole",), ("small-electric-pole",)


def lay_power(d):
    """Roboports for the chests, then poles joined to the plant's: medium ones, or small ones
    where the stock is short of medium (this script's policy). -> the draft with them taken."""
    have = stockmod.read(d.root)
    done = {}
    for factory, lay in d.layouts.items():
        rp = robots.ports(lay, d.cat, mode="logistic")
        for key, why in rp.uncovered:
            say(f"{factory}: no roboport reaches {key}: {why}")
        lay = lay.with_(rp)
        plant = [k for k, e in lay.entities.items()
                 if k.startswith("plant/") and e.name.endswith("electric-pole")]
        got = power.poles(lay, d.cat, kinds=MEDIUM, roots=plant)
        if got.unpowered:
            key, why = got.unpowered[0]
            stop(d, f"{factory}: {len(got.unpowered)} unpowered, first {key}: {why}")
        short = stockmod.short(got.bill, have)
        say(f"{factory}: roboports {rp.bill}; poles {got.bill}, short {short or 'nothing'} "
            f"({'no stock read' if have is None else have.where()})")
        if short:
            small = power.poles(lay, d.cat, kinds=SMALL, roots=plant)
            say(f"{factory}: small poles instead: {small.bill}, "
                f"short {stockmod.short(small.bill, have) or 'nothing'}")
            if not small.unpowered:
                got = small
        if got.networks > 1:
            say(f"{factory}: the poles make {got.networks} wire networks, not one")
        done[factory] = lay.with_(got)
    return take(d, layouts=done)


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
    d = lay_power(d)
    d = floorplan(d)
    d = checks(d)
    return write_layout(d)


if __name__ == "__main__":
    build(sys.argv[1])
