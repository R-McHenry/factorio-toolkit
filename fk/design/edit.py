"""A script's own changes to a design (B12, N6, S4, S5, Y11).

Each call takes a design and returns a new one; the one it was given is unchanged (B19).
Anything a script changes is the player's (S1): a net it adds has ``owner="script"``.
"""
from __future__ import annotations

import dataclasses
import os
import re

from ..report import Finding, Misuse, Frozen
from . import model as M
from .rails import networks

__all__ = ["add_instance", "add_net", "add_connection", "alter", "seed", "unroute", "hold",
           "unhold", "not_flowing", "remove_net", "remove_instance"]


def _with(design, **fields):
    for k, v in fields.items():
        if isinstance(v, dict):
            fields[k] = Frozen(v)
    return dataclasses.replace(design, **fields)


def _net(design, net):
    if net not in design.nets:
        raise Misuse(f"no net {net!r} in the design", advice="nets: " + ", ".join(sorted(design.nets)))
    return design.nets[net]


def _conn(design, port, role, rate=None, intermittent=False):
    if port not in design.ports:
        raise Misuse(f"no port {port!r} in the design")
    p = design.ports[port]
    if p.kind not in (M.EDGE, M.CELL):
        raise Misuse(f"{port} is a {p.kind} port: a connection of a net is an edge or a cell port")
    return M.Connection(port, role, tuple(i for lane in p.items for i in lane), rate, intermittent)


