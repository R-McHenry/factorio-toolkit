"""Plots a play of the story from its record: the ramp of the two-track plan.

    python story/plot.py [RECORD]        # default C:\\fk\\.game\\story\\record.json
                                         # writes story/out/ramp.png and story/out/ramp.csv

From the record's rows (play.py records one every 10 game seconds): iron ore mined and iron
plate made (totals), iron plate per second over the last game minute, and the iron that stands
invested in drills, belts and inserters: what stands of each thing the mall makes, times the
plates it costs down to plates (from the catalog's recipes). Each paste of each track is
marked. An exponential is fitted to the ramp (iron per second, from the first paste after the
seed to where the rate first reaches 90% of its top) and drawn beside it; its doubling time is
printed and written on the plot.
"""
import csv
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))                                   # the repo

from fk.api import Catalog                                                  # noqa: E402
from fk.planner import record as precord                                    # noqa: E402

#: what the mall makes, by group: the iron the factory is built of
GROUPS = (("drills", ("electric-mining-drill",)),
          ("belts", ("transport-belt", "fast-transport-belt")),
          ("inserters", ("inserter", "long-handed-inserter")))
TARGET = 45.0
WINDOW = 3600                       # ticks: the rate is over the last game minute

# the reference palette's first slots (blue, orange, aqua, yellow), text inks and grid
BLUE, ORANGE, AQUA, YELLOW = "#257de0", "#f47230", "#00b894", "#f2a600"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"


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


def rows_of(rec, cat):
    """(minutes, ore mined, plates made, plates/s over the last minute, iron in drills, belts,
    inserters) for each row of the record."""
    cost = {n: iron_of(cat, n) for _g, names in GROUPS for n in names}
    ivs = sorted(rec.intervals, key=lambda r: r.tick)
    out = []
    for k, r in enumerate(ivs):
        made = dict(r.made)
        back = [q for q in ivs[:k] if q.tick <= r.tick - WINDOW]
        rate = float("nan")
        if back:
            q = back[-1]
            rate = (made.get("iron-plate", 0) - dict(q.made).get("iron-plate", 0)) \
                / ((r.tick - q.tick) / 60.0)
        stands = dict(r.stands)
        inv = [sum(stands.get(n, 0) * cost[n] for n in names) for _g, names in GROUPS]
        out.append((r.tick / 3600.0, made.get("iron-ore", 0), made.get("iron-plate", 0), rate,
                    *inv))
    return out, cost


def marks_of(rec):
    """(minutes, name) of each named paste, by when it was done."""
    out = []
    for a in rec.actions:
        if a.name and a.name[0] in "im" and "paste" in (a.words or "") and a.done is not None:
            out.append((a.done / 3600.0, a.name, None if a.built is None else a.built / 3600.0))
    return sorted(out)


def fit(rows, start):
    """An exponential through the ramp: (a, b, t0, t1, r2) with rate = exp(a + b t), fitted to the
    rows from ``start`` (minutes) to where the rate first reaches 90% of its top."""
    pts = [(t, v) for t, _o, _p, v, *_ in rows if v == v and v > 0]
    if len(pts) < 3:
        return None
    top = max(v for _t, v in pts)
    t1 = next(t for t, v in pts if v >= 0.9 * top)
    sel = [(t, math.log(v)) for t, v in pts if start <= t <= t1]
    if len(sel) < 3:
        return None
    n = len(sel)
    mt = sum(t for t, _ in sel) / n
    ml = sum(y for _, y in sel) / n
    b = sum((t - mt) * (y - ml) for t, y in sel) / max(1e-12, sum((t - mt) ** 2 for t, _ in sel))
    a = ml - b * mt
    ss = sum((y - ml) ** 2 for _t, y in sel)
    res = sum((y - (a + b * t)) ** 2 for t, y in sel)
    return a, b, start, t1, 1 - res / ss if ss else 1.0


