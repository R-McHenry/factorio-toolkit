"""Copper wires (Y13-Y17).

Measured in the game (2.1.27): poles pasted in one blueprint get exactly the copper wires the
blueprint lists. A pasted pole joins a pole in its reach that the blueprint does not list,
standing or ghost. A paste adds a listed wire between standing poles and removes none. A pole
that dies leaves a ghost that keeps its wires. A pole removed with no ghost left joins its
former neighbours to each other.

So for every pole the toolkit places, the copper wires in the game are the ones the layout has
(Y13): every write that places a pole lists each pole within reach of it, standing or ghost, with
the layout's wires (Y14). Nothing reacts in the game after a write (Y15, X15).
"""
from __future__ import annotations

from dataclasses import dataclass

from ..covers import areas as A
from ..geom import reach as R
from ..layout.record import WireRec, owner_kind
from ..layout.text import canonical_wire, sort_wires, split_end

__all__ = ["PasteSet", "wires_of", "paste_set", "extra_wires"]

DEFAULT_ID = "0"                # a pole with no ``power`` attribute is of the one default net (M26)


def _pole_ends(layout, catalog):
    """{key: (entity, doubled centre, reach, power id)} of the poles that carry copper: every pole
    of the layout except one placed for a wire, which carries none (Y13, Y9)."""
    out = {}
    for k, e in layout.entities.items():
        if A.is_pole(catalog, e.name) and owner_kind(e.owner) != "wire":
            out[k] = (e, A.entity_centre2(layout, e, catalog), A.pole_reach(catalog, e.name),
                      str(e.attr("power") or DEFAULT_ID))
    return out


def wires_of(layout, catalog) -> tuple:
    """The copper ``WireRec`` rows a layout's poles should have: poles of one power net id within
    reach are joined along a spanning set, poles of different ids never (Y13, Q6).

    The layout's own copper rows stay (a row between two poles of different ids does not: it is
    against Y13; a row to a switch connector stays, the cover wrote it for Q12); the poles they
    leave apart are joined by the shortest pairs within reach, so the result is a forest with one
    tree for each set of poles that can reach one another. Poles placed for a wire carry none."""
    poles = _pole_ends(layout, catalog)
    keep = []
    parent = {k: k for k in poles}

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for w in layout.wires:
        if w.colour != "copper":
            continue
        ka, kb = split_end(w.a)[0], split_end(w.b)[0]
        if ka in poles and kb in poles:
            if poles[ka][3] != poles[kb][3]:
                continue
            parent[find(ka)] = find(kb)
        keep.append(w)
    by_id = {}
    for k, (e, c2, r, pid) in poles.items():
        by_id.setdefault(pid, []).append(k)
    edges = []
    for pid, keys in by_id.items():
        keys.sort(key=lambda k: poles[k][1])
        far = 2 * max(poles[k][2] for k in keys)
        for i, a in enumerate(keys):
            for b in keys[i + 1:]:
                if poles[b][1][0] - poles[a][1][0] > far:
                    break
                if R.within_wire(poles[a][1], poles[b][1], poles[a][2], poles[b][2]):
                    edges.append((R.dist2_sq(poles[a][1], poles[b][1]), A.natkey(a), A.natkey(b),
                                  pid, a, b))
    out = list(keep)
    for _d, _ka, _kb, pid, a, b in sorted(edges):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb
            out.append(WireRec(pid, "copper", a, b))
    return sort_wires(out)


@dataclass(frozen=True)
class PasteSet:
    """What a write that places poles lists in its blueprint (Y14)."""
    placing: tuple = ()              # layout keys of the poles being placed
    entities: object = None         # key -> Entity, in the game's frame: the placed poles, every
                                    # pole of the reading within reach of one of them, and any
                                    # other entity a copper wire of a placed pole reaches (a switch)
    neighbours: tuple = ()          # keys of the reading's poles listed beside the placed ones
    wires: tuple = ()               # the layout's copper WireRec rows with both ends listed