_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def add_instance(design, name, kind, params=None, *, at, parent="", catalog=None, source=None):
    """A new instance in a design (B12): ``name = kind<params> @at`` written inside ``parent``
    (an instance path; "" is the top level), as the line would elaborate there. Returns a new
    design; the one given is unchanged (B19).

    ``kind`` is a module or a kind by name, or ``Stack`` or ``Literal``. It is looked up in
    ``source`` when given (a ``.fk`` path or a ``Source``: its top file's scope), else in the
    file the parent's module is written in (the design's top file for the top level) while that
    file is still on disk, and then in the library (M29). ``params`` maps parameter names to
    values (numbers, words, lists); ``at`` is ``(x, y)`` or ``(x, y, rot)`` in the parent's own
    cells. The new instance's power port joins the parent's power net (M19).

    The instance is elaborated at its path on its own and set into the design: its ports, nets,
    entities, wires, settings, data and findings come with it. Nothing outside it changes; a
    net that joins it to the rest is the script's next call (``add_net``, ``add_connection``).
    A path that stands, a parent that is no module instance, a fraction in ``at`` (G23) or a
    kind that is not found is a misuse (B16).
    """
    # TEST: B12 an added instance has the ports, entities and nets elaboration gives the line
    # TEST: B19 the design given is unchanged by add_instance, and two candidates of one name
    #       can stand side by side
    import copy
    from ..geom import cells as C
    from ..lang.parser import parse
    from ..lang.tokens import FkSyntaxError
    from ..lang.unparse import value_text
    from . import source as srcmod
    from .elaborate import elaborate

    path = f"{parent}/{name}" if parent else name
    if not isinstance(name, str) or not _NAME.fullmatch(name):
        raise Misuse(f"add_instance: {name!r} is not an instance name", advice="a name is a word")
    if path in design.instances:
        raise Misuse(f"add_instance: an instance {path!r} already stands",
                     advice="alter changes it; choose another name for a new one")
    chain = []
    if parent:
        if parent not in design.instances:
            raise Misuse(f"add_instance: no instance {parent!r} to stand it in")
        segs = parent.split("/")
        for k in range(len(segs)):
            p = "/".join(segs[:k + 1])
            inst = design.instances.get(p)
            if inst is None or inst.kind != M.MODULE or not _NAME.fullmatch(segs[k]):
                raise Misuse(f"add_instance: {p!r} is not a module instance; a new instance "
                             "stands at the top level or inside a module instance")
            chain.append((segs[k], inst))
    try:
        at = tuple(at)
        if len(at) not in (2, 3):
            raise ValueError(at)
        x, y = C.whole(at[0], "x"), C.whole(at[1], "y")
        rot = C.whole(at[2], "rot") % 4 if len(at) == 3 else 0
    except (TypeError, ValueError) as err:
        raise Misuse(f"add_instance: at is (x, y) or (x, y, rot) in whole cells: {err}") from None

    # -- the scope the kind is looked up in --------------------------------------------------
    files, scopes, modules, kinds = {}, {}, {}, {}

    def take(src, scope_file):
        files.update(src.files)
        scopes.update(src.scopes)
        sc = src.scopes.get(scope_file) or src.scopes[src.top]
        for k, v in sc.modules.items():
            modules.setdefault(k, v)
        for k, v in sc.kinds.items():
            kinds.setdefault(k, v)

    if source is not None:
        src = source if isinstance(source, srcmod.Source) else srcmod.load(source)
        take(src, src.top)
    else:
        where = chain[-1][1].file if chain else _top_file(design)
        if where and os.path.exists(where):
            try:
                take(srcmod.load(where), os.path.abspath(where))
            except FkSyntaxError:
                pass
    for lib in _library():
        files.update(lib.files)
        scopes.update(lib.scopes)
        f = lib.files[lib.top]
        for m in f.modules:
            modules.setdefault(m.name, (lib.top, m))
        for k in f.kinds:
            kinds.setdefault(k.name, (lib.top, k))
    if kind not in modules and kind not in kinds and kind not in ("Stack", "Literal"):
        raise Misuse(f"add_instance: {kind!r} is not a module or a kind in scope",
                     advice="pass source= the file that holds it; in scope: "
                            + ", ".join(sorted(set(modules) | set(kinds))))

    # -- the line, inside wrappers that stand where the parent's chain stands -----------------
    def at_text(px, py, pr):
        return f"@({px}, {py}" + (f", rot {pr})" if pr else ")")
    args = ""
    if params:
        args = "<" + ", ".join(k if v is True else f"{k}={value_text(v)}"
                               for k, v in params.items()) + ">"
    line = f"{name} = {kind}{args} {at_text(x, y, rot)}"
    wraps = [f"_fk_add_{k}" for k in range(len(chain))]
    text = []
    for k, (seg, inst) in enumerate(chain):
        body = line if k == len(chain) - 1 else \
            f"{chain[k + 1][0]} = {wraps[k + 1]} {at_text(chain[k + 1][1].at.x, chain[k + 1][1].at.y, chain[k + 1][1].at.rot)}"
        text.append(f"module {wraps[k]} {{\n  {body}\n}}\n")
    text.append((f"{chain[0][0]} = {wraps[0]} {at_text(chain[0][1].at.x, chain[0][1].at.y, chain[0][1].at.rot)}"
                 if chain else line) + "\n")
    fake = os.path.join(os.path.dirname(_top_file(design) or "") or os.getcwd(), "_fk_add.fk")
    try:
        sf = parse("".join(text), fake)
    except FkSyntaxError as err:
        raise Misuse(f"add_instance: {line!r} does not parse: {err}") from None
    for m in sf.modules:
        modules[m.name] = (fake, m)
    files[fake] = sf
    scopes[fake] = srcmod.Scope(fake, modules, kinds)
    alone = elaborate(srcmod.Source(fake, files, scopes, ()), catalog=catalog)

    # -- set it into a copy of the design ------------------------------------------------------
    def mine(p):
        return p == path or p.startswith(path + "/") or p.startswith(path + ".")

    memo = {}
    _clone_tree(design.root, None, memo)
    d = copy.deepcopy(design, memo)                 # the design given keeps its own nodes (B19)
    s_root = alone.root
    memo2 = {id(s_root): d.root}
    for k in range(len(chain)):
        sub = "/".join(seg for seg, _ in chain[:k + 1])
        memo2[id(s_root.find(f"{s_root.name}/{sub}"))] = d.root.find(f"{d.root.name}/{sub}")
    s_node = s_root.find(f"{s_root.name}/{path}")
    pw = f"{parent}.power" if parent else ".power"
    new_ports = {p: v for p, v in alone.ports.items() if mine(p)}
    parts = (s_node,
             {p: v for p, v in alone.instances.items() if mine(p)},
             new_ports,
             {p: v for p, v in alone.nets.items() if mine(p)},
             {k: v for k, v in alone.layout.entities.items() if mine(k)},
             {p: v for p, v in alone.layout.insts.items() if mine(p)},
             {p: v for p, v in alone.wires.items() if mine(p)},
             tuple(s for s in alone.settings if mine(s.entity)),
             tuple(s for s in alone.seeds if mine(s.net)),
             tuple(s for s in alone.values if mine(s.where.split(" ")[0])),
             {p: v for p, v in alone.rail_ports.items() if mine(p)},
             tuple(t for t in alone.tracks if mine(t.net)))
    (node, insts, ports, nets, ents, recs, wires, settings, seeds, values, rails, tracks) = \
        copy.deepcopy(parts, memo2)
    host = d.root.find(f"{d.root.name}/{parent}") if parent else d.root
    host.children[name] = node
    node._dirty()

    # power (M19, M26): the parent's net is the design's; any net of the instance's own is new
    ids = {pn.id for pn in d.power_nets} | set(d.power.values())
    fresh = max(ids, default=-1) + 1
    remap = {}
    if alone.power.get(pw) is not None and d.power.get(pw) is not None:
        remap[alone.power[pw]] = d.power[pw]
    power = dict(d.power)
    for p in sorted(new_ports):
        sid = alone.power.get(p)
        if sid is None:
            continue
        if sid not in remap:
            remap[sid], fresh = fresh, fresh + 1
        power[p] = remap[sid]
    power_nets = []
    for pn in d.power_nets:
        more = tuple(p for p in sorted(new_ports) if power.get(p) == pn.id and p not in pn.ports)
        power_nets.append(dataclasses.replace(pn, ports=pn.ports + more) if more else pn)
    for pn in alone.power_nets:
        nid = remap.get(pn.id)
        if nid is not None and nid not in ids:
            power_nets.append(dataclasses.replace(
                pn, id=nid, ports=tuple(p for p in pn.ports if mine(p))))

    signals = dict(d.signals)
    found = list(f for f in alone.findings if mine(f.where.split(":")[0]))
    for n, s in alone.signals.items():
        if n not in signals:
            signals[n] = s
        elif signals[n].game != s.game:
            found.append(Finding("signal", path, f"signal {n} is {signals[n].game} in the design "
                                 f"and came to {s.game} in {path}'s settings", step="edit",
                                 warning=True))
    data = dict(d.data)
    data.update({p: v for p, v in alone.data.items() if mine(p)})
    all_nets = {**d.nets, **nets}
    layout = dataclasses.replace(d.layout, entities={**d.layout.entities, **ents},
                                 insts={**d.layout.insts, **recs},
                                 nets=tuple(sorted(set(d.layout.nets) | set(nets))))
    return _with(d, instances={**d.instances, **insts}, ports={**d.ports, **ports},
                 nets=all_nets, power=power, power_nets=tuple(power_nets), signals=signals,
                 wires={**d.wires, **wires}, settings=d.settings + settings,
                 seeds=d.seeds + seeds, values=d.values + values, layout=layout, data=data,
                 rail_ports={**d.rail_ports, **rails}, tracks=networks(d.tracks + tracks),
                 findings=d.findings + tuple(found),
                 lines=d.lines + (f"add_instance {path}: {line}",))


