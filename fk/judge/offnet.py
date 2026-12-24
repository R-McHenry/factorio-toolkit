"""The design's own belts that no net reaches (J9).

A net says what a belt carries and where it goes, and the judge reads belts through nets alone. A
belt of the design's own (a Literal's) that no net's items can come to is carried by nothing the
judge reads: turned round, or with a piece missing, it judges the same. So it is counted
(``Verdict.unchecked``) and reported, a finding for each stretch of such belts that join one
another, with its open ends: the places a port goes for a net to take the stretch in. A line that
nothing of the design feeds and that comes whole onto a net's belt (an output belt that starts a
cell before the first hand) is a warning and is not counted.

A net's items are followed from each of its drivers, by the lane physics (``leaks.trace``), and
from the drivers of every net it is joined from: a module's own net takes in the module's belts
whether or not what feeds the module is joined yet. Belts are transport belts, undergrounds and
splitters. A belt of the layout that is no part of the design (what stands beside it) is not
counted, nor one of a Literal that its module's ports speak for (``flat.shut``, J10).
"""
from __future__ import annotations

from ..geom import cells as _cells
from ..layout.record import owner_kind
from ..report import Finding
from . import flat as flatmod
from . import lanes as lanesmod
from . import leaks as leaksmod

__all__ = ["owned", "off_net", "findings"]

BELTS = frozenset({"transport-belt", "underground-belt", "splitter"})
#: stretches reported one by one, the largest first; the rest are counted in one more finding
STRETCHES = 8
#: ends named in one finding
ENDS = 6


def owned(design, flat, graph) -> list:
    """The keys of the design's own belts in a layout's carrier graph, but those of a Literal its
    module's ports speak for (``flat.shut``, J10)."""
    return [k for k, n in graph.nodes.items() if n.kind in BELTS
            and owner_kind(n.owner) == "instance" and n.owner in design.instances
            and n.owner not in flat.shut]


def off_net(design, flat, lg, edges=None) -> list:
    """The keys of the design's own belts that no net's items can come to, in key order.
    ``edges``: those the router chose for unpinned ports, as ``flatten`` takes them."""
    # TEST: J9 tests/test_judge_offnet.py
    mine = owned(design, flat, lg.graph)
    if not mine:
        return []
    seeds = []
    for c in flatmod.givers(design, flat, edges):
        seeds += [(nid, c.net) for nid in lanesmod.nodes_of(lg, c)]
    have = leaksmod.trace(lg, flat, seeds)[0]
    on = {nid[0] for nid, labels in have.items() if labels}
    return [k for k in mine if k not in on]


def _ahead(g, n) -> list:
    """The keys standing on the cells a belt faces."""
    dx, dy = _cells.side_step(_cells.side_of_dir(n.dir))
    return [g.at[c] for c in ((x + dx, y + dy) for x, y in n.tiles) if c in g.at]


def _stretches(g, keys) -> list:
    """``keys`` in the groups that join one another, or run into one another, the largest first."""
    near = {k: [] for k in keys}
    for k in keys:
        for b in (*(b for b, _via in g.succ.get(k, ())), *_ahead(g, g.nodes[k])):
            if b in near:
                near[k].append(b)
                near[b].append(k)
    out, seen = [], set()
    for first in keys:
        if first in seen:
            continue
        seen.add(first)
        got = [first]
        for k in got:                       # grows as it is read
            new = [b for b in dict.fromkeys(near[k]) if b not in seen]
            seen.update(new)
            got += new
        out.append(sorted(got, key=lambda k: (g.nodes[k].cell[1], g.nodes[k].cell[0])))
    return sorted(out, key=lambda s: (-len(s), s[0]))


def _edges(n, side) -> str:
    """The edges of a belt on ``side`` as a port writes them; a splitter's halves are a choice."""
    return " or ".join(f"{x},{y} {side}" for x, y in n.tiles)


def _ends(g, stretch):
    """(ins, outs, onto, stops): where the stretch starts with nothing feeding it and ends with
    nothing taking from it, each as a port writes the edge; the cells of other belts it feeds;
    and, as text, the places a belt of it runs into a belt that takes nothing from it, and its
    underground ends that pair with none."""
    ins, outs, onto, stops = [], [], [], []
    mine = set(stretch)
    for k in stretch:
        n = g.nodes[k]
        x, y = n.cell
        ahead = _cells.side_of_dir(n.dir)
        behind = _cells.turn_side(ahead, 2)
        onto += [g.nodes[b].cell for b, _via in g.succ.get(k, ())
                 if b not in mine and g.nodes[b].kind in BELTS]
        if n.kind == "underground-belt" and n.ug is None:
            stops.append(f"the underground at {x},{y} does not say which end it is (ug=in or "
                         "ug=out)")
            continue
        if not g.pred.get(k):
            if n.ug == "out":
                stops.append(f"the underground exit at {x},{y} has no entrance")
            else:
                ins.append((n, behind))
        if not g.succ.get(k):
            if n.ug == "in":
                stops.append(f"the underground entrance at {x},{y} has no exit")
                continue
            m = next((g.nodes[b] for b in _ahead(g, n) if g.nodes[b].kind in BELTS), None)
            if m is None:
                outs.append((n, ahead))
            elif m.kind != "underground-belt" or m.ug is not None:
                stops.append(f"{x},{y} runs into the {m.name} at {m.cell[0]},{m.cell[1]}, which "
                             "takes nothing from it")
    return ins, outs, onto, stops


