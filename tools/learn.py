"""Read a machine from a running game into an overlay over the catalog (C3):
``python tools/learn.py NAME [NAME...] [--to PATH]``.

Starts a private planner game (:mod:`tools.factgame`; ``--attach FOLDER`` uses one running),
reads the prototypes of the named buildings (entity or item names) with :mod:`fk.facts.learn` and
merges what it read into the overlay file ``--to`` (default ``learned.json`` in the current
folder), over what earlier reads put there. The readers take the overlay from ``FK_LEARNED`` (see
:mod:`fk.facts.learned`), or ``learned.json`` beside the design. Prototypes only: no entity is
created, no handler registered; the game is stopped by its pid afterwards.

    python tools/learn.py foundry electromagnetic-plant --to learned.json
    python tools/learn.py --mod space-age            every building that mod adds
    python tools/learn.py --show [NAME]              what the overlay holds / what the catalog says
    python tools/learn.py --forget NAME              take a name out of the overlay
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import factgame  # noqa: E402

from fk.facts import learn as _learn, learned  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("names", nargs="*", help="entity or item names")
    ap.add_argument("--to", default=os.path.join(os.getcwd(), learned.NAME),
                    help="the overlay file (default learned.json here)")
    ap.add_argument("--mod", default=None, help="every building this mod adds")
    ap.add_argument("--all-mods", action="store_true", help="every building no base-game file made")
    ap.add_argument("--recipes", nargs="*", default=None,
                    help="take only these recipes (default: every recipe of the crafting categories)")
    ap.add_argument("--show", action="store_true", help="say what the overlay holds (or NAME's row)")
    ap.add_argument("--forget", action="store_true", help="take NAMEs out of the overlay")
    factgame.options(ap)
    o = ap.parse_args(argv)
    if o.show or o.forget:
        if o.forget:
            lines = [x for n in o.names for x in _learn.forget(o.to, n)]
        else:
            lines = _learn.show(o.to, o.names[0] if o.names else None)
        print("\n".join(lines))
        return 0
    if not (o.names or o.mod or o.all_mods):
        ap.error("name a building, or --mod / --all-mods")
    with factgame.game(o, "learn") as g:
        ov = _learn.learn(g, o.names, recipes=o.recipes, mod=o.mod, all_mods=o.all_mods)
    print("\n".join(_learn.summary(ov)))
    if not ov["entities"]:
        print("learned nothing")
        return 1
    print(f"wrote {_learn.write(o.to, ov)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
