"""Plays the story's plan (plan.txt) on a private game of its own and stops the game after.

    python story/play.py [FOLDER]        # default C:\\fk\\.game\\story

The game is the planner's (fk.planner.game): a headless server with its write-data in FOLDER.
Each line of the play is printed as it is made; the record is FOLDER/record.json (K18), with a
row every 10 game seconds (the planner's own is one a game minute) for plot.py.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))                                   # the repo

from fk.planner import game as pgame, plan as pplan, play as pplay           # noqa: E402
from fk.game import read as gread                                           # noqa: E402

ROW_TICKS = 600


def _one_key_each(attrs_of):
    """A stopgap for a toolkit defect, kept in the story until the toolkit has its fix: where a
    ghost stands over an ordered-out entity of the same name and place (a route belt turned by
    a later stage), the game's read gives both the ghost's tags, and the reading refuses the
    duplicate key. The second of two rows with one key is read without it."""
    def wrapped(items, catalog):
        seen, out = set(), []
        for row, cell, d in items:
            tags = dict(((row.get("bp") or {}).get("tags") or {}))
            src = tags.get("src")
            if src is not None and src in seen:
                tags.pop("src")
                row = dict(row, bp=dict(row["bp"], tags=tags))
            elif src is not None:
                seen.add(src)
            out.append((row, cell, d))
        return attrs_of(out, catalog)
    return wrapped


gread.attrs_of = _one_key_each(gread.attrs_of)


def main(folder):
    pplay.INTERVAL_TICKS = ROW_TICKS                    # a finer record, for the plot
    with open(os.path.join(HERE, "plan.txt"), encoding="utf-8") as f:
        plan = pplan.parse(f.read())
    pplan.check(plan)
    game = pgame.start(folder)
    try:
        rec = pplay.play(plan, game, record=os.path.join(folder, "record.json"), resume=False,
                         echo=lambda line: print(line, flush=True), base_dir=HERE, folder=folder)
        for line in getattr(rec, "undone", ()) or ():
            print(f"never done: {line}", flush=True)
        return 1 if getattr(rec, "undone", ()) else 0
    finally:
        game.stop()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(HERE), ".game", "story")))
