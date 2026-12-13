"""Step data searched by net, role, kind, area and instance path (B11).

One call for every kind of step data: a design's connections and ports, a layout's entities, an
ask table's rows, a judge table's rows. The answer is a tuple of the rows themselves.
"""
from __future__ import annotations

from fnmatch import fnmatchcase

__all__ = ["search"]


def _glob(pat, text) -> bool:
    return text is not None and (text == pat or fnmatchcase(text, pat))


def _under(pat, path) -> bool:
    """``path`` is the thing ``pat`` names, or inside it."""
    if path is None:
        return False
    parts = path.split("/")
    return any(_glob(pat, "/".join(parts[:n])) for n in range(1, len(parts) + 1)) or pat == ""


def _box(area):
    if area is None:
        return None
    if isinstance(area, str):
        from ..geom import cells as C
        return C.area(area)
    return tuple(area)


def _in(box, cells) -> bool:
    x0, y0, x1, y1 = box
    return any(x0 <= x <= x1 and y0 <= y <= y1 for x, y in cells)


def search(data, *, net=None, role=None, kind=None, area=None, path=None, name=None,
           catalog=None) -> tuple:
    """The rows of ``data`` that match every filter given.

    - ``net``: a net path, or a glob (``mall/*``)
    - ``role``: ``driver`` or ``consumer``
    - ``kind``: a port kind, an instance kind, or for a layout an entity type (``inserter``)
    - ``area``: a box ``(x0, y0, x1, y1)`` in the data's own system, or ``X0,Y0,X1,Y1`` (G5)
    - ``path``: an instance path, or a glob; matches the thing and everything inside it
    - ``name``: a prototype name (layouts)

    A design gives ``(net, connection)`` pairs when ``net`` or ``role`` is asked for, else its
    ports (or its instances when ``kind`` is an instance kind). A layout gives entities. A table
    gives its rows.
    """
    # TEST: B11 each filter alone and together, on a Design, a Layout, an AskTable and a Judged
    from .model import Design, MODULE, STACK, LITERAL
    from ..layout.record import Layout, key_owner, owner_kind
    box = _box(area)
    if isinstance(data, Design):
        root = data.root

        def port_ok(p):
            if path is not None and not _under(path, p.instance or "") and not _glob(path, p.path):
                return False
            if box is not None:
                v = data.resolved(p.path)
                if v is None:
                    return False
                cells = v.cells(root) if hasattr(v, "cells") else [v.at(root)[0]]
                if not _in(box, cells):
                    return False
            return True
        if kind in (MODULE, STACK, LITERAL):
            return tuple(i for i in data.instances.values() if i.kind == kind
                         and (path is None or _under(path, i.path)))
        if net is not None or role is not None:
            return tuple((n, c) for n in data.nets.values() if net is None or _glob(net, n.path)
                         or _glob(net, n.joined)
                         for c in n.connections
                         if (role is None or c.role == role)
                         and (kind is None or data.ports[c.port].kind == kind)
                         and port_ok(data.ports[c.port]))
        return tuple(p for p in data.ports.values() if (kind is None or p.kind == kind)
                     and port_ok(p))
    if isinstance(data, Layout):
        if catalog is None and (kind is not None or box is not None):
            from ..facts.catalog import Catalog
            catalog = Catalog.load()
        out = []
        for e in data.entities.values():
            owner = key_owner(e.key)
            if name is not None and e.name != name:
                continue
            if kind is not None and catalog.kind(e.name) != kind:
                continue
            if net is not None and not (owner_kind(owner) == "net" and _glob(net, owner[1:])):
                continue
            if path is not None and not (owner_kind(owner) == "instance" and _under(path, owner)):
                continue
            if box is not None and not _in(box, data.cells(catalog, e)):
                continue
            out.append(e)
        return tuple(out)
    rows = getattr(data, "rows", None)
    if rows is None:
        raise TypeError(f"search: {type(data).__name__} is not a design, a layout or a table")
    out = []
    for r in rows:
        if net is not None and not _glob(net, getattr(r, "net", None)):
            continue
        if role is not None and getattr(r, "role", None) != role:
            continue
        port = getattr(r, "port", None) or ""
        if path is not None and not _under(path, port.split(".")[0]) and not _glob(path, port):
            continue
        if kind is not None and getattr(r, "kind", None) != kind:
            continue
        if name is not None and name not in (getattr(r, "items", None) or ()):
            continue
        out.append(r)
    return tuple(out)
