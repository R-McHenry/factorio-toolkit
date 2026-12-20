"""``Literal<file=...>``: a blueprint or an entity list brought into a design whole (M27, G19).

The file is a blueprint string or an entity list (``fk.layout.text`` entity lines, each with a
name the module can refer to). Its entities are placed about the Literal's origin: blueprint
tile (0, 0) is the Literal's cell (0, 0) (G19), through the game boundary's conversion (G7).
They are the player's (S3). A Literal has no ports and is never a connection.

A Literal's other parameters are put into the file's text where it writes ``$name``, before it
is read, so one entity list serves a family of machines (``Literal<file="machine.ent",
entity=$entity, recipe=$recipe>``). See NOTES.md. ``$name.underground``, ``$name.splitter``
and ``$name.belt`` put in the entity of that type that runs at the belt speed of the entity
``$name`` names (M36): one ``belt`` parameter sets a cell's belts, undergrounds and splitters.
"""
from __future__ import annotations

import re

from ..report import Finding

__all__ = ["read", "machine_of"]

#: ``$name``, or ``$name.MATE`` (M36): the entity of ``MATE``'s type at the speed of name's belt
_PARAM = re.compile(r"\$([A-Za-z_][A-Za-z0-9_]*)(?:\.([A-Za-z_][A-Za-z0-9_]*))?")


def read(path: str, params: dict, node, catalog, *, wires=None):
    """A Literal file -> ([(label or None, Entity in ``node``)], findings). An entity's key is
    its label, or its ordinal in the file."""
    # TEST: M27 a Literal has no ports and is never a connection
    # TEST: G19 blueprint tile (x, y) is cell (x, y); the origin is the blueprint's tile (0, 0)
    # TEST: X9 a reading written as a Literal file reads back without change
    from ..layout import text as T, blueprint as B
    from ..layout.record import Entity
    try:
        with open(path, encoding="utf-8") as f:
            raw = f.read()
    except OSError as err:
        return [], [Finding("literal", path, f"cannot read the Literal's file: {err}",
                            step="elaborate")]
    found = []

    def put(m):
        v = params.get(m.group(1))
        if v is None or type(v).__name__ == "Unset":
            found.append(Finding("unset-param", path, f"the file writes ${m.group(1)}, which "
                                 "the Literal was given no value for", step="elaborate",
                                 advice=f'Literal<file=..., {m.group(1)}=...>'))
            return m.group(0)
        s = str(v)
        if m.group(2):                  # M36: $name.MATE, the entity of name's tier
            from ..facts.catalog import TIER_MATES
            try:
                return catalog.tier_mate(s, m.group(2))
            except (KeyError, ValueError) as err:
                msg = str(err) if isinstance(err, ValueError) else f"{s} is no entity"
                found.append(Finding("tier-mate", path, f"the file writes {m.group(0)}: {msg}",
                                     step="elaborate",
                                     advice=" or ".join(f"${m.group(1)}.{w}" for w in TIER_MATES)
                                     + f", with ${m.group(1)} a belt, an underground or a "
                                     "splitter"))
                return m.group(0)
        # a list is written with no spaces, so it stays one attribute value: [a,b]
        return s.replace(", ", ",") if s[:1] == "[" else s
    text = _PARAM.sub(put, raw)
    if found:
        return [], found
    try:
        if text.lstrip()[:1] == "0" and "\n" not in text.strip():       # a blueprint string
            lay = B.from_blueprint(B.decode(text), catalog, node=node, owner="")
            rows = []
            for n, key in enumerate(sorted(lay.entities, key=T.natural_key), 1):
                e = lay.entities[key]
                rows.append((None, Entity(str(n), e.name, e.piece, e.attrs)))
            return rows, []
        if wires is None:
            return T.parse_entity_list(text, node, path), []
        import shlex
        from ..layout.record import WireRec
        body, links = [], []
        for line in text.splitlines():
            words = shlex.split(line, comments=True)
            if words[:1] == ["w"] and len(words) == 5:
                _, net, colour, a, b = words
                links.append(WireRec("" if net == "-" else net, colour, a, b))
                body.append("")
            else:
                body.append(line)
        rows = T.parse_entity_list("\n".join(body), node, path)
        keys = {e.key for _, e in rows}
        for w in links:
            if w.colour not in T.COLOURS or any(T.split_end("body/" + x)[0][5:] not in keys for x in (w.a, w.b)):
                raise ValueError(f"invalid Literal wire {w}")
        wires.extend(links)
        return rows, []
    except ValueError as err:
        return [], [Finding("literal", path, str(err), step="elaborate")]


def machine_of(entities: dict, port, root, catalog):
    """The machine a port stands on (M20): the key of the one machine among ``entities``
    (key -> Entity, in ``root``) whose footprint holds every cell of a cell port, or the cell
    of an edge port's edge. None when the port stands on no machine."""
    from ..asks.nominal import is_machine
    if port.cells is not None:
        want = set(port.cells.in_(root).cells(root))
    elif port.edge is not None:
        want = {port.edge.in_(root).at(root)[0]}
    else:
        return None
    if not want:
        return None
    for key in sorted(entities):
        e = entities[key]
        if not is_machine(e.name, catalog):
            continue
        x, y = e.piece.xy(root)
        if want <= set(catalog.cells(e.name, (x, y), e.piece.dir(root))):
            return key
    return None
