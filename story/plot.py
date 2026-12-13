"""Plays the story with a row every 10 game seconds and plots it: iron ore mined, iron plate
made, and the iron that stands invested in drills, belts and inserters.

    python story/plot.py [FOLDER]        # writes story/out/iron.png and story/out/iron.csv

Iron invested is what stands at each row (the record's `stands`, K20) times the iron plate
each entity costs down to plates, from the catalog's recipes.
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))                                   # the repo

from fk.facts.catalog import Catalog                                        # noqa: E402
from fk.planner import game as pgame, plan as pplan, play as pplay           # noqa: E402

ROW_TICKS = 600
GROUPS = (("drills", ("mining-drill",)),
          ("belts", ("transport-belt", "underground-belt", "splitter")),
          ("inserters", ("inserter",)))


def iron_of(cat, item, seen=()):
    """Iron plates one of ``item`` costs, down to plates (other raw materials cost none)."""
    if item == "iron-plate":
        return 1.0
    if item in seen or not cat.has_recipe(item):
        return 0.0
    r = cat.recipe(item)
    made = next((p.get("amount", 1) for p in r.get("products", ()) if p.get("name") == item), 1)
    return sum(i.get("amount", 0) * iron_of(cat, i["name"], seen + (item,))
               for i in r.get("ingredients", ())) / (made or 1)


def main(folder):
    cat = Catalog.load()
    with open(os.path.join(HERE, "plan.txt"), encoding="utf-8") as f:
        plan = pplan.parse(f.read())
    pplay.INTERVAL_TICKS = ROW_TICKS                    # a row at every look of the play
    game = pgame.start(folder)
    try:
        rec = pplay.play(plan, game, resume=False, base_dir=HERE, folder=folder,
                         echo=lambda line: print(line, flush=True))
    finally:
        game.stop()
    rows, cost = [], {}
    for r in rec.intervals:
        inv = {g: 0.0 for g, _ in GROUPS}
        for name, n in dict(r.stands).items():
            if not cat.has_entity(name):
                continue
            for g, kinds in GROUPS:
                if cat.kind(name) in kinds:
                    cost.setdefault(name, iron_of(cat, name))
                    inv[g] += n * cost[name]
        made = dict(r.made)
        rows.append((r.tick / 60.0, made.get("iron-ore", 0), made.get("iron-plate", 0),
                     inv["drills"], inv["belts"], inv["inserters"]))
    out = os.path.join(HERE, "out")
    with open(os.path.join(out, "iron.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(("seconds", "ore_mined", "plate_made", "in_drills", "in_belts", "in_inserters"))
        w.writerows(rows)
    print("iron plate each:", {k: round(v, 2) for k, v in sorted(cost.items())})

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    t = [r[0] for r in rows]
    fig, (a, b) = plt.subplots(2, 1, figsize=(11, 8), sharex=True)
    a.plot(t, [r[1] for r in rows], color="#2a78d6", label="iron ore mined")
    a.plot(t, [r[2] for r in rows], color="#1baf7a", label="iron plate made")
    a.stackplot(t, [r[3] for r in rows], [r[4] for r in rows], [r[5] for r in rows],
                colors=("#eda100", "#eb6834", "#4a3aad"), alpha=0.75,
                labels=("iron in drills", "iron in belts", "iron in inserters"))
    a.set_ylabel("iron (plates, ore)")
    a.set_title("The story: iron mined, and iron standing in drills, belts and inserters")
    a.legend(loc="upper left", frameon=False)
    rate = [None] + [(rows[i][2] - rows[i - 1][2]) / max(1e-9, rows[i][0] - rows[i - 1][0])
                     for i in range(1, len(rows))]
    ore = [None] + [(rows[i][1] - rows[i - 1][1]) / max(1e-9, rows[i][0] - rows[i - 1][0])
                    for i in range(1, len(rows))]
    b.plot(t[1:], ore[1:], color="#2a78d6", label="ore mined per second")
    b.plot(t[1:], rate[1:], color="#1baf7a", label="plate made per second")
    b.axhline(45, color="#888", lw=0.8, ls="--")
    b.text(t[0], 45.6, "45/s: 1.5 red belts", color="#666", fontsize=9)
    for act in rec.actions:
        name = getattr(act, "name", None)
        if name and str(name).startswith("s"):
            for ax in (a, b):
                ax.axvline(act.done / 60.0, color="#bbb", lw=0.8)
            b.text(act.done / 60.0, 1, f" {name}", color="#666", fontsize=9)
    b.set_ylabel("per second (each 10 s)")
    b.set_xlabel("game seconds")
    b.legend(loc="upper left", frameon=False)
    for ax in (a, b):
        ax.grid(alpha=0.25)
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "iron.png"), dpi=110)
    print("wrote", os.path.join(out, "iron.png"))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(HERE), ".game", "plot"))
