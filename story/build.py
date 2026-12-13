"""The story's build script: every stage of the iron factory's growth, built in order.

    python -m fk build story/build.py              # every stage
    python -m fk build story/build.py --argv s3    # up to and including s3

Each stage is the same source (iron.fk) with other parameter values. A stage starts from the
routes of the stage before it, so what was laid stays where it is and the nets grow (S2, N6);
its layout is written to out/<stage>.fkp, which the plan (plan.txt) pastes.
"""
import os
import sys

from fk.api import *  # noqa: F401,F403 - the steps

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "iron.fk")
OUT = os.path.join(HERE, "out")

# one speed module in each of an assembling-machine-3's four slots (the blueprint's own form)
SPEED4 = [{"id": {"name": "speed-module"},
           "items": {"in_inventory": [{"inventory": 4, "stack": k} for k in range(4)]}}]

#: the growth, in order: a few drills in one column; the column filled; a second column; a third
STAGES = (
    ("s1", dict(cols=1, drills=2, quads=2, maker="assembling-machine-1")),
    ("s2", dict(cols=1, drills=8, quads=6, maker="assembling-machine-1")),
    ("s3", dict(cols=2, drills=8, quads=12, maker="assembling-machine-2")),
    ("s4", dict(cols=3, drills=8, quads=18, maker="assembling-machine-3", beacons=1, boost=SPEED4)),
)

#: what the story ends on: 1.5 red belts of iron, on two red belts
IRON = 45.0

#: what the router may spend (P2): the ore crosses under the iron; the iron takes two belts
OPTIONS = Options(effort=Scoped(
    Effort(),
    nets=(("ore", Effort(ground=True, tier=("fast-transport-belt", "express-transport-belt"))),
          ("iron", Effort(lanes=True, ground=True, width=True, tier=("fast-transport-belt",))))))


def ground_check(design, layout, terrain):
    """The script's own reading of the ground (Z4): every drill stands on its ore."""
    if terrain is None:
        return
    for key, e in sorted(layout.entities.items()):
        ore = e.attr("resource")
        if ore is None:
            continue
        x, y = layout.xy(e)
        cells = {(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
        if not cells & set(terrain.resources.get(ore, {})):
            finding("no-ore", key, f"the drill stands on no {ore}",
                    advice="move the field onto the ore, or read the terrain again")


def build(stage, params, before):
    """One stage: its layout's path."""
    path = os.path.join(OUT, stage + ".fkp")
    d = elaborate(SOURCE, params)
    t = asks(d)
    standing = standing_layout(d, path if os.path.exists(path) else before)
    r = route(d, standing, t, options=OPTIONS)
    lay = r.layout
    j = judge(d, lay, t, routed=r, options=OPTIONS)
    robots = cover_robots(lay, "logistic")
    lay = merge(lay, robots.layout)
    power = cover_power(lay, ids=power_ids(d, lay))
    lay = merge(lay, power.layout)
    checks(d, lay)
    ground = os.path.join(HERE, "ground.txt")
    ground_check(d, lay, read_terrain(ground) if os.path.exists(ground) else None)
    write_layout(lay, path)
    iron = next((n for n in t.nets if n.net == "iron"), None)
    say(f"stage {stage}: {j.verdict.line() if hasattr(j.verdict, 'line') else j.verdict}")
    say(f"stage {stage}: iron asked {iron.total:.2f}/s of {IRON:g}/s" if iron else
        f"stage {stage}: no iron net")
    return path


if __name__ == "__main__":
    last = sys.argv[1] if len(sys.argv) > 1 else STAGES[-1][0]
    before = None
    for stage, params in STAGES:
        before = build(stage, params, before)
        if stage == last:
            break
