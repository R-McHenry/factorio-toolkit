"""Rail ports and train nets of a design (SPEC part 21, RL2, RL4-RL8).

A rail port is a face (``faces.py``) whose interface is of tracks: it is placed, fitted and met as any
face. What differs is what follows: it makes no belt port, and it is on a train net, whose lines
say which ports a train can drive between and which has no flow. The rails themselves are laid and
judged in ``fk.rail``.
"""
from __future__ import annotations

from dataclasses import replace

from ..rail import ports as P
from ..rail import track as T
from . import model as M
from . import stack as stackmod
from .faces import _way as _way_of


def port(el, st, idef, face, file, path, node):
    """RL5: the rail port of a face."""
    pp = f"{path}.{st.name}"
    el.rail_ports[pp] = M.RailPort(pp, path, st.name, tuple(
        (ln.name, _way_of(ln.way, st.role), tuple(node.edge(int(x), int(y), face.side) for x, y in ends))
        for ln, (_n, _t, *ends) in zip(idef.lanes, face.lanes)), st.line, file)


def _named(el, ref, path, where, line, file):
    """The rail port paths a reference names, with a finding for each that is none."""
    if len(ref.parts) != 1:
        el.find("past-port", where, f"{ref} reaches inside {ref.parts[0][0]}: nothing outside a module "
                "reaches inside it except through a port (M14)", line, file)
        return []
    name, idx = ref.parts[0]
    if ref.port is None:
        got = [f"{path}.{name}"]
    elif idx is None:
        got = [f"{el.child_path(path, name)}.{ref.port}"]
    else:
        base = el.child_path(path, name)
        cells, why = stackmod.cells_at(base, idx, el.stacks.get(base))
        if why:
            el.find("index", base, why, line, file)
        got = [f"{c}.{ref.port}" for c in cells]
    out = []
    for pp in got:
        if pp in el.rail_ports:
            out.append(pp)
            continue
        own = pp.rsplit(".", 1)[0]
        have = ", ".join(sorted(p.name for p in el.rail_ports.values() if p.instance == own))
        el.find("no-rail-port", where, f"{ref} is no rail port" + (
            f"; {ref.parts[0][0]} has {have}" if have and ref.port else ""), line, file,
            advice="a rail port is a plug or a socket of an interface of tracks (RL4)")
    return out


def track(el, st, file, path):
    """RL6: one line of a train net."""
    net = el.net_path(path, st.name)
    if net in el.nets:
        el.find("net-name", net, f"{st.name} is a net of items here, and a train net", st.line, file,
                advice="give one of them another name")
        return
    ports = [pp for r in st.ports for pp in _named(el, r, path, net, st.line, file)]
    if len(ports) != len(set(ports)):
        el.find("rail-net", net, "a line of a train net names a port once", st.line, file)
    ports = tuple(dict.fromkeys(ports))
    if len({len(el.rail_ports[p].tracks) for p in ports}) > 1:
        el.find("rail-net", net, "a line joins ports of one kind, all of one track or all of two: "
                + ", ".join(f"{p} has {len(el.rail_ports[p].tracks)}" for p in ports), st.line, file,
                advice="a module that goes from two tracks to one stands between them")
    if ports:
        el.tracks.append(M.Track(net, path, ports, st.wait, line=st.line, file=file))


def meet(el, path, a, b, name, line, file):
    """RL7: two rail ports that meet are joined, by a net of their own where no line names both."""
    ports = tuple(f"{p}.{n}" for p, n in (a, b))
    if not any(t.scope == path and set(ports) <= set(t.ports) for t in el.tracks):
        net = el.net_path(path, name)
        while net in el.nets or any(t.net == net for t in el.tracks):
            net += "-"
        el.tracks.append(M.Track(net, path, ports, made=True, line=line, file=file))


def finish(el, area):
    """What is known once the whole design stands: the networks, and what is out of place."""
    if not el.rail_ports and not any(el.cat.is_rail(e.name) for e in el.entities.values()):
        return
    _join(el)
    _grid(el)
    _edge(el, area)
    _open(el)


def _join(el):
    """RL7: the networks; RL8: two names of one module that are one network."""
    on = {}                                             # port -> the nets that name it
    for t in el.tracks:
        for p in t.ports:
            on.setdefault(p, []).append(t.net)
    ports = {}                                          # net -> its ports
    for p, nets in on.items():
        for n in nets:
            ports.setdefault(n, []).append(p)
    scope = {t.net: t.scope for t in el.tracks}
    made = {t.net for t in el.tracks if t.made}
    name = {}
    for start in ports:
        if start in name:
            continue
        seen, todo = {start}, [start]
        for n in todo:
            new = [m for p in ports[n] for m in on[p] if m not in seen]
            seen.update(new)
            todo += dict.fromkeys(new)
        whole = min(seen, key=lambda n: (n in made, n.count("/"), n))
        name.update(dict.fromkeys(seen, whole))
        said = {}
        for n in sorted(seen - made):
            said.setdefault(scope[n], []).append(n)
        for sc, nets in sorted(said.items()):
            if len(nets) < 2:
                continue
            by = _way(nets[0], nets[1], ports, on)
            line = max(t.line for t in el.tracks if t.net in nets)
            el.find("track-joined", ", ".join(nets), f"{nets[0]} and {nets[1]} are two train networks, and "
                    f"are joined at {', '.join(by)} (RL8)", line, next(
                        t.file for t in el.tracks if t.net == nets[1]),
                    advice="give them one name, or keep the tracks apart")
    el.tracks[:] = [replace(t, joined=name[t.net]) for t in el.tracks]