def _some(texts) -> str:
    more = len(texts) - ENDS
    return "; ".join(texts[:ENDS]) + (f"; {more} more" if more > 0 else "")


def _port(way, end) -> str:
    n, side = end
    x, y = n.tiles[0]
    return f"port NAME: {way} ITEM @({x}, {y}, {side})"


def _lead_in(g, stretch, ends) -> bool:
    """Is a stretch a lead-in: nothing of the design puts anything on it, nothing takes from it,
    and every belt of it comes onto a net's belt? Its way is whole then (a belt of it turned
    round or missing ends it short of the net), and in the design it is empty."""
    _ins, outs, onto, stops = ends
    mine = set(stretch)
    return bool(onto) and not outs and not stops and not any(
        b not in mine for k in stretch for b, _via in g.pred.get(k, ())) and all(
        b in mine or g.nodes[b].kind in BELTS for k in stretch for b, _via in g.succ.get(k, ()))


def _said(g, s, ends) -> Finding:
    """The ``unchecked`` finding of one stretch."""
    ins, outs, onto, stops = ends
    owners = list(dict.fromkeys(g.nodes[k].owner for k in s))
    x, y = g.nodes[s[0]].cell
    many = len(s) != 1
    msg = (f"{len(s)} belt{'s' if many else ''} from {x},{y} that no net reaches: nothing says "
           f"what {'they carry' if many else 'it carries'}, so nothing is checked there.")
    if ins:
        msg += f" Starts: {_some([_edges(*e) for e in ins])}."
    if outs:
        msg += f" Ends: {_some([_edges(*e) for e in outs])}."
    if onto:
        msg += f" Feeds a net's belt at {_some([f'{a},{b}' for a, b in onto])}."
    if stops:
        msg += f" Broken: {_some(stops)}."
    if not (ins or outs or onto or stops):
        msg += " It has no open end."
    if all("/" not in o for o in owners):
        how = "write a port at each end and a net between them; a net its belts already carry " \
              "has nothing placed for it"
        if ins and outs:
            how += f": {_port('in', ins[0])}  {_port('out', outs[0])}  net NAME: IN -> OUT"
    else:
        how = "write the net in the module that holds them, between ports of its own"
    where = owners[0] + (f" and {len(owners) - 1} more" if len(owners) > 1 else "")
    return Finding("unchecked", where, msg, step="judge", advice=how)


def _said_lead_in(g, s, ends) -> Finding:
    ins, _outs, onto, _stops = ends
    x, y = g.nodes[s[0]].cell
    start = _some([_edges(*e) for e in ins]) or f"{x},{y}"
    return Finding(
        "lead-in", g.nodes[s[0]].owner,
        f"{len(s)} belt{'s' if len(s) != 1 else ''} from {start} onto a net's belt at "
        f"{_some([f'{a},{b}' for a, b in onto])}, and nothing in the design feeds "
        f"{'them' if len(s) != 1 else 'it'}: what comes in there is on no net", step="judge",
        advice="where another layout feeds it, write an in port there and name it in the net",
        warning=True)


def findings(g, keys) -> tuple:
    """(findings, how many belts the verdict counts): an ``unchecked`` finding for each stretch
    of ``keys`` (``off_net``'s), and a ``lead-in`` warning, not counted, for each that is one."""
    read = [(s, _ends(g, s)) for s in _stretches(g, keys)]
    leads = [r for r in read if _lead_in(g, *r)]
    off = [r for r in read if r not in leads]
    out = [_said(g, *r) for r in off[:STRETCHES]]
    if off[STRETCHES:]:
        out.append(Finding(
            "unchecked", f"{len(off) - STRETCHES} more stretches",
            f"{sum(len(s) for s, _e in off[STRETCHES:])} belts that no net reaches, besides "
            "those named", step="judge"))
    out += [_said_lead_in(g, *r) for r in leads[:STRETCHES]]
    if leads[STRETCHES:]:
        out.append(Finding("lead-in", f"{len(leads) - STRETCHES} more",
                           "lines onto a net's belt that nothing in the design feeds, besides "
                           "those named", step="judge", warning=True))
    return tuple(out), sum(len(s) for s, _e in off)