def _top_file(design):
    """The design's top file among its sources (the one named as the design), or None."""
    for p, _sha in design.files:
        if os.path.splitext(os.path.basename(p))[0] == design.name:
            return p
    return None


_LIB = []


def _library():
    """Every library file, loaded (M29): where a kind not in the design's scope is looked up."""
    if not _LIB:
        from . import source as srcmod
        d = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "library")
        _LIB.extend(srcmod.load(os.path.join(d, f)) for f in sorted(os.listdir(d))
                    if f.endswith(".fk"))
    return _LIB


def _clone_tree(node, parent, memo):
    """A copy of a node and every node below it, each recorded in ``memo`` (old id -> copy)."""
    from ..geom import Node
    new = Node(node.name, parent, node.local)
    memo[id(node)] = new
    for c in node.children.values():
        _clone_tree(c, new, memo)
    return new


def add_net(design, name, drivers, consumers, *, reach=None, scope=""):
    """A new net (B12). ``drivers`` and ``consumers`` are port paths."""
    path = f"{scope}/{name}" if scope else name
    if path in design.nets:
        raise Misuse(f"a net {path!r} already stands", advice="add_connection adds to it")
    conns = tuple(_conn(design, p, M.DRIVER) for p in drivers) + \
        tuple(_conn(design, p, M.CONSUMER) for p in consumers)
    fluid = bool(conns) and all(design.ports[c.port].fluid for c in conns)
    nets = dict(design.nets)
    nets[path] = M.Net(path, scope, conns, reach, fluid=fluid, joined=path, owner="script")
    layout = dataclasses.replace(design.layout, nets=tuple(sorted(nets)))
    return _with(design, nets=_joined(design, nets), layout=layout)


def _joined(design, nets) -> dict:
    """``nets`` with ``joined`` worked out again over the design's ports (J7, B12): a net added
    or grown at a port another net uses is one net with it, as the same net in source is."""
    from .elaborate import join_nets
    tops = join_nets(nets, design.ports, design.instances)
    return {n: net if net.joined == tops[n] else dataclasses.replace(net, joined=tops[n])
            for n, net in nets.items()}