def _way(a, b, ports, on):
    """The ports by which net ``a`` comes to net ``b``."""
    came, todo = {a: None}, [a]
    for n in todo:
        for p in ports[n]:
            for m in on[p]:
                if m not in came:
                    came[m] = n, p
                    todo.append(m)
    out = []
    while came[b]:
        b, p = came[b]
        out.append(p.lstrip("."))
    return out[::-1]


def _grid(el):
    """RL2: every rail and rail port on the two-tile grid."""
    off = {}                                            # instance path -> the moves its rails ask for

    def add(inst, want):
        while inst:
            off.setdefault(inst, set()).add(want)
            inst = inst.rsplit("/", 1)[0] if "/" in inst else ""
    rail_of = {}
    for key, e in el.entities.items():
        if el.cat.is_rail(e.name):
            p = P.piece_of(e, el.root, el.cat)
            owner = key.rsplit("/", 1)[0]
            add(owner, T.off_grid(p))
            rail_of.setdefault(owner, f"its {e.name} at {e.piece.xy(el.root)[0]},{e.piece.xy(el.root)[1]}")
    for p in el.rail_ports.values():
        j = P.joints(p, el.root)[0][1]
        want = T.off_joint(j)
        add(p.instance, want)
        rail_of.setdefault(p.instance, f"its rail port {p.name}")
        if want != (0, 0) and not p.instance:
            (x, y), side = p.tracks[0][2][0].at(el.root)
            el.find("rail-grid", p.path, f"the rail port {p.name} is off the two-tile grid the game stands "
                    f"rails on (RL2)", p.line, p.file, advice=f"write it at @({x + want[0]}, {y + want[1]}, {side})")
    bad = {i for i, s in off.items() if s != {(0, 0)}}
    for i in sorted(bad):
        if len(off[i]) > 1:
            if not any(b.startswith(i + "/") for b in bad):
                el.find("rail-grid", i, "its rails are on no one grid of two tiles: some are a tile off the "
                        "others (RL2)", el.instances[i].line, _file(el, i))
            continue
        if any(i.startswith(b + "/") and len(off[b]) == 1 for b in bad):
            continue                                    # the instance round it is a tile off, all of it
        inst = el.instances[i]
        dx, dy = next(iter(off[i]))
        if inst.parent and el.root.find(f"{el.root.name}/{inst.parent}").to_world().rot % 2:
            dx, dy = dy, dx
        turn = f", rot {inst.at.rot}" if inst.at.rot else ""
        what = next(v for k, v in rail_of.items() if k == i or k.startswith(i + "/"))
        el.find("rail-grid", i, f"{i} stands at {inst.at.x},{inst.at.y}, which puts {what} off the "
                "two-tile grid the game stands rails on: the game would move them by a tile (RL2)",
                inst.line, _file(el, i), advice=f"@({inst.at.x + dx}, {inst.at.y + dy}{turn})")


def _file(el, path):
    """The file an instance is written in."""
    up = el.instances.get(el.instances[path].parent)
    return up.file if up is not None else el.source.top


def _edge(el, top):
    """RL5: a rail port stands on the edge of its module's area."""
    for p in el.rail_ports.values():
        a = el.instances[p.instance].area if p.instance else top
        if a is None:
            continue
        inside = P.within(a, el.root)
        for lane, _way, edges in p.tracks:
            for e in edges:
                (x, y), side = e.in_(el.root).at(el.root)
                dx, dy = P.STEP[side]
                if not inside((x, y)) or inside((x + dx, y + dy)):
                    el.find("port-off-edge", p.path, f"the track {lane} of the rail port {p.name} does not cross "
                            "the edge of its module's stated area (RL5, M46): a track takes the written cell "
                            "and the next one", p.line, p.file, advice="put it on the edge of the module's box")
                    break
            else:
                continue
            break


def _open(el):
    """M22 for rail ports: one of an instance that no line names and that meets no other."""
    named = {p for t in el.tracks for p in t.ports if t.scope != el.rail_ports[p].instance}
    for p in el.rail_ports.values():
        if p.instance and p.path not in named:
            el.find("open-port", p.path, f"the rail port {p.name} meets no other and is on no train net",
                    p.line, p.file, warning=True)
