"""The charted map (X22): which of a surface's chunks the force has charted.

A force charts what its radars and its players reveal. On a headless game a force with no player
charts nothing, whatever stands (K10 gives a fresh start one player for that reason), so the read
also says how many players the force has. ``read_chart`` is the one game call; ``chart`` is the
view of what it returned and makes none.
"""
from __future__ import annotations

import json
from dataclasses import dataclass

from ..report import Result
from . import link

__all__ = ["Chart", "read_chart", "chart", "CHUNK", "WIDE"]

#: cells along a chunk's side
CHUNK = 32
#: the chunk map is drawn while a row of it fits this many characters
WIDE = 100


@dataclass(frozen=True)
class Chart(Result):
    """What the force has charted of a surface. ``box`` is the chunks the game holds, as chunk
    coordinates ``(x0, y0, x1, y1)``; ``rows`` one string a row of them, a character a chunk."""
    tick: int = 0
    surface: str = ""
    force: str = ""
    players: int = 0
    connected: int = 0
    chunks: int = 0
    generated: int = 0
    charted: int = 0
    box: tuple | None = None
    rows: tuple = ()


def read_chart(game) -> dict:
    """The game's answer: ``{tick, surface, force, players, connected, chunks, generated,
    charted, box, rows}`` (``lua/chart.lua``)."""
    out = game.lua(link.lua_text("chart", SURFACE=link.q(game.surface),
                                 FORCE=link.q(game.force))).strip()
    try:
        data = json.loads(out)
    except ValueError:
        raise link.LinkError(f"the game did not answer the chart read: {out[:300]!r}") from None
    if data.get("err"):
        raise link.LinkError(f"chart: {data['err']} ({game.surface}, {game.force})")
    return data


def chart(data: dict) -> Chart:
    """The view of a chart read (X22): a line of counts, the box of what is charted in cells,
    whether the force can chart at all, and the chunk map where it fits."""
    rows = tuple(data.get("rows") or ())
    box = tuple(data["box"]) if data.get("box") else None
    players, charted = int(data.get("players") or 0), int(data.get("charted") or 0)
    generated, chunks = int(data.get("generated") or 0), int(data.get("chunks") or 0)
    lines = [f"chart {data.get('surface')}: force {data.get('force')}, tick {data.get('tick')}: "
             f"{charted} chunks charted, {generated} generated, {chunks} held by the game "
             f"(a chunk is {CHUNK} by {CHUNK} cells)"]
    if not players:
        lines.append("the force has no player: a headless game charts nothing for it, and its "
                     "radars reveal no ground")
    cells = _charted_cells(box, rows)
    if cells:
        lines.append("charted within cells " + ",".join(str(v) for v in cells))
    if box and rows and len(rows[0]) <= WIDE:
        lines.append(f"chunks x {box[0]}..{box[2]}, y {box[1]}..{box[3]} "
                     "(# charted, . generated, : not finished):")
        width = max(len(str(box[1])), len(str(box[3])))
        for y, row in zip(range(box[1], box[3] + 1), rows):
            lines.append(f"{y:>{width}} {row.rstrip()}")
    return Chart(tick=int(data.get("tick") or 0), surface=str(data.get("surface") or ""),
                 force=str(data.get("force") or ""), players=players,
                 connected=int(data.get("connected") or 0), chunks=chunks, generated=generated,
                 charted=charted, box=box, rows=rows, lines=tuple(lines))


def _charted_cells(box, rows):
    """The box, in cells, that holds every charted chunk; None where none is charted."""
    if not box:
        return None
    xs, ys = [], []
    for dy, row in enumerate(rows):
        for dx, mark in enumerate(row):
            if mark == "#":
                xs.append(box[0] + dx)
                ys.append(box[1] + dy)
    if not xs:
        return None
    return (min(xs) * CHUNK, min(ys) * CHUNK, max(xs) * CHUNK + CHUNK - 1,
            max(ys) * CHUNK + CHUNK - 1)


# TEST: X22 tests/test_planner_kickoff.py the view of a chart read: counts, the charted box in
#       cells, the line for a force with no player