def add_connection(design, net, port, role, *, rate=None, intermittent=False):
    """A driver or a consumer added to a net that already stands (N6). A bus is a net built this
    way: inputs and outputs added to a net that has them."""
    # TEST: N6 after adding a consumer, the net's standing route is grown (S2), not placed again
    n = _net(design, net)
    if any(c.port == port for c in n.connections):
        raise Misuse(f"{port} is already a connection of {net}")
    nets = dict(design.nets)
    nets[net] = dataclasses.replace(
        n, connections=n.connections + (_conn(design, port, role, rate, intermittent),))
    return _with(design, nets=_joined(design, nets))


def alter(design, path, **fields):
    """An instance, a port or a net with some fields replaced (B12)."""
    for table in ("nets", "ports", "instances"):
        cur = getattr(design, table)
        if path in cur:
            new = dict(cur)
            try:
                new[path] = dataclasses.replace(cur[path], **fields)
            except TypeError as err:
                raise Misuse(f"alter {path}: {err}") from None
            return _with(design, **{table: new})
    raise Misuse(f"alter: no net, port or instance {path!r}")


def remove_net(design, net):
    """A design without the net ``net`` (B12; card 0035): its connections, its seeds and its
    ``unroute`` mark go with it, and the nets it was joined with are worked out again (J7). A
    route piece of it in a committed layout is left out of the next standing layout
    (``standing_layout``: a piece of a net the design no longer has). The ports it met stay.
    A net that is not in the design is a misuse (B16). Returns a new design (B19)."""
    # TEST: B12 tests/test_design_p52_remove.py a net removed is gone from nets, layout.nets
    #       and seeds; the nets it joined are joined again without it
    _net(design, net)
    nets = {n: v for n, v in design.nets.items() if n != net}
    layout = dataclasses.replace(design.layout, nets=tuple(n for n in design.layout.nets
                                                           if n != net))
    seeds = tuple(s for s in design.seeds if net not in str(s.net).split("|"))
    return _with(design, nets=_joined(design, nets), layout=layout, seeds=seeds,
                 unroute=tuple(u for u in design.unroute if u != net),
                 lines=design.lines + (f"remove_net {net}",))


def remove_instance(design, path):
    """A design without the instance ``path`` and everything inside it (B12; card 0035): its
    instances, ports, own nets, entities, layout rows, wires, settings, seeds and data. Every
    connection at one of its ports is taken out of the net that had it; a net left with no
    connection stays standing, empty (the script removes it with ``remove_net`` if it wants it
    gone), and the nets are joined again (J7). An instance that is not in the design is a misuse
    (B16). Returns a new design (B19); its node stays in the coordinate tree, referenced by
    nothing."""
    # TEST: B12 tests/test_design_p52_remove.py a chest added and removed leaves the design's
    #       instances, ports, nets' connections and entities as they were; a net it emptied stands
    if path not in design.instances:
        raise Misuse(f"remove_instance: no instance {path!r}",
                     advice="instances: " + ", ".join(sorted(design.instances)[:20]))

    def mine(p):
        return p == path or p.startswith(path + "/") or p.startswith(path + ".")

    gone_ports = {p for p in design.ports if mine(p)}
    gone_ents = {k for k in design.layout.entities if mine(k)}
    nets = {}
    for n, v in design.nets.items():
        if mine(n):
            continue
        conns = tuple(c for c in v.connections if c.port not in gone_ports)
        nets[n] = v if len(conns) == len(v.connections) else \
            dataclasses.replace(v, connections=conns)

    def end_kept(e):
        return e.entity.split(".")[0] not in gone_ents and not mine(e.entity)

    wires = {}
    for p, w in design.wires.items():
        if mine(p):
            continue
        wires[p] = dataclasses.replace(w, drivers=tuple(e for e in w.drivers if end_kept(e)),
                                       readers=tuple(e for e in w.readers if end_kept(e)))
    lay = design.layout
    layout = dataclasses.replace(
        lay, entities={k: e for k, e in lay.entities.items() if k not in gone_ents},
        insts={p: r for p, r in lay.insts.items() if not mine(p)},
        nets=tuple(n for n in lay.nets if n in nets),
        wires=tuple(w for w in lay.wires if w.a.split(".")[0] not in gone_ents
                    and w.b.split(".")[0] not in gone_ents))
    power_nets = tuple(dataclasses.replace(pn, ports=tuple(p for p in pn.ports
                                                           if p not in gone_ports))
                       for pn in design.power_nets)
    return _with(design,
                 instances={p: i for p, i in design.instances.items() if not mine(p)},
                 ports={p: v for p, v in design.ports.items() if p not in gone_ports},
                 nets=_joined_after(design, nets, gone_ports),
                 power={p: v for p, v in design.power.items() if p not in gone_ports},
                 power_nets=power_nets, wires=wires, layout=layout,
                 settings=tuple(s for s in design.settings if not mine(s.entity)),
                 seeds=tuple(s for s in design.seeds if not mine(s.net)),
                 data={p: v for p, v in design.data.items() if not mine(p)},
                 rail_ports={p: v for p, v in design.rail_ports.items() if not mine(p)},
                 tracks=networks([t for t in (dataclasses.replace(t, ports=tuple(p for p in t.ports if not mine(p)))
                                              for t in design.tracks if not mine(t.net)) if len(t.ports) > t.made]),
                 lines=design.lines + (f"remove_instance {path}",))


