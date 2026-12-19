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


# -- cells, boxes and directions the game-side recipes share ------------------------------------

#: a plan line's direction word for each of the game's sixteen directions
DIR_WORDS = dict(enumerate(("N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW",
                            "WSW", "W", "WNW", "NW", "NNW")))


def box_of(area) -> tuple:
    """A box of cells ``(x0, y0, x1, y1)``, first and last cell, from a box or the text
    ``X0,Y0,X1,Y1``; its corners in order."""
    if isinstance(area, str):
        area = [int(v) for v in area.replace(" ", "").split(",")]
    x0, y0, x1, y1 = (int(v) for v in area)
    return (min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))


def placed_cells(layout, catalog, at=(0, 0, 0)) -> set:
    """Every cell the entities of ``layout`` cover once it is pasted at ``at`` = (x, y, rot)."""
    from fk.api import turned
    x, y = int(at[0]), int(at[1])
    rot = int(at[2]) % 4 if len(at) > 2 else 0
    lay = turned(layout, rot) if rot else layout
    return {(c[0] + x, c[1] + y) for e in lay.entities.values() for c in lay.cells(catalog, e)}


def nets_of(text) -> tuple:
    """The net paths a carrier's net names: ``iron`` is one, ``iron|copper`` (a lane each) and
    ``a+b`` are several."""
    return tuple(n for n in str(text or "").replace("+", "|").split("|") if n)


def net_items(design, text) -> set:
    """Every item the nets a carrier names carry: the items of their connections."""
    out = set()
    for n in nets_of(text):
        net = design.nets.get(n)
        for c in (net.connections if net is not None else ()):
            out.update(c.items)
    return out


def plural(n: int, word: str) -> str:
    many = word[:-1] + "ies" if word.endswith("y") else word + "s"
    return f"{n} {word if n == 1 else many}"


def only(layout, keys):
    """``layout`` with the entities of ``keys`` alone, and the wires between two of them."""
    import dataclasses
    keep = set(keys)

    def kept(end):                      # an end is a key, maybe with a connector (key.in)
        return end in keep or end.rpartition(".")[0] in keep
    lay = layout.with_entities(remove=[k for k in layout.entities if k not in keep])
    return dataclasses.replace(lay, wires=tuple(w for w in lay.wires if kept(w.a) and kept(w.b)))