def paste_set(layout, placing, reading, catalog, *, at=(0, 0, 0)):
    """For a write that places the poles ``placing`` (their layout keys): every pole within reach of
    one of them, standing or ghost, from the reading, with the layout's wires among them all
    (Y14). The blueprint the paste sends lists these, so the game makes no wire of its own.
    ``at`` is where the layout is pasted (G17): the layout's cells are put there before any
    distance is taken.

    A pole of the reading that matches a placed one (the same cell and name: it stands or has a
    ghost already) is the placed pole, not a neighbour; a reading pole matched to another key of the
    layout keeps that key. A pole ordered out is no neighbour (it will not stand)."""
    # TEST: Y14 holds for a paste of one pole and for direct placement
    # TEST: Y16 a pole lost with no ghost is placed again by the same paste, with its wires
    from ..game import match as _match
    from ..game.reading import ORDERED_OUT
    want = _match.placed(layout, at)
    placed = {k: want.entities[k] for k in sorted(placing, key=A.natkey) if k in want.entities}
    rl = reading.layout if reading is not None else None
    by_cell = {(tuple(want.xy(e)), e.name) for e in placed.values()}
    ents = dict(placed)
    neighbours = []
    reach_of = {k: (A.entity_centre2(want, e, catalog), A.pole_reach(catalog, e.name))
                for k, e in placed.items()}
    if rl is not None:
        for rk, re_ in sorted(rl.entities.items(), key=lambda kv: A.natkey(kv[0])):
            if not A.is_pole(catalog, re_.name):
                continue
            if (tuple(rl.xy(re_)), re_.name) in by_cell:
                continue
            seen = reading.seen.get(rk)
            if seen is not None and seen.state == ORDERED_OUT:
                continue
            c2 = A.entity_centre2(rl, re_, catalog)
            r = A.pole_reach(catalog, re_.name)
            if any(R.within_wire(pc2, c2, pr, r) for pc2, pr in reach_of.values()):
                key = seen.key if (seen is not None and seen.key in want.entities) else rk
                if key in ents:
                    continue
                ents[key] = re_
                neighbours.append(key)
    listed = set(ents)
    rows = []
    for w in layout.wires:
        if w.colour != "copper":
            continue
        ka, kb = split_end(w.a)[0], split_end(w.b)[0]
        if ka in placed or kb in placed:
            for k in (ka, kb):
                if k not in ents and k in want.entities:
                    ents[k] = want.entities[k]          # a switch the wire reaches
            listed = set(ents)
        if ka in listed and kb in listed:
            rows.append(w)
    return PasteSet(tuple(placed), ents, tuple(neighbours), sort_wires(rows))


def extra_wires(layout, reading, catalog) -> tuple:
    """The copper wires in a reading that the layout lacks (Y17, X7): what a pole placed by hand
    made. Cutting them is a call (X13). The rows are the reading's own (its keys), those with an
    end that is a pole of the layout (``Seen.key``) and no copper wire of the layout between the
    two ends; a wire between two things the layout does not hold is not the toolkit's concern."""
    have = set()
    for w in layout.wires:
        if w.colour == "copper":
            have.add(frozenset((split_end(w.a)[0], split_end(w.b)[0])))
    mine = {k for k, e in layout.entities.items() if A.is_pole(catalog, e.name)}
    out = []
    for w in reading.layout.wires:
        if w.colour != "copper":
            continue
        ends = []
        for end in (w.a, w.b):
            rk = split_end(end)[0]
            s = reading.seen.get(rk)
            ends.append(s.key if s is not None and s.key in layout.entities else None)
        if not any(k in mine for k in ends):
            continue
        if None not in ends and frozenset(ends) in have:
            continue
        out.append(canonical_wire(w))
    return sort_wires(out)

# TEST: Y13 after a paste the game's copper wires equal the layout's (oracle)
# TEST: Y15 the same save with the same actions gives the same wires
