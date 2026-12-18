"""Circuit wires carried on the power poles that stand in a layout (Y9, Y18; NOTES pass 33).

``place_wires(..., ride=...)`` hands a wire here. The wire is placed over a graph whose nodes are its
own ends and every power pole of the layout (an electric pole a wire does not own, Y13), two
nodes joined when they are within circuit reach of each other (the lesser of the two kinds'
``circuit_reach``, read from the game: 7.5 small, 9 medium, 32 big, 18 substation; Q9). The
terminals are the wire's ends and, for a wire given a span, every pole of the span. They are
joined by the shortest tree the graph gives (Mehlhorn's: one search from every terminal at once,
the cheapest bridge between each two terminals' regions, a spanning tree of those, each bridge
expanded to its path, cycles cut, branches that end at no terminal pruned). Cost is the wire's
length, ties by the number of segments, so an end enters at the pole nearest it and two ends in
reach of each other are joined directly.

Only where the graph leaves terminals apart are wire-only poles placed, as ``place_wires`` places
them (owned ``=<wire path>``, on free cells, no copper): parts are joined one at a time, the
nearest first, each by the chain with the fewest new poles; a power pole is a free step on it.

One colour, one network (Y3, Y7): a pole that carries a red wire carries no second red wire,
because the game would join the two into one network and each wire's readers would read the
other's drivers. A riding wire does not use a pole another wire of its colour rides or ends on
(it goes round, or on poles of its own); a span that names such a pole is a finding and the wire
is not placed (Y10). ``merges`` reads any layout for two wire nets of one colour joined by a row.
"""
from __future__ import annotations

import heapq
import math
from collections import defaultdict

from ..covers import areas as A
from ..geom import reach as R
from ..layout.record import WireRec, owner_kind
from ..layout.text import split_end
from ..report import Finding, Misuse
from .wires import connector_id

__all__ = ["power_poles", "merges", "ride_one"]

DEFAULT_ID = "0"                # a pole with no ``power`` attribute is of the default net (M26)
_CAP = 300000                   # nodes one bridge search may settle
_EPS = 1e-6                     # a segment's share of the cost beside its length (ties by count)


# -- which poles -----------------------------------------------------------------------------------

def _is_power_pole(cat, e):
    return A.is_pole(cat, e.name) and owner_kind(e.owner) != "wire"


def _networks(layout, cat):
    """{pole key: network index}: the layout's power poles joined by its copper rows, or by
    reach and power id when it has none (what ``check_power`` reads, Q6, Q11)."""
    poles = {k: e for k, e in layout.entities.items() if _is_power_pole(cat, e)}
    parent = {k: k for k in poles}

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    copper = [w for w in layout.wires if w.colour == "copper"]
    if copper:
        for w in copper:
            a, b = split_end(w.a)[0], split_end(w.b)[0]
            if a in poles and b in poles:
                parent[find(a)] = find(b)
    else:
        info = sorted(((A.entity_centre2(layout, e, cat), A.pole_reach(cat, e.name),
                        str(e.attr("power") or DEFAULT_ID), k) for k, e in poles.items()))
        far = 2 * max((r for _c, r, _p, _k in info), default=0)
        for i, (ca, ra, pa, ka) in enumerate(info):
            for cb, rb, pb, kb in info[i + 1:]:
                if cb[0] - ca[0] > far:
                    break
                if pa == pb and R.within_wire(ca, cb, ra, rb):
                    parent[find(ka)] = find(kb)
    roots = sorted({find(k) for k in poles}, key=A.natkey)
    index = {r: i for i, r in enumerate(roots)}
    return {k: index[find(k)] for k in poles}


def power_poles(layout, *, power=None, network=None, serving=None, catalog=None) -> tuple:
    """The keys of the layout's power poles (every electric pole a wire does not own: the
    covers' and the player's), in natural order: all of them, or those of power net id
    ``power`` (the pole's ``power`` attribute, else ``"0"``, M26), or those of the electric
    network the pole ``network`` stands on (joined by the layout's copper rows, Q6), or those
    whose supply area holds a cell of an entity of the instance ``serving`` or below it (Q4).
    Given together, a pole must meet each. What a script gives ``place_wires(span=...)``."""
    from ..facts import catalog as _catalog
    cat = catalog or _catalog.Catalog.load()
    ents = layout.entities
    keys = [k for k, e in ents.items() if _is_power_pole(cat, e)]
    if power is not None:
        keys = [k for k in keys if str(ents[k].attr("power") or DEFAULT_ID) == str(power)]
    if network is not None:
        if network not in ents or not _is_power_pole(cat, ents[network]):
            raise Misuse(f"power_poles: {network!r} is no power pole of the layout")
        nets = _networks(layout, cat)
        keys = [k for k in keys if nets[k] == nets[network]]
    if serving is not None:
        pre = serving.rstrip("/") + "/"
        boxes = [A.entity_box(layout, e, cat) for k, e in ents.items()
                 if k.startswith(pre) and owner_kind(e.owner) == "instance"
                 and not A.is_pole(cat, e.name)]
        if not boxes:
            raise Misuse(f"power_poles: no entity of the layout is of instance {serving!r}")
        keys = [k for k in keys
                if any(R.cells_in_area(b, A.supply_box_at(cat, ents[k].name, layout.xy(ents[k]),
                                                          layout.dir(ents[k])))
                       for b in boxes)]
    return tuple(sorted(keys, key=A.natkey))


