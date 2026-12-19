"""The alerts of a game, read at once (K25, K32).

A headless game holds no alert panel, so its alerts are read from what stands: the reading a
play takes at each interval and each look (``fk.planner.record.sample``), here with the cells
of the first few of what each alert counts. ``read`` makes the one game call; ``alerts`` is a
function of what it read, and ``fk alerts`` prints its lines.
"""
from __future__ import annotations

from dataclasses import dataclass

from ..geom import boundary
from ..report import Result

__all__ = ["Alerts", "GLOSS", "read", "alerts"]

#: each alert kind in a few words, as its line says it
GLOSS = {
    "lost": "the force's entities destroyed since the map began",
    "kills": "what the force destroyed since the map began",
    "damaged": "not at full health",
    "no-material": "ghosts whose item no logistic network holds",
    "no-ammo": "ammo turrets with none",
    "no-power": "no or low electric power",
    "no-fuel": "burners with no fuel",
    "no-storage": "logistic networks with no empty storage slot, by a roboport of each",
    "no-robots": "ghosts and orders with no construction robot free",
    "out-of-reach": "ghosts and orders no construction area covers",
    "no-research": "labs, while the research queue is empty",
}


@dataclass(frozen=True)
class Alerts(Result):
    """The alerts of a game at one tick (K32). ``rows`` is ``(kind, name, count, cells)`` for
    each kind and name that has any, in the order of ``fk.planner.record.ALERTS`` and, within a
    kind, the most first; ``cells`` are the origin cells ``(x, y)`` of the first few counted
    (none for ``lost``, ``kills`` and ``no-research``)."""
    tick: int = 0
    rows: tuple = ()

    def counts(self) -> dict:
        """``{kind: {name: count}}`` of the kinds that have any."""
        out: dict = {}
        for kind, name, count, _cells in self.rows:
            out.setdefault(kind, {})[name] = count
        return out

    def standing(self) -> int:
        """How many alerts stand now: every count but the totals since the map began."""
        from ..planner.record import ALERT_TOTALS
        return sum(count for kind, _n, count, _c in self.rows if kind not in ALERT_TOTALS)


def _cell(name, gx, gy, d, catalog) -> tuple:
    """The origin cell of ``name`` at a game position (G7); a name the catalog does not have (a
    tile) is the cell the position is in."""
    if catalog.has_entity(name):
        size = catalog.size(name)
        try:
            return tuple(boundary.from_game(gx, gy, size, d if size != (1, 1) else None))
        except ValueError:
            pass
    return tuple(boundary.cell_of(gx, gy))


def alerts(tick: int, counts: dict, places: dict | None = None, *, catalog=None) -> Alerts:
    """The alerts as rows and lines, from one sample's ``counts`` (``{kind: {name: count}}``)
    and ``places`` (``{kind: {name: [(gx, gy, direction), ...]}}``, game positions of the first
    few counted). A function of what was read (X2)."""
    from ..planner.record import ALERTS, ALERT_TOTALS, _hms
    if catalog is None:
        from ..facts.catalog import Catalog
        catalog = Catalog.load()
    rows, lines = [], []
    for kind in ALERTS:
        got = {n: int(c) for n, c in (counts.get(kind) or {}).items() if c}
        if not got:
            continue
        parts = []
        for name, count in sorted(got.items(), key=lambda kv: (-kv[1], kv[0])):
            cells = tuple(_cell(name, p[0], p[1], int(p[2]) if len(p) > 2 else 0, catalog)
                          for p in ((places or {}).get(kind) or {}).get(name) or ())
            rows.append((kind, name, count, cells))
            at = "".join(f" @{x},{y}" for x, y in cells) + (" ..." if 0 < len(cells) < count
                                                              else "")
            parts.append(f"{name} {count}{at}")
        lines.append(f"{kind} {sum(got.values())} ({GLOSS[kind]}): {'; '.join(parts)}")
    now = sum(c for k, _n, c, _c in rows if k not in ALERT_TOTALS)
    kinds = len({k for k, _n, _c, _w in rows if k not in ALERT_TOTALS})
    head = f"alerts at {_hms(tick)} (tick {tick}): " + (
        f"{now} in {kinds} kind{'s' if kinds != 1 else ''}" if now else "none stand")
    return Alerts(tick=int(tick), rows=tuple(rows), lines=(head, *lines))


def read(game, cells: int = 4, *, catalog=None) -> Alerts:
    """Read a game's alerts (K32): one sample of the live game or the planner, with the cells of
    up to ``cells`` of what each kind counts under each name (0: none)."""
    # TEST: K32 a sample's counts and positions become rows with origin cells
    from ..planner import record as prec
    row, places = prec.sample_places(game, cells)
    return alerts(row.tick, row.alerts or {}, places, catalog=catalog)
