"""Small helpers the recipes share. Private to ``scripts``: only ``fk.api`` is used (B18)."""
from __future__ import annotations

import os
from collections import Counter

from fk.api import Options, Effort, Scoped

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CORPUS = os.path.join(ROOT, "corpus")

#: the effort the examples route with: lanes, undergrounds, width and up to express belts
EXPRESS = Options(effort=Scoped(Effort(lanes=True, ground=True, width=True,
                                       tier="express-transport-belt")))


def corpus(name: str) -> str:
    """The design file of corpus entry ``name`` (read only)."""
    return os.path.join(CORPUS, name, "design.fk")


def is_piece(key: str) -> bool:
    """A route piece: an entity whose key starts with ``~`` (the router's and seeded pieces)."""
    return key.startswith("~")


def entity_counts(layout, *, pieces_only=False) -> dict:
    """{entity name: how many} of a layout (route pieces alone with ``pieces_only``)."""
    return dict(sorted(Counter(e.name for k, e in layout.entities.items()
                               if not pieces_only or is_piece(k)).items()))


def placed(layout, *, pieces_only=False) -> Counter:
    """The multiset of (name, x, y, direction) of a layout's entities in its own cells: what is
    where, whatever the keys are called."""
    out = Counter()
    for k, e in layout.entities.items():
        if pieces_only and not is_piece(k):
            continue
        x, y = e.piece.xy(layout.node)
        d = e.piece.dir(layout.node)
        out[(e.name, x, y, None if d is None else int(getattr(d, "d", d)))] += 1
    return out


def shifted(bag: Counter) -> Counter:
    """``placed`` moved so its least x and least y are 0: two layouts that differ by a move
    compare equal."""
    if not bag:
        return bag
    x0 = min(k[1] for k in bag)
    y0 = min(k[2] for k in bag)
    return Counter({(n, x - x0, y - y0, d): c for (n, x, y, d), c in bag.items()})


def params_dict(params) -> dict:
    """An ``Instance.params`` tuple ((name, value), ...) as the dict the api's calls take."""
    return dict(params or ())


def port_items(design, port: str) -> tuple:
    """Every item a port carries, its lanes flattened."""
    p = design.ports[port]
    return tuple(i for lane in p.items for i in (lane if isinstance(lane, tuple) else (lane,)))