# -- one colour, one network ----------------------------------------------------------------------

def _node(text, colour):
    k, port = split_end(text)
    return (k, connector_id("" if port in (None, "circuit") else port, colour) or 0)


def merges(layout, *, written=()) -> tuple:
    """Findings ``wire-merged``: two wire nets of one colour whose rows meet on one connector
    of the layout, so the game makes them one network (Y3, Y19). ``written``: {(entity, connector
    word, colour)} ends the source itself puts two wires on (Y7 reports those at elaboration),
    left out here."""
    parent = {}

    def find(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    rows = [w for w in layout.wires if w.colour in ("red", "green")]
    for w in rows:
        a, b = (w.colour,) + _node(w.a, w.colour), (w.colour,) + _node(w.b, w.colour)
        parent[find(a)] = find(b)
    nets = defaultdict(set)
    at = defaultdict(lambda: defaultdict(set))        # root -> node -> nets
    for w in rows:
        for end in (w.a, w.b):
            n = (w.colour,) + _node(end, w.colour)
            nets[find(n)].add(w.net)
            at[find(n)][n].add(w.net)
    skip = {(c, k, connector_id("" if p in (None, "circuit") else p, c) or 0)
            for k, p, c in written}
    out = []
    for root, ns in sorted(nets.items(), key=lambda kv: sorted(kv[1])):
        if len(ns) < 2:
            continue
        shared = sorted((n for n, by in at[root].items() if len(by) > 1 and n not in skip),
                        key=lambda n: A.natkey(n[1]))
        if not shared:
            continue
        colour = root[0]
        names = sorted(ns, key=A.natkey)
        out.append(Finding("wire-merged", names[1], f"{colour} wires {', '.join(names)} meet on "
                           f"{', '.join(n[1] for n in shared[:4])}"
                           f"{' ...' if len(shared) > 4 else ''}: the game makes them one "
                           "network, so each one's readers see the others' drivers",
                           step="place_wires",
                           advice="give one of them the other colour in source, or keep them "
                                  "on different poles"))
    return tuple(out)


# -- one riding wire -------------------------------------------------------------------------------

def _graph(nodes):
    """Adjacency {i: [(j, cost)]} of nodes [(text, c2, reach)] within circuit reach."""
    order = sorted(range(len(nodes)), key=lambda i: (nodes[i][1][0], i))
    far = 2 * max(n[2] for n in nodes)
    adj = defaultdict(list)
    for a_pos, i in enumerate(order):
        ci, ri = nodes[i][1], nodes[i][2]
        for j in order[a_pos + 1:]:
            cj, rj = nodes[j][1], nodes[j][2]
            if cj[0] - ci[0] > far:
                break
            if R.within_wire(ci, cj, ri, rj):
                w = math.sqrt(R.dist2_sq(ci, cj)) / 2 + _EPS
                adj[i].append((j, w))
                adj[j].append((i, w))
    for i in adj:
        adj[i].sort()
    return adj


def _steiner(n, adj, terms):
    """Mehlhorn's tree over ``terms`` in the graph: a set of edges (i, j), i < j; terminals the
    graph cannot join are left in parts of their own."""
    dist, src, pred = {}, {}, {}
    heap = [(0.0, t, t, None) for t in terms]
    heapq.heapify(heap)
    while heap:
        d, v, s, p = heapq.heappop(heap)
        if v in dist:
            continue
        dist[v], src[v], pred[v] = d, s, p
        for u, w in adj.get(v, ()):
            if u not in dist:
                heapq.heappush(heap, (d + w, u, s, v))
    bridge = {}
    for v in dist:
        for u, w in adj.get(v, ()):
            if u in dist and src[u] != src[v] and v < u:
                key = tuple(sorted((src[u], src[v])))
                c = dist[u] + w + dist[v]
                if key not in bridge or (c, v, u) < bridge[key][:3]:
                    bridge[key] = (c, v, u, w)
    parent = {t: t for t in terms}

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    edges = {}
    for (s1, s2), (c, v, u, w) in sorted(bridge.items(), key=lambda kv: (kv[1][0], kv[0])):
        if find(s1) == find(s2):
            continue
        parent[find(s1)] = find(s2)
        edges[(min(v, u), max(v, u))] = w
        for x in (v, u):
            while pred[x] is not None:
                y = pred[x]
                edges[(min(x, y), max(x, y))] = next(ww for z, ww in adj[x] if z == y)
                x = y
    # cut cycles (a spanning tree of the union), then prune branches ending at no terminal
    par = {}

    def f2(a):
        par.setdefault(a, a)
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    tree = set()
    for (i, j), w in sorted(edges.items(), key=lambda kv: (kv[1], kv[0])):
        if f2(i) != f2(j):
            par[f2(i)] = f2(j)
            tree.add((i, j))
    ts = set(terms)
    while True:
        deg = defaultdict(int)
        for i, j in tree:
            deg[i] += 1
            deg[j] += 1
        cut = {e for e in tree if (deg[e[0]] == 1 and e[0] not in ts)
               or (deg[e[1]] == 1 and e[1] not in ts)}
        if not cut:
            return tree
        tree -= cut


def _parts(n, tree, terms):
    """The terminals' parts under ``tree``: [set of node indices], the first holding terms[0]."""
    parent = list(range(n))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for i, j in tree:
        parent[find(i)] = find(j)
    groups = {}
    for i in range(n):
        groups.setdefault(find(i), set()).add(i)
    out, seen = [], set()
    for t in terms:
        r = find(t)
        if r not in seen:
            seen.add(r)
            out.append(groups[r])
    return out


def ride_one(net, ends, ents, layout, cat, pole, spots, riders, span, taken, end_text):
    """A riding wire's rows, its new wire-only pole entities and its report phrase; or a
    ``Finding``. ``ends`` the wire's ends (WireEnd), ``ents`` their entities; ``riders`` the power
    poles it may use [(key, entity)], in natural order; ``span`` pole keys it must reach;
    ``taken`` {pole key: other wire} of poles a wire of its colour already carries."""
    from .place import HOP_PAD
    busy = sorted({k for k in span if k in taken}, key=A.natkey)
    if busy:
        return Finding("wire-pole-taken", net.path,
                       f"{net.colour} wire {taken[busy[0]]} already rides "
                       f"{', '.join(busy[:4])}{' ...' if len(busy) > 4 else ''}: two wires of one "
                       "colour on one pole are one network in the game (Y3), so the span is not "
                       "placed", line=net.line or None, step="place_wires",
                       advice="give one of the wires the other colour in source")
    end_keys = {e.entity for e in ends}
    nodes = [(end_text(e.entity, e.connector), A.entity_centre2(layout, x, cat),
              cat.circuit_reach(x.name)) for e, x in zip(ends, ents)]
    pole_at = {}
    for k, e in riders:
        if k in end_keys or k in taken:
            continue
        pole_at[k] = len(nodes)
        nodes.append((k, A.entity_centre2(layout, e, cat), cat.circuit_reach(e.name)))
    terms = list(range(len(ends))) + [pole_at[k] for k in sorted(span, key=A.natkey)
                                      if k in pole_at]
    terms = list(dict.fromkeys(terms))
    if len(terms) < 2:
        return ([], [], "", ())
    adj = _graph(nodes)
    tree = parts = None
    if span:
        # a spanned wire keeps to its span's poles where they join it (a network's, a power
        # net's, a module's), so it serves that and no more; others only where they do not
        own = set(terms)
        sub = {i: [(j, w) for j, w in nb if j in own] for i, nb in adj.items() if i in own}
        tree = _steiner(len(nodes), sub, terms)
        parts = _parts(len(nodes), tree, terms)
        if len(parts) > 1:
            tree = None
    if tree is None:
        tree = _steiner(len(nodes), adj, terms)
        parts = _parts(len(nodes), tree, terms)
    # parts the power poles leave apart: joined by chains of wire-only poles, nearest first
    snapshot = set(spots.placed)
    mine, new_ents, links = [], [], []           # links: [(text a, text b)] along new poles
    while len(parts) > 1:
        home = parts[0]
        best = None
        for pi, part in enumerate(parts[1:], 1):
            for i in home:
                for j in part:
                    d = R.dist2_sq(nodes[i][1], nodes[j][1])
                    if best is None or (d, pi, i, j) < best:
                        best = (d, pi, i, j)
        _d, pi, i, j = best
        path = _bridge(net, layout, cat, pole, spots, mine, new_ents, nodes, home, parts[pi], i, j,
                       HOP_PAD)
        if path is None:
            spots.placed.clear()
            spots.placed.update(snapshot)
            d = math.sqrt(R.dist2_sq(nodes[i][1], nodes[j][1])) / 2
            return Finding("wire-too-far", net.path,
                           f"{nodes[i][0]} to {nodes[j][0]} is {d:.1f} cells; no chain of power "
                           "poles joins them and no chain of new poles on free cells does",
                           line=net.line or None, step="place_wires",
                           advice="move them closer, or leave room for a pole between")
        links.extend(zip(path, path[1:]))
        parts[0] = home | parts[pi]
        del parts[pi]
    rows = [WireRec(net.path, net.colour, nodes[i][0], nodes[j][0]) for i, j in sorted(tree)]
    rows += [WireRec(net.path, net.colour, x, y) for x, y in links]
    used = sorted({nodes[v][0] for e in tree for v in e if v >= len(ends)}
                  | {t for ab in links for t in ab if t in pole_at}, key=A.natkey)
    phrase = "" if not used and not span else (
        f"on {len(used)} power pole{'s' if len(used) != 1 else ''}"
        + (f" ({len(span)} spanned)" if span else ""))
    return (rows, new_ents, phrase, tuple(used))


def _bridge(net, layout, cat, pole, spots, mine, new_ents, nodes, home, part, i, j, pad):
    """The chain joining ``home`` to ``part``: the texts of its nodes in order (a node of home
    first, one of part last) with the fewest new poles, then the fewest steps, then the shortest; a node of the
    graph (an end, a power pole) and a pole placed for this wire are free steps. The new poles are
    added to ``new_ents`` and taken in ``spots``; None when no chain is found."""
    from .place import _commit
    rn = cat.circuit_reach(pole)
    psize = cat.size(pole)
    lean = A.centre2_at(cat, pole, (0, 0), 0)
    a2, b2 = nodes[i][1], nodes[j][1]
    x0, x1 = min(a2[0], b2[0]) // 2 - pad, max(a2[0], b2[0]) // 2 + pad
    y0, y1 = min(a2[1], b2[1]) // 2 - pad, max(a2[1], b2[1]) // 2 + pad
    inbox = [v for v in range(len(nodes)) if x0 <= nodes[v][1][0] // 2 <= x1
             and y0 <= nodes[v][1][1] // 2 <= y1]
    info, best, back, heap, done, tie = {}, {}, {}, [], set(), 0
    for v in sorted(home):
        node = ("n", v)
        info[node], best[node], back[node] = (nodes[v][1], nodes[v][2]), (0, 0, 0), None
        heapq.heappush(heap, (0, 0, 0, v, node))
    while heap and len(done) < _CAP:
        new, steps, length, _t, node = heapq.heappop(heap)
        if node in done:
            continue
        done.add(node)
        c2, r = info[node]
        if node[0] == "n" and node[1] in part:
            seq, n = [], node
            while n is not None:
                seq.append(n)
                n = back[n]
            seq = seq[::-1]
            fresh = [x for x in seq if x[0] != "n"]
            keys = iter(_commit(net, layout, cat, pole, spots, mine, new_ents, fresh))
            return [nodes[x[1]][0] if x[0] == "n" else next(keys) for x in seq]
        cands = []
        for v in inbox:
            if ("n", v) not in done and R.within_wire(c2, nodes[v][1], r, nodes[v][2]):
                cands.append((("n", v), 0, nodes[v][1], nodes[v][2]))
        for idx, (_k, pc2, pr) in enumerate(mine):
            if R.within_wire(c2, pc2, r, pr):
                cands.append((("m", idx), 0, pc2, pr))
        step = min(r, rn)
        cx, cy = c2[0] / 2, c2[1] / 2
        for oy in range(max(y0, math.floor(cy - step) - psize[1]),
                        min(y1, math.ceil(cy + step) + psize[1]) + 1):
            for ox in range(max(x0, math.floor(cx - step) - psize[0]),
                            min(x1, math.ceil(cx + step) + psize[0]) + 1):
                o = (ox, oy)
                if ("s", o) in done:
                    continue
                pc2 = (2 * ox + lean[0], 2 * oy + lean[1])
                if not R.within_wire(c2, pc2, r, rn) or not spots.free(o, psize):
                    continue
                cands.append((("s", o), 1, pc2, rn))
        for nxt, cost, pc2, pr in cands:
            if nxt in done:
                continue
            score = (new + cost, steps + 1, length + math.isqrt(R.dist2_sq(c2, pc2)))
            if nxt in best and best[nxt] <= score:
                continue
            best[nxt], back[nxt], info[nxt] = score, node, (pc2, pr)
            tie += 1
            heapq.heappush(heap, (*score, tie, nxt))
    return None
