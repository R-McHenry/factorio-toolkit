"""A rename is a rename (67-router-keep R1, PLAN-PASTE B8).

Until 3.4.3 an instance renamed in the source (``gm = Gears`` to ``gm2 = Gears``) was a new
instance: every net under it had a new name (``gm/a`` to ``gm2/a``), so its committed routes and
port tiles were for nobody, and the route step laid them all again (TOOLKIT: "A renamed instance is
a new unit"). Now the place step pairs each instance the committed layout has and the new one
lacks with one the new layout has and the committed one lacks, when the two stand on the same
spot under the same parent, are the same kind, and hold the same instances (by kind, at the same
relative paths). The committed layout is then read with the old paths as the new ones: its
instances, machines, nets' carriers and their ``net=``, port records and wires. Everything after
(classify, the pinned routes, the port tiles) sees the same instance.

Only an exact pair is a rename: two candidates for one name, a move, or a change of kind is not
(a rename and a move in one build is a new instance, as before).
"""
from __future__ import annotations

import dataclasses
import re

from . import fkp as fkpmod

_SPLIT = re.compile(r"([|+])")


def _parent(path):
    return path.rsplit("/", 1)[0] if "/" in path else ""


def _shape(lay, path):
    rec = lay.insts[path]
    inside = frozenset((p[len(path):], r.kind) for p, r in lay.insts.items()
                       if p.startswith(path + "/"))
    return (rec.kind, float(rec.x), float(rec.y), int(rec.rot or 0) % 4, inside)


def find(prev, new) -> dict:
    """{old path: new path} of the instances renamed between the committed layout ``prev`` and
    ``new`` (topmost only: a child moves with its parent's name)."""
    if prev is None or new is None:
        return {}
    gone = {p for p in prev.insts if p not in new.insts}
    born = {q for q in new.insts if q not in prev.insts}
    gone = sorted(p for p in gone if _parent(p) not in gone)
    born = sorted(q for q in born if _parent(q) not in born)
    if not gone or not born:
        return {}
    olds, news = {}, {}
    for p in gone:
        olds.setdefault((_parent(p), _shape(prev, p)), []).append(p)
    for q in born:
        news.setdefault((_parent(q), _shape(new, q)), []).append(q)
    out = {}
    for k, ps in olds.items():
        qs = news.get(k, [])
        if len(ps) == 1 and len(qs) == 1:
            out[ps[0]] = qs[0]
    return out


def path(s, ren):
    """Instance path (or a key under one) ``s`` with its renamed prefix."""
    for old, new in ren.items():
        if s == old or s.startswith(old + "/"):
            return new + s[len(old):]
    return s


def net(s, ren):
    """A net name (a lane pair ``a|b``, an inserter's ``a+b``) with each part renamed."""
    if not s or not ren:
        return s
    return "".join(part if part in ("|", "+", "") else path(part, ren)
                   for part in _SPLIT.split(s))


def key(k, ren):
    """An entity key: a carrier ``~net/...`` by its net's parts, any other by its path."""
    if k.startswith("~"):
        return "~" + net(k[1:], ren)
    return path(k, ren)


def entity(e, ren):
    """``e`` under its new key and nets, at the same place: its piece kept, in its node."""
    attrs = dict(e.attrs)
    if "net" in attrs:
        attrs["net"] = net(attrs["net"], ren)
    return dataclasses.replace(e, key=key(e.key, ren), attrs=attrs)


def _end(end, ren):
    k, port = fkpmod.split_end(end)
    return key(k, ren) + (f".{port}" if port else "")


def layout(lay, ren):
    """A copy of ``lay`` with every instance in ``ren`` read under its new path."""
    if lay is None or not ren:
        return lay
    insts = {}
    for p, r in lay.insts.items():
        q = path(p, ren)
        insts[q] = fkpmod.Inst(q, r.kind, dict(r.params), r.x, r.y, r.rot, r.sig)
    ents = {}
    for e in lay.entities.values():
        n = entity(e, ren)
        ents[n.key] = n
    ports = {}
    for rk, rec in lay.ports.items():
        inst, _dot, name = rk.rpartition(".")
        nk = f"{path(inst, ren)}.{name}"
        ports[nk] = fkpmod.PortRec(nk, rec.x, rec.y, rec.dir, rec.lane, rec.items)
    wires = fkpmod.sort_wires(fkpmod.Wire(net(w.net, ren), w.colour, _end(w.a, ren),
                                          _end(w.b, ren)) for w in lay.wires)
    wirenets = {net(n, ren): fkpmod.WireNet(net(n, ren), w.colour)
                for n, w in lay.wirenets.items()}
    return lay.copy(insts=insts, entities=ents, ports=ports, wires=wires, wirenets=wirenets)


def records(recs, ren):
    """The design database's net records (``fkcore.design.read_all``) under the new names."""
    if not ren:
        return recs
    out = {}
    for n, rec in recs.items():
        rec = dict(rec)
        rec["net"] = net(n, ren)
        rec["ents"] = [entity(e, ren) for e in rec.get("ents") or ()]
        rec["seed"] = [key(k, ren) for k in rec.get("seed") or ()]
        out[rec["net"]] = rec
    return out
