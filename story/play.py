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

from fk.api import start_planner, read_plan, play                           # noqa: E402

ROW_TICKS = 600


def main(folder):
    plan = read_plan(os.path.join(HERE, "plan.txt"))
    game = start_planner(folder)
    try:
        rec = play(plan, game, record=os.path.join(folder, "record.json"), resume=False,
                         echo=lambda line: print(line, flush=True), base_dir=HERE, folder=folder,
                   interval=ROW_TICKS)                  # a finer record, for the plot
        for line in getattr(rec, "undone", ()) or ():
            print(f"never done: {line}", flush=True)
        return 1 if getattr(rec, "undone", ()) else 0
    finally:
        game.stop()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(HERE), ".game", "story")))
