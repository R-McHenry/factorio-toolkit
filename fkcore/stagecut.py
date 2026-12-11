"""fkcore.stagecut: a stage as a cut of one routed layout, ``stage.cut``.

A staged build is one routed design cut into stages, each holding a growing set of its parts; the
parts not yet in a stage are ``dnp`` (laid out, never built; since 5.0.5 a paste tears down what
stands on them). A build script routes the whole design once and cuts each stage from it::

    from fkcore import power, stage
    lay, flat = b.layouts["main"], b.flats["main"]
    st = stage.cut(lay, flat, b.cat, only=("smelt", "mine"), cells={"smelt": 2})
    st.layout        # every row of lay, at its place under its key; the cut ones dnp=1
    st.starved       # [(key, why)]: a kept machine whose feed or sink was cut away
    got = power.poles(st.layout, b.cat, keep=...)      # the script's own poles per stage

It reads no game, stock or settings file, writes nothing, never changes the layout or the flat
it is given, and gives the same result for the same input. Poles and roboports of the covers are
not cut: the script lays them per stage (``power.poles``, ``robots.ports``, ``robots.reach``).
The carriers are cut by the walk the route step's ``dnp`` uses (``route.dnp_carriers``).
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace

from . import centres
from . import connect as connectmod
from . import fkp as fkpmod
from .material import bill_of

__all__ = ["Cut", "cut", "settings_of", "piece_nets"]


@dataclass
class Cut:
    """What :func:`cut` returns. ``layout``: a new Layout, every row of the one given at its
    place under its key, the rows cut away marked ``dnp=1``. ``left_out``: [(key, why)], an
    instance path for each cut instance (its parent kept), ``~<net>`` for each net that lost
    carriers. ``starved``: [(machine key, why)], a kept end of a net whose every driver feeding
    it (or consumer taking from it) in the routed layout is cut. ``trees``: [(~net, why)], a fluid
    net kept whole while some of its ends are cut. ``bill``: {item: count} of the built rows.
    ``counts``: {"rows" (marked), "instance_rows", "carrier_rows", "built" (rows built)}.
    ``marked``: the row keys this cut marked (rows already ``dnp`` stay so and are not in it)."""
    layout: object = None
    left_out: list = field(default_factory=list)
    starved: list = field(default_factory=list)
    trees: list = field(default_factory=list)
    bill: dict = field(default_factory=dict)
    counts: dict = field(default_factory=dict)
    marked: list = field(default_factory=list)

    @property
    def ok(self):
        """Nothing starved and no fluid tree cut through."""
        return not self.starved and not self.trees


def _path(name):
    """An instance as the source writes it (``boot2.kc``) or as the flat keys it (``boot2/kc``)."""
    return str(name).replace(".", "/")


def _prefixes(key):
    """``a/b/c`` -> ``a``, ``a/b``, ``a/b/c``."""
    parts = key.split("/")
    return ["/".join(parts[:i]) for i in range(1, len(parts) + 1)]


def _under(key, paths):
    """The first of ``paths`` that ``key`` is or is inside, else None."""
    for p in _prefixes(key):
        if p in paths:
            return p
    return None


def cut(layout, flat, cat, *, without=(), only=(), cells=None):
    """A stage cut from ``layout`` (one routed factory layout) and its ``flat`` (the factory's
    elaborated netlist, ``b.flats[factory]``).

    ``only``: the instances the stage holds (each with all it holds); every other instance is
    cut. ``without``: instances cut (inside ``only`` too: ``only=("boot2",),
    without=("boot2.kc",)``). ``cells``: {Stack instance: K}, the Stack keeps its first K cells,
    as ``Stack<built=K>`` does. Names as the source writes them (``a.b``) or as the flat keys them
    (``a/b``); a name that is no instance raises ``ValueError``.

    An instance row that is cut is marked ``dnp=1``, not deleted, so it keeps its place and a
    paste tears down what stands on it. A route carrier (belt, pipe, inserter of a net) is kept
    when it is on a path from a kept driver to a kept consumer of its net; a lane pair's belt
    while either of its nets has one; a fluid net's whole tree while it has one (reported in
    ``trees`` when some of its ends are cut). Rows already ``dnp`` stay ``dnp``; rows that are
    neither an instance's nor a net's (the covers' poles and roboports) are kept as they are.
    -> :class:`Cut`."""
    from . import route as routemod          # the router's module is large; loaded on first use

    insts = flat.insts
    unknown = [n for n in list(without) + list(only) + list(cells or {}) if _path(n) not in insts]
    if unknown:
        nets = [n for n in unknown if n in getattr(flat, "nets", {})]
        raise ValueError(f"stage.cut: no such instance: {', '.join(map(str, unknown))}"
                         + (f" ({', '.join(nets)}: a net, which follows its ends)" if nets else ""))
    why = {}                                  # cut path -> why
    for n in without:
        why[_path(n)] = "without"
    for s, k in (cells or {}).items():
        s = _path(s)
        if isinstance(k, bool) or not isinstance(k, int) or k < 0:
            raise ValueError(f"stage.cut: cells {s}: a whole number of cells, got {k!r}")
        kids = sorted(int(p.rsplit("/", 1)[1]) for p in insts
                      if p.startswith(s + "/") and p.rsplit("/", 1)[1].isdigit()
                      and p.count("/") == s.count("/") + 1)
        if not kids:
            raise ValueError(f"stage.cut: cells {s}: not a Stack (no cells {s}/0, {s}/1, ...)")
        for c in kids:
            if c >= k:
                why.setdefault(f"{s}/{c}", f"cell {c} of {s}, past its first {k}")
    keep = {_path(n) for n in only}

    memo = {}

    def cut_why(key):
        """Why ``key`` (an instance path, a machine or port key) is cut by this stage, or None."""
        got = memo.get(key)
        if got is None:
            p = _under(key, why)
            if p is not None:
                got = why[p]
            elif keep and _under(key, keep) is None and _under(key, insts) is not None:
                got = "not in only"
            else:
                got = ""
            memo[key] = got
        return got or None

    def is_cut(key):
        return flat.is_dnp(key) or cut_why(key) is not None

    # the rows: copies, so a script's edit of one stage's row is not another's
    src = layout.entities
    # the router's walk reads rows at their game centres
    rows = {k: centres.entity_in(cat, e, layout.node) for k, e in src.items()}
    ents, marked = {}, []
    owners = {}                              # cut instance owner -> rows marked
    for k, e in src.items():
        attrs = dict(e.attrs)
        owner = e.owner
        if (owner and not owner.startswith("~") and owner not in layout.covers
                and not attrs.get("dnp") and _under(owner, insts) is not None
                and cut_why(owner) is not None):
            attrs["dnp"] = 1
            marked.append(k)
            owners[owner] = owners.get(owner, 0) + 1
        ents[k] = replace(e, attrs=attrs)

    table = connectmod.endpoints(flat)
    dead, trees, g = routemod.dnp_carriers(flat, rows.values(), cat, is_cut, table=table)
    left_nets = []
    carriers = 0
    for net, gone in dead.items():
        fresh = [e.key for e in gone if not ents[e.key].attrs.get("dnp")]
        if not fresh:
            continue
        for k in fresh:
            ents[k].attrs["dnp"] = 1
        marked += fresh
        carriers += len(fresh)
        total = sum(1 for e in src.values() if e.owner == "~" + net)
        names = fkpmod.net_names(net) or [net]
        if len(fresh) == total:
            text = (f"all {total} carriers: no kept driver->consumer pair"
                    + (" on either of its nets" if len(names) > 1 else ""))
        else:
            text = f"{len(fresh)} of {total} carriers serve no kept driver->consumer pair"
        left_nets.append((f"~{net}", text))

    # the instances: each cut one whose parent is kept (or is no instance)
    left_inst = []
    cut_paths = sorted((p for p in insts if cut_why(p) is not None and not flat.is_dnp(p)),
                       key=fkpmod.natural_key)
    cut_set = set(cut_paths)
    for p in cut_paths:
        parent = p.rsplit("/", 1)[0] if "/" in p else None
        if parent is not None and parent in cut_set:
            continue
        text = cut_why(p)
        inside = [q for q in insts if q.startswith(p + "/") and q not in cut_set
                  and not flat.is_dnp(q) and "/" not in q[len(p) + 1:]]
        if inside:
            text += f"; kept inside it: {', '.join(sorted(inside, key=fkpmod.natural_key))}"
        left_inst.append((p, text))

    starved = _starved(flat, table, is_cut, g, rows, cat, routemod)

    out = layout.copy(entities=ents)
    built = [e for e in ents.values() if not e.attrs.get("dnp")]
    tree_lines = [(f"~{net}", f"a fluid tree kept whole for its kept pairs, though "
                   f"{len(ends)} of its ends are cut: {', '.join(ends[:4])}"
                   + (", ..." if len(ends) > 4 else "")) for net, ends in sorted(trees.items())]
    return Cut(layout=out, left_out=left_inst + left_nets, starved=starved, trees=tree_lines,
               bill=bill_of(cat, built), marked=sorted(marked, key=fkpmod.natural_key),
               counts={"rows": len(marked), "instance_rows": sum(owners.values()),
                       "carrier_rows": carriers, "built": len(built)})


def _starved(flat, table, is_cut, g, src, cat, routemod):
    """[(key, why)]: each kept end of a net whose drivers feeding it (or consumers taking from
    it) are all cut, and that has no other net of the item still feeding it (taking from it).
    Fed (or taken from) through the routed carriers where the graph has them; a net the graph
    does not join is judged by its ends. A Stack's cell-to-cell ports (``flat.chain``) cut past
    the last kept cell are the scaling row's end, not a starved maker."""
    chain = getattr(flat, "chain", None) or set()
    nets_of, cut_on = {}, {}                  # (key, role, item) -> nets / {net: cut ends}
    for net in sorted(table):
        drivers, consumers = table[net]
        for role, ends in (("feed", consumers), ("sink", drivers)):
            for k, i in ends:
                nets_of.setdefault((k, role, i), set()).add(net)
        d_keys = {k for k, _i in drivers}
        c_keys = {k for k, _i in consumers}
        cut_d = {k for k in d_keys if is_cut(k)}
        cut_c = {k for k in c_keys if is_cut(k)}
        if not cut_d and not cut_c:
            continue
        live_d, live_c = d_keys - cut_d, c_keys - cut_c
        if not live_d and not live_c:
            continue
        if g is None:
            g = connectmod.graph(list(src.values()), cat, routemod._ports(flat))
        for role, ends, other, gone, forward in (
                ("feed", consumers, d_keys, cut_d, False),
                ("sink", drivers, c_keys, cut_c, True)):
            if not gone:
                continue
            for k, i in ends:
                if is_cut(k):
                    continue
                got = (g.reach({k}, net, forward=forward, ends=other) & other
                       if k in g.nodes else set())
                if not got:
                    got = other                  # the graph does not join it: its ends
                if got and got <= gone and not (k in chain and got <= chain):
                    cut_on.setdefault((k, role, i), {})[net] = got
    out = []
    for (k, role, i), nets in sorted(cut_on.items(), key=lambda kv: (fkpmod.natural_key(kv[0][0]),
                                                                     kv[0][1], kv[0][2])):
        if set(nets) != nets_of[(k, role, i)]:
            continue                             # another net of the item still serves it
        for net, got in sorted(nets.items()):
            names = sorted(got, key=fkpmod.natural_key)
            word = ("its feed is cut, every driver that reaches it:" if role == "feed" else
                    "its sink is cut, every consumer it reaches:")
            out.append((k, f"net {net} ({i}): {word} {', '.join(names[:4])}"
                           f"{', ...' if len(names) > 4 else ''}"))
    return out


def settings_of(layout, keys):
    """5.0.14: the rows of ``layout`` under ``keys`` (instances as the source writes them,
    ``boot2.m0``, or as the layout keys them, ``boot2/m0``; a key is itself or anything inside
    it), and the circuit wires between them, as a new Layout: the file a settings-only paste
    (``paste FILE @X,Y as NAME settings-only``) takes to switch some makers' recipes, requests and
    caps where they stand. Rows marked ``dnp`` are left out. Pure; the layout given is not
    changed. Save it with ``fkp.save(got, path, cat)``.

    5.0.22: also a piece's file (a build script's piece of one routed world): a kept
    ``~<net>`` row whose net only rows left out carry (a branch onto a lane pair whose trunk is in
    another piece) gets a ``net`` line for it (:func:`piece_nets`), so the piece passes the layout
    check against the whole it is cut from."""
    paths = {_path(k) for k in keys}
    ents = {k: replace(e, attrs=dict(e.attrs))
            for k, e in layout.entities.items()
            if _under(k, paths) is not None and not e.attrs.get("dnp")}
    wires = [w for w in layout.wires
             if fkpmod.split_end(w.a)[0] in ents and fkpmod.split_end(w.b)[0] in ents]
    return layout.copy(entities=ents, wires=wires, nets=piece_nets(layout, ents))


def piece_nets(whole, rows):
    """5.0.22: the ``net`` records of a piece of ``whole`` (a Layout) holding ``rows`` (its
    entities: a dict by key, or the keys): each net a kept ``~<net>`` owner names that no kept row
    carries but a row of the whole does (or a ``net`` record of the whole names: a piece of a
    piece). A net the whole does not carry either is left out, so the piece still fails the
    layout check for it. Sorted."""
    keys = set(rows)
    kept = [whole.entities[k] for k in keys if k in whole.entities]
    carried = {n for e in kept for n in fkpmod.net_names(e.net)}
    named = {n for e in kept if str(e.owner).startswith("~")
             for n in fkpmod.net_names(e.owner[1:])}
    known = {n for e in whole.entities.values() for n in fkpmod.net_names(e.net)}
    known |= set(whole.nets)
    return sorted((named - carried) & known, key=fkpmod.natural_key)
