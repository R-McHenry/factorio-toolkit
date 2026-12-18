"""Helpers for the judge and router tests: a design from inline source, its ask table, the
standing layout, hand-placed route pieces, a route and a judge call.

Rows of hand-placed pieces are written like layout lines without the ``e``:
``KEY NAME x,y [DIR] [k=v ...]`` (each entity at its origin cell, G11; directions N E S W; an
inserter faces the side it picks from; both ends of an underground face the flow and carry
``ug=in`` / ``ug=out``). A row whose key starts with ``~`` is a route piece of that net.

The force is stated by each test module that needs hands (``setUpModule`` / ``tearDownModule``,
as ``tests/test_sushi.py`` does); the helpers state none.
"""
import os
import tempfile

from fk.asks import step as asks_step
from fk.design import elaborate
from fk.facts.catalog import Catalog
from fk.layout import text as fkp_text

_CAT = []


def cat():
    if not _CAT:
        _CAT.append(Catalog.load())
    return _CAT[0]


#: modules every source below may use: a chest with an item port on its one cell
HEAD = '''
import Chest from "machines.fk"
module Src<item, entity = iron-chest> box (0, 0) (0, 0) {
  c = Chest<entity=$entity> @(0, 0)
  port take: out $item @cells (0, 0)
}
module Dst<item, entity = iron-chest> box (0, 0) (0, 0) {
  c = Chest<entity=$entity> @(0, 0)
  port fill: in $item @cells (0, 0)
}
'''


def design(src, files=None, head=True):
    """Elaborate ``src`` (with ``HEAD`` before it unless ``head`` is false) from a temporary
    folder; ``files`` are other files written beside it ({name: text})."""
    with tempfile.TemporaryDirectory() as d:
        for name, body in (files or {}).items():
            with open(os.path.join(d, name), "w", encoding="utf-8") as f:
                f.write(body)
        p = os.path.join(d, "t.fk")
        with open(p, "w", encoding="utf-8") as f:
            f.write((HEAD if head else "") + src)
        return elaborate(p, catalog=cat())


def asks(d):
    return asks_step.asks(d, catalog=cat())


def standing(d):
    from fk.router.standing import standing_layout
    return standing_layout(d)


def piece(layout, row):
    """One entity of ``layout`` from a row ``KEY NAME x,y [DIR] [k=v ...]``."""
    words = row.split()
    key, name, xy = words[0], words[1], words[2]
    x, y = (int(v) for v in xy.split(","))
    d = None
    attrs = {}
    for w in words[3:]:
        if "=" in w:
            k, v = w.split("=", 1)
            attrs[k] = v
        else:
            d = fkp_text.DIR_NAMES.index(w)
    return layout.entity(key, name, x, y, d, attrs)


def lay(layout, rows, remove=()):
    """``layout`` with the pieces of ``rows`` added (and the keys ``remove`` taken out)."""
    add = [piece(layout, r) for r in rows]
    return layout.with_entities(add=[e for e in add if e.key not in set(remove)],
                                remove=remove)


def belts(prefix, y, x0, x1, d="E", net="n", name="transport-belt"):
    """A straight run of belts from x0 to x1 - 1 on row y."""
    step = 1 if x1 >= x0 else -1
    return [f"{prefix}{abs(x)} {name} {x},{y} {d} net={net}" for x in range(x0, x1, step)]


def judge(d, layout, table=None, **kw):
    from fk.judge import calls
    return calls.judge(d, layout, table if table is not None else asks(d), catalog=cat(), **kw)


def route(d, layout=None, table=None, **kw):
    from fk.router import calls
    return calls.route(d, layout if layout is not None else standing(d),
                       table if table is not None else asks(d), catalog=cat(), **kw)


def rows_of(judged, net=None):
    return {r.port: r for r in judged.rows if net is None or r.net == net}


def codes(result, code):
    return [f for f in result.findings if f.code == code]


def dump(layout):
    return fkp_text.dumps(layout, cat())


def counts(layout, owner_prefix="~"):
    """{entity name: count} of the route pieces of a layout."""
    out = {}
    for e in layout.entities.values():
        if e.owner.startswith(owner_prefix):
            out[e.name] = out.get(e.name, 0) + 1
    return out