def main(path):
    cat = Catalog.load()
    rec = precord.load(path)
    rows, cost = rows_of(rec, cat)
    marks = marks_of(rec)
    out = os.path.join(HERE, "out")
    with open(os.path.join(out, "ramp.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(("minutes", "ore_mined", "plate_made", "plate_per_s_last_min",
                    "iron_in_drills", "iron_in_belts", "iron_in_inserters"))
        w.writerows([round(x, 4) if isinstance(x, float) and x == x else x for x in r]
                    for r in rows)
    print("iron plate each:", {k: round(v, 2) for k, v in sorted(cost.items())})
    first = next((t for t, n, _b in marks if n not in ("i0", "m0")), rows[0][0])
    f_ = fit(rows, first)
    for t, n, b in marks:
        rate = next((r[3] for r in rows if r[0] >= t), float("nan"))
        print(f"paste {n:>3} at {t:6.2f} min, built {'-' if b is None else f'{b:6.2f}'} min, "
              f"iron {rate:5.1f}/s")
    if f_:
        a, b, t0, t1, r2 = f_
        print(f"fit {t0:.2f}-{t1:.2f} min: doubling every {math.log(2) / b:.2f} game minutes, "
              f"r2 in log {r2:.3f}")
    top = max((r[3] for r in rows if r[3] == r[3]), default=0)
    print(f"top rate {top:.1f}/s of {TARGET:g}/s; rows {len(rows)}, last at {rows[-1][0]:.2f} min")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    t = [r[0] for r in rows]
    fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(11, 11), sharex=True,
                                        gridspec_kw={"height_ratios": (3, 2, 2)})
    # 1: the rate, the fit, the target and the pastes
    ax1.plot(t, [r[3] for r in rows], color=BLUE, lw=2, label="iron plate per second (last minute)")
    if f_:
        a, b, t0, t1, r2 = f_
        ft = [x for x in t if t0 <= x <= t1]
        ax1.plot(ft, [math.exp(a + b * x) for x in ft], color=INK2, lw=1.5, ls="--",
                 label=f"exponential fit: doubles every {math.log(2) / b:.1f} min")
    ax1.axhline(TARGET, color=INK2, lw=0.8, ls=":")
    ax1.text(t[0], TARGET + 0.8, f"{TARGET:g}/s: 1.5 red belts, the end", color=INK2, fontsize=9)
    ymax = max(TARGET, top) * 1.12
    for x, n, _b in marks:
        iron = n.startswith("i")
        for ax in (ax1, ax2, ax3):
            ax.axvline(x, color=(ORANGE if iron else AQUA), lw=0.8, alpha=0.6)
        ax1.text(x, ymax * (0.02 if iron else 0.93), f" {n}", color=INK, fontsize=8)
    ax1.set_ylim(0, ymax)
    ax1.set_ylabel("iron plate / s")
    ax1.set_title("The story's ramp: iron per second, with the pastes of the iron track (orange) "
                  "and the mall track (aqua)", color=INK, fontsize=11, loc="left")
    ax1.legend(loc="upper left", frameon=False, bbox_to_anchor=(0, 0.9))
    # 2: totals
    ax2.plot(t, [r[1] for r in rows], color=BLUE, lw=2, label="iron ore mined")
    ax2.plot(t, [r[2] for r in rows], color=ORANGE, lw=2, label="iron plate made")
    ax2.set_ylabel("total")
    ax2.legend(loc="upper left", frameon=False)
    # 3: invested
    ax3.stackplot(t, [r[4] for r in rows], [r[5] for r in rows], [r[6] for r in rows],
                  colors=(BLUE, ORANGE, YELLOW), edgecolor="white", linewidth=0.5,
                  labels=("in drills", "in belts", "in inserters"))
    ax3.set_ylabel("iron plates standing")
    ax3.set_xlabel("game minutes")
    ax3.legend(loc="upper left", frameon=False)
    for ax in (ax1, ax2, ax3):
        ax.grid(color=GRID, lw=0.6)
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(colors=INK2)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "ramp.png"), dpi=110)
    print("wrote", os.path.join(out, "ramp.png"), "and ramp.csv")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else
         os.path.join(os.path.dirname(HERE), ".game", "story", "record.json"))
