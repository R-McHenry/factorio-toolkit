"""Step data searched by net, role, kind, area and instance path (B11).

One call for every kind of step data: a design's connections and ports, a layout's entities, an
ask table's rows, a judge table's rows. The answer is a tuple of the rows themselves.
"""
from __future__ import annotations

__all__ = ["search"]


def search(data, *, net=None, role=None, kind=None, area=None, path=None, name=None) -> tuple:
    """The rows of ``data`` that match every filter given.

    - ``net``: a net path, or a glob (``mall/*``)
    - ``role``: ``driver`` or ``consumer``
    - ``kind``: a port kind, an instance kind, or for a layout an entity type (``inserter``)
    - ``area``: a box ``(x0, y0, x1, y1)`` in the data's own system, or ``X0,Y0,X1,Y1`` (G5)
    - ``path``: an instance path, or a glob; matches the thing and everything inside it
    - ``name``: a prototype name (layouts)
    """
    # STUB: dispatch on the type of data; one matcher for each filter
    # TEST: B11 each filter alone and together, on a Design, a Layout, an AskTable and a Judged
    raise NotImplementedError
