"""The judge's readings the router makes, once per content (S2, U1).

The router reads the judge to keep a result or not (a growth met, a second placing shorter): a
reading of one net on one layout is made once and given again for the same design, table and
catalog objects and a layout of the same entities. The cache is this module's one dict
(``_JUDGED``); reuse is invisible (U1).
"""
from __future__ import annotations

from .. import force as _force
from . import standing as st
from . import timing


#: the judge's readings of one net the router made last, by content (``judge_net``): a few, so a
#: reading the router asks for twice (the growth test's and the busy-lane pass's of one layout;
#: a second placing that came out as the first) is made once
_JUDGED: dict = {}


_JUDGED_MAX = 24


def _attr_word(v):
    try:
        hash(v)
        return v
    except TypeError:
        return repr(v)


def _layout_sig(layout) -> tuple:
    """Everything of ``layout`` the judge reads, as one hashable value: its entities (key, name,
    cell, direction, node, attributes), instances, nets, wires and area."""
    rows = []
    for k, e in layout.entities.items():
        p = e.piece
        rows.append((k, e.name, p._x, p._y, p._d, id(p._node), _attr_word(e.attrs)))
    rows.sort(key=lambda r: r[0])
    insts = tuple(sorted((p, r.kind, r.x, r.y, r.rot, _attr_word(r.area))
                         for p, r in layout.insts.items()))
    return (id(layout.node), tuple(rows), insts, tuple(layout.nets), _attr_word(layout.wires),
            _attr_word(layout.area))


def judge_net(design, layout, table, net, catalog=None):
    """The judge's reading of ``net`` on ``layout`` (``fk.judge.calls.judge_net``), made once for
    one content: the same design, table and catalog objects and a layout of the same entities
    give the reading made before. The readings are the router's to keep a result or not (S2, F1);
    a reading costs seconds where a net cannot be carried whole (the judge's first come)."""
    from ..judge import calls as judgecalls
    key = (id(design), id(table), id(catalog), net, _force.stated(), _layout_sig(layout))
    got = _JUDGED.get(key)
    if got is not None and got[0] is design and got[1] is table and got[2] is catalog:
        timing.count("judge readings reused")
        _JUDGED[key] = _JUDGED.pop(key)          # most recent last
        return got[3]
    with timing.span("judge readings made"):
        j = judgecalls.judge_net(design, layout, table, net, catalog=catalog)
    _JUDGED[key] = (design, table, catalog, j, layout.node)
    while len(_JUDGED) > _JUDGED_MAX:
        _JUDGED.pop(next(iter(_JUDGED)))
    return j


def net_met(design, layout, table, net, catalog=None):
    """Is ``net`` met on ``layout`` (S2: routed, connected, leaking nothing, its asks met)? True,
    False, or None when the judge has nothing on it: the judge's cheap reading
    (``fk.judge.calls.net_met``, the same answer as ``standing._satisfied`` of ``judge_net``,
    stopping at "not met" without the per-end solves), made once for one content as
    ``judge_net``'s readings are; a full reading of the same content already made answers it."""
    # TEST: S2 tests/test_router_pass25_net_met.py the router's met test is the judge's net_met
    from ..judge import calls as judgecalls
    sig = (id(design), id(table), id(catalog), net, _force.stated(), _layout_sig(layout))
    full = _JUDGED.get(sig)
    if full is not None and full[0] is design and full[1] is table and full[2] is catalog:
        timing.count("judge readings reused")
        return st._satisfied(full[3], net)
    key = ("met",) + sig
    got = _JUDGED.get(key)
    if got is not None and got[0] is design and got[1] is table and got[2] is catalog:
        timing.count("judge readings reused")
        _JUDGED[key] = _JUDGED.pop(key)
        return got[3]
    with timing.span("judge met readings made"):
        ok = judgecalls.net_met(design, layout, table, net, catalog=catalog)
    _JUDGED[key] = (design, table, catalog, ok, layout.node)
    while len(_JUDGED) > _JUDGED_MAX:
        _JUDGED.pop(next(iter(_JUDGED)))
    return ok


def net_carried(design, layout, table, net, catalog=None):
    """Is ``net`` carried as it stands on ``layout`` (S2)? ``(loose, met)``, the judge's
    ``net_carried``: joined at the loosest reach (each input lane reaching an output lane: every
    driver reaches some consumer, every consumer is reached by some driver), then met as the judge
    grades the net (its own reach, no leak, its asks). Made once for one content as
    ``net_met``'s readings are; a full reading of the same content already made answers it."""
    # TEST: S2 tests/test_router_p39_already_routed.py the router's carried test is the judge's
    from ..judge import calls as judgecalls
    sig = (id(design), id(table), id(catalog), net, _force.stated(), _layout_sig(layout))
    full = _JUDGED.get(sig)
    if full is not None and full[0] is design and full[1] is table and full[2] is catalog:
        timing.count("judge readings reused")
        jn = next((x for x in getattr(full[3], "nets", ()) if x.net == net), None)
        if jn is None:
            return None, None
        return jn.loose, bool(jn.loose and st._satisfied(full[3], net))
    key = ("carried",) + sig
    got = _JUDGED.get(key)
    if got is not None and got[0] is design and got[1] is table and got[2] is catalog:
        timing.count("judge readings reused")
        _JUDGED[key] = _JUDGED.pop(key)
        return got[3]
    with timing.span("judge carried readings made"):
        res = judgecalls.net_carried(design, layout, table, net, catalog=catalog)
    _JUDGED[key] = (design, table, catalog, res, layout.node)
    while len(_JUDGED) > _JUDGED_MAX:
        _JUDGED.pop(next(iter(_JUDGED)))
    return res


def part_carried(design, layout, table, unit, parts, catalog=None):
    """Is the part of a joined net inside module ``unit`` (its nets ``parts``) carried by what
    stands inside the module's area (B9, S2, pass 44)? The judge's ``part_carried``:
    ``(loose, met, missing text)``, made once for one content as the other readings are."""
    from ..judge import calls as judgecalls
    sig = ("part", id(design), id(table), id(catalog), unit, tuple(sorted(parts)),
           _force.stated(), _layout_sig(layout))
    got = _JUDGED.get(sig)
    if got is not None and got[0] is design and got[1] is table and got[2] is catalog:
        timing.count("judge readings reused")
        return got[3]
    with timing.span("judge part readings made (standing inside)"):
        res = judgecalls.part_carried(design, layout, table, unit, parts, catalog=catalog)
    _JUDGED[sig] = (design, table, catalog, res, layout.node)
    while len(_JUDGED) > _JUDGED_MAX:
        _JUDGED.pop(next(iter(_JUDGED)))
    return res
