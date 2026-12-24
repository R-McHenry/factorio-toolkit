"""How large a wave a defence holds, and what each takes from it: ``run_waves`` (O10) at growing sizes, several seeds of each, some games
at once. Uses only ``fk.api`` (B18).

    python3.12 -m scripts.hold wall.fk wall.fkp --evolution 0.7 --research all --ammo gun-turret=piercing-rounds-magazine --fluid crude-oil

    wave   held  turrets  walls  toll
      50    3/3      0.0    0.0    21
     100    3/3      0.3    0.0   168
    holds 100 (3 of 3); 1580 raw to build, 25 a tile of front

``toll`` is in raw units (``bill.item_value``: an ore, a coal, a stone is 1, a fluid 0): what fell and has to be put back, the rounds put into turrets by
hand, a repair pack for every 600 hit points, and a coal for every 4 MJ. The ladder ends at the first size that no seed holds.
"""
from __future__ import annotations

import dataclasses
import os
import sys
from concurrent.futures import ThreadPoolExecutor

if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fk.api import Catalog, elaborate, read_layout, run_waves

from scripts.bill import bill_of, item_value

SIZES = (25, 50, 100, 200, 400, 800)
REPAIR = 600            # hit points a repair pack mends
COAL = 4.0              # MJ in a lump


@dataclasses.dataclass(frozen=True)
class Rung:
    """One size: a ``Wave`` for each seed."""
    size: int
    waves: tuple

    @property
    def held(self): return sum(w.held for w in self.waves)

    def lost(self, what): return sum(n for w in self.waves for k, n in w.lost if what in k) / len(self.waves)

    @property
    def toll(self): return sum(toll(w) for w in self.waves) / len(self.waves)


@dataclasses.dataclass(frozen=True)
class Held:
    """``holds``: the largest size every seed held, all smaller ones too (0: none). ``most``: whether the ladder ended there because it had no larger."""
    holds: int
    most: bool
    price: float            # raw units to build
    front: int              # tiles across the way the waves come
    rungs: tuple
    lines: tuple


def toll(wave) -> float:
    """Raw units one wave takes from what stands."""
    return (sum(n * item_value(k) for k, n in wave.lost) + sum(n * item_value(k) for k, n in wave.ammo)
            + wave.hurt / REPAIR * item_value("repair-pack") + wave.energy / COAL)


def holds(design, layout, *, sizes=SIZES, seeds=3, games=4, run=run_waves, **kw) -> Held:
    """The ladder. ``seeds``: how many of each size; ``games``: how many games run at once; the rest is ``run_waves``'s
    (evolution, mix, side, closed, ammo, fluid, table, research ...). Each size meets a whole wall."""
    rungs = []
    with ThreadPoolExecutor(games) as ex:
        for n in sizes:
            got = list(ex.map(lambda s: run(design, layout, waves=(n,), seed=s, **kw).waves[0], range(1, seeds + 1)))  # noqa: B023
            rungs.append(Rung(n, tuple(got)))
            if not rungs[-1].held:
                break
    best = 0
    for r in rungs:
        if r.held < seeds:
            break
        best = r.size
    price = sum(l.count * item_value(l.item) for l in bill_of(layout).lines)
    x0, y0, x1, y1 = layout.box(Catalog.load())
    front = (x1 - x0 if kw.get("side", "n") in "ns" else y1 - y0) + 1
    lines = [f"{'wave':>6}{'held':>7}{'turrets':>9}{'walls':>7}{'toll':>6}"]
    lines += [f"{r.size:>6}{f'{r.held}/{seeds}':>7}{r.lost('turret'):>9.1f}{r.lost('stone-wall'):>7.1f}{r.toll:>6.0f}" for r in rungs]
    lines.append((f"holds {best} ({seeds} of {seeds})" if best else "holds none of these") + f"; {price:.0f} raw to build, {price / front:.0f} a tile of front")
    return Held(best, best == sizes[-1], price, front, tuple(rungs), tuple(lines))


def main(argv=None):
    import argparse
    p = argparse.ArgumentParser(prog="scripts.hold", description="the largest wave a layout holds")
    p.add_argument("source")
    p.add_argument("layout")
    p.add_argument("--sizes", default=",".join(map(str, SIZES)))
    p.add_argument("--seeds", type=int, default=3)
    p.add_argument("--evolution", type=float, default=0.5)
    p.add_argument("--side", default="n")
    p.add_argument("--open", action="store_true")
    p.add_argument("--ammo", action="append", default=[], metavar="TURRET=ITEM")
    p.add_argument("--fluid", default="")
    p.add_argument("--research", required=True)
    o = p.parse_args(argv)
    got = holds(elaborate(o.source), read_layout(o.layout), sizes=tuple(int(n) for n in o.sizes.split(",")), seeds=o.seeds, evolution=o.evolution,
                side=o.side, closed=not o.open, ammo=dict(a.split("=") for a in o.ammo), fluid=o.fluid, research=o.research)
    print("\n".join(got.lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