def _joined_after(design, nets, gone_ports):
    """``_joined`` over the design's ports less ``gone_ports``."""
    from .elaborate import join_nets
    ports = {p: v for p, v in design.ports.items() if p not in gone_ports}
    insts = design.instances
    tops = join_nets(nets, ports, insts)
    return {n: net if net.joined == tops[n] else dataclasses.replace(net, joined=tops[n])
            for n, net in nets.items()}


def seed(design, net, entities):
    """These pieces stand, and the toolkit completes the route around them (S4): the script call
    with the meaning of the ``seed`` line. ``entities`` are ``Entity`` values in the design's
    node, or entity lines. A piece two nets share (the belt of a lane pair, H4) is seeded under
    both, ``net`` written ``a|b`` as the layout names it: it stands for both nets."""
    # TEST: S4 H4 tests/test_design_p44_seed_pair.py a lane pair's piece is seeded under a|b and
    #       stands as both nets' piece
    for n in str(net).split("|"):
        _net(design, n)
    from ..layout.text import parse_entity_line
    new = []
    for e in entities:
        if isinstance(e, str):
            _, e = parse_entity_line(e, design.root)
        new.append(M.Seed(net, e.name, e.piece.in_(design.root), tuple(e.attrs)))
    found = seed_checks(new, design.root)
    return _with(design, seeds=design.seeds + tuple(new), findings=design.findings + found)


#: the end words an underground belt seed carries (``ug``: the blueprint's ``type`` input/output)
UG_ENDS = ("in", "out")


def seed_checks(seeds, root, catalog=None) -> tuple:
    """Findings on seeds as written (S4, J3): an underground belt seed that does not say which
    end it is (``ug=in`` or ``ug=out``). The toolkit does not pick an end for it: a seed is the
    player's piece and is not changed (S3); it stands unpaired, and is reported here, naming it."""
    # TEST: S4 J3 an underground seed with no ug= (or type=input) is a finding naming the seed
    if catalog is None:
        from ..facts.catalog import Catalog
        catalog = Catalog.load()
    out = []
    for s in seeds:
        if not catalog.has_entity(s.name) or catalog.kind(s.name) != "underground-belt":
            continue
        attrs = dict(s.attrs)
        ug = attrs.get("ug")
        if ug in UG_ENDS:
            continue
        x, y = s.piece.xy(root)
        said = (f"ug={ug}" if ug is not None else
                f"type={attrs['type']}" if "type" in attrs else "no ug=")
        out.append(Finding("seed-underground", s.net,
                           f"the seeded {s.name} at {x},{y} has {said}: an underground's end is "
                           f"ug=in or ug=out, so it stands unpaired", line=s.line or None,
                           step="seed", advice="write ug=in (the end items go into) or ug=out"))
    return tuple(out)


def unroute(design, net):
    """Discard the route (S4)."""
    _net(design, net)
    return design if net in design.unroute else _with(design, unroute=design.unroute + (net,))


def hold(design, net):
    """The net's whole current route becomes the player's (S5)."""
    return alter(design, net, hold=True) if _net(design, net) else design


def unhold(design, net):
    """Give a held route back to the toolkit (S5)."""
    return alter(design, net, hold=False) if _net(design, net) else design


def not_flowing(design, *, machines=(), nets=()):
    """Mark machines or nets as not flowing for a judgement (Y11): what a circuit switches off.
    Returns the set to hand to ``asks(design, not_flowing=...)``: net paths, and the paths of
    the ports that stand on the machines (entity keys, or instance paths for every machine
    inside). The ask table leaves them out."""
    out = set()
    for n in nets:
        _net(design, n)
        out.add(n)
    for m in machines:
        hit = [p.path for p in design.ports.values()
               if p.machine is not None and (p.machine == m or p.machine.startswith(m + "/"))]
        if not hit:
            raise Misuse(f"not_flowing: no port stands on a machine at {m!r}")
        out.update(hit)
    return frozenset(out)

# TEST: S4 seed and unroute mean the same in source and as a call
# TEST: B12 an altered design's changed things are the player's
