"""Hands with nothing at one end (J11).

A hand of the design's own that takes from, or puts down on, a cell where nothing stands is in no net's reading: a net
that ends at a machine says nothing of a hand beside it that throws what the machine made on the floor. It may be meant
(overboard from a platform, into lava), so it is one warning for all of them, naming the cells.
"""
from __future__ import annotations

from ..layout.record import owner_kind
from ..report import Finding

#: hands named in the finding
NAMED = 8


def findings(design, graph, flat, catalog) -> tuple:
    # TEST: J11 tests/test_judge_hands.py
    layout, drops, takes = flat.layout, [], []
    for key, n in sorted(graph.nodes.items()):
        if n.kind != "inserter" or owner_kind(n.owner) != "instance" or n.owner not in design.instances \
                or n.owner in flat.shut:
            continue
        hand = graph.inserter_tiles(key)
        if hand is None:
            continue
        for cell, out in zip(hand, (takes, drops)):
            if layout.at(catalog, cell) is None:
                out.append((n.cell, cell))
    said = []
    for rows, what in ((drops, "put down where nothing stands"), (takes, "take from where nothing stands")):
        if rows:
            some = ", ".join(f"{a[0]},{a[1]} at {b[0]},{b[1]}" for a, b in rows[:NAMED])
            said.append(f"{len(rows)} hand{'s' if len(rows) != 1 else ''} {what}: {some}"
                        + (f" and {len(rows) - NAMED} more" if len(rows) > NAMED else ""))
    if not said:
        return ()
    return (Finding("bare-hand", "design", "; ".join(said), step="judge", warning=True,
                    advice="where it is meant (overboard, into lava, a piece another layout brings) nothing need be "
                           "done; else a belt, a chest or a machine is missing or a hand is turned"),)
