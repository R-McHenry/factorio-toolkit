"""``python -m scripts.timeplan GOAL``: a plan over time, printed (``scripts/timeplan/__init__.py``)."""
from __future__ import annotations

import argparse
import dataclasses
import sys

from fk.api import Misuse, read_reading

from . import (ALLOW, bare, kit, of_reading, plan, read, with_technologies)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m scripts.timeplan", description="What to build next, and "
                                 "when the goal is met: a plan over time, from nothing or from what stands.")
    ap.add_argument("goal", nargs="+", help="ITEM=NUMBER, or a technology's name")
    ap.add_argument("--from", dest="start", default="bare", metavar="WHERE",
                    help="bare (a new character, the default), kit (the kickoff kit), a state file "
                         "(machines, stock, technologies: scripts/timeplan/state.py shows one), or a "
                         "reading (fk read -o FILE) with --science or --tech")
    ap.add_argument("--science", help="with a reading or a file: all these packs can research is known")
    ap.add_argument("--tech", help="technologies known, with commas, each with what it needs first")
    ap.add_argument("--place", help="seconds of the player's time for each thing put down by hand (0.5), or none: "
                                    "putting down costs nothing")
    ap.add_argument("--trip", type=float, help="tiles from the stock to where robots build (default: grows with the "
                                               "base, from 30); 200 to 400 for fields far out")
    ap.add_argument("--allow", help=f"what the plan may use beyond the goal's needs: {', '.join(ALLOW)} "
                                    "(all of them), or none")
    ap.add_argument("--without", help="recipes, machines, modules or technologies to do without")
    ap.add_argument("--no-carry", action="store_true", help="things cross the factory without belts")
    ap.add_argument("--nests", help="how near the nests are that its pollution reaches: far (300 tiles, the kickoff's map), near "
                                    "(200, as on most maps; the default elsewhere), none, or the pollution a minute "
                                    "the ground before them takes up (far is 10000, near 1500)")
    ap.add_argument("--evolution", type=float, help="the enemy's evolution at the start, 0 to 1 (/evolution in the game)")
    ap.add_argument("--hours", type=float, help="hours played up to the start (a reading says it)")
    ap.add_argument("--well", type=float, default=200.0, help="the yield of an oil well, percent (200)")
    ap.add_argument("--seconds", type=float, default=100.0,
                    help="the most finding the first plan may take (100), a last check beside")
    ap.add_argument("--search", type=float, default=0.0, metavar="SECONDS",
                    help="look this much longer for a better order of technologies")
    ap.add_argument("--seed", type=int, default=1, help="another seed searches another way")
    ap.add_argument("--every", type=float, metavar="MINUTES", help="a stretch of the table for each so "
                                                                   "many minutes")
    ap.add_argument("-o", "--output", default="timeplan.json", help="the plan as JSON (timeplan.json)")
    ap.add_argument("--quiet", action="store_true", help="say nothing while it works")
    o = ap.parse_args(argv)
    split = lambda v: () if v in (None, "", "none") else tuple(x.strip() for x in v.split(","))
    try:
        if o.start in ("bare", "kit"):
            state = with_technologies(kit() if o.start == "kit" else bare(), split(o.tech), split(o.science))
        else:
            with open(o.start, encoding="utf-8") as f:
                kept = '"entities"' in f.read(4000)
            state = of_reading(read_reading(o.start), technologies=split(o.tech), science=split(o.science)) \
                if kept else with_technologies(read(o.start), split(o.tech), split(o.science))
        if o.evolution is not None or o.hours is not None:
            state = dataclasses.replace(state, **{k: v for k, v in (("evolution", o.evolution), ("hours", o.hours)) if v is not None})
        for note in state.notes:
            print(f"note: {note}")
        place = None if o.place is None else 0.0 if o.place == "none" else float(o.place)
        t = plan(",".join(o.goal), state, place=place, trip=o.trip, allow=ALLOW if o.allow is None else split(o.allow),
                 without=split(o.without), carry=not o.no_carry, nests=o.nests, well=o.well, seconds=o.seconds, search=o.search,
                 seed=o.seed, say=None if o.quiet else lambda x: print(x, file=sys.stderr, flush=True))
    except (Misuse, OSError, ValueError) as e:
        raise SystemExit(f"timeplan: {e}") from None
    print("\n".join(t.table(every=o.every)))
    print(f"kept in {t.write(o.output)}")


if __name__ == "__main__":
    main()
