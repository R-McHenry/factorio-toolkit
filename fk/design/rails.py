"""Rail ports and train nets of a design (SPEC part 21, RL2, RL4-RL8).

A rail port is a face (``faces.py``) whose interface is of tracks: it is placed, fitted and met as any
face. What differs is what follows: it makes no belt port, and it is on a train net, whose lines
say which ports a train can drive between and which has no flow. The rails themselves are laid and
judged in ``fk.rail``.
"""
from __future__ import annotations

# TEST: RL2 tests/test_rails.py TheGrid: an instance a tile off is named with its place, turned or nested
# TEST: RL4 RL5 tests/test_rails.py RailPorts: the two kinds, where the track crosses, mates, fit, touching faces
# TEST: RL6 RL7 RL8 tests/test_rails.py TrainNets: lines, names, networks, two names joined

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
        for ln, (_n, _t, *ends) in zip(idef.lanes, face.lanes)), line=st.line, file=file)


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
        if pp in el.rail_ports or (ref.port is None and _stop(el, name, path, line, file)):
            out.append(pp)
            continue
        own = pp.rsplit(".", 1)[0]
        have = ", ".join(sorted(p.name for p in el.rail_ports.values() if p.instance == own))
        el.find("no-rail-port", where, f"{ref} is no rail port" + (
            f"; {ref.parts[0][0]} has {have}" if have and ref.port else ""), line, file,
            advice="a rail port is a plug or a socket of an interface of tracks (RL4)")
    return out


def _stop(el, name, path, line, file):
    """RL9: a train stop of the module's Literal as the end of a track: a rail port no train crosses."""
    key = el.names.get(path, {}).get(name)
    e = el.entities.get(key)
    if e is None or el.cat.entity(e.name).get("type") != "train-stop":
        return False
    x, y, d = P.centre(e, el.root, el.cat)
    j = T.stop_joint(int(x), int(y), d)
    side = "nesw"[j.h // 4]
    a, b = {"n": ((-1, 0), (0, 0)), "s": ((-1, -1), (0, -1)), "e": ((-1, -1), (-1, 0)), "w": ((0, -1), (0, 0))}[side]
    pp = f"{path}.{name}"
    el.rail_ports[pp] = M.RailPort(pp, path, name, (
        (name, "both", tuple(el.root.edge(j.x + dx, j.y + dy, side) for dx, dy in (a, b))),), key, line, file)
    return True


def track(el, st, file, path):
    """RL6: one line of a train net."""
    net = el.net_path(path, st.name)
    ports, to = ([pp for r in refs for pp in _named(el, r, path, net, st.line, file)] for refs in (st.ports, st.to))
    if len(ports) != len(set(ports)) or len(to) != len(set(to)):
        el.find("rail-net", net, "a line of a train net names a port once, or once on each side of its arrow", st.line, file)
    start, to = tuple(dict.fromkeys(ports)), tuple(dict.fromkeys(to))
    ports = tuple(dict.fromkeys(start + to))
    if ports:
        el.tracks.append(M.Track(net, path, ports, st.wait, start=start if to else (), to=to, line=st.line, file=file))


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
    for t in [t for t in el.tracks if t.net in el.nets]:        # its pieces would be the other's
        el.tracks.remove(t)
        el.find("net-name", t.net, f"{t.net.split('/')[-1]} is a net of items here, and a train net", t.line, t.file,
                advice="give one of them another name")
    _join(el)
    _grid(el)
    _edge(el, area)
    _open(el)


def _maps(tracks):
    """(port -> the nets that name it, net -> its ports)."""
    on, ports = {}, {}
    for t in tracks:
        for p in t.ports:
            on.setdefault(p, []).append(t.net)
            ports.setdefault(t.net, []).append(p)
    return on, ports


def networks(tracks) -> tuple:
    """RL7: the lines with their networks: the nets that share ports, called by the outermost."""
    on, ports = _maps(tracks)
    made = {t.net for t in tracks if t.made}
    name = {}
    for start in ports:
        if start in name:
            continue
        seen, todo = {start}, [start]
        for n in todo:
            new = dict.fromkeys(m for p in ports[n] for m in on[p] if m not in seen)
            seen.update(new)
            todo += new
        name.update(dict.fromkeys(seen, min(seen, key=lambda n: (n in made, n.count("/"), n))))
    return tuple(replace(t, joined=name[t.net]) for t in tracks)


def _join(el):
    """The networks (RL7), and two names of one module that are one network (RL8)."""
    el.tracks[:] = networks(el.tracks)
    on, ports = _maps(el.tracks)
    said = {}                                           # (network, module) -> net -> its last line
    for t in el.tracks:
        if not t.made:
            said.setdefault((t.joined, t.scope), {})[t.net] = t
    for nets in said.values():
        if len(nets) > 1:
            a, b = sorted(nets)[:2]
            t = max((nets[a], nets[b]), key=lambda t: t.line)
            el.find("track-joined", f"{a}, {b}", f"{a} and {b} are two train networks, and are joined at "
                    f"{', '.join(_way(a, b, ports, on))} (RL8)", t.line, t.file,
                    advice="give them one name, or keep the tracks apart")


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
    moves, seen = [], {}
    for key, e in el.entities.items():
        if el.cat.is_rail(e.name):
            owner, (x, y) = key.rsplit("/", 1)[0], e.piece.xy(el.root)
            moves.append((owner, T.off_grid(P.piece_of(e, el.root, el.cat))))
            seen.setdefault(owner, f"its {e.name} at {x},{y}")
    for p in el.rail_ports.values():
        want = T.off_joint(P.joints(p, el.root)[0][1])
        moves.append((p.instance, want))
        seen.setdefault(p.instance, f"its rail port {p.name}")
        if want != (0, 0) and not p.instance:
            (x, y), side = p.tracks[0][2][0].at(el.root)
            el.find("rail-grid", p.path, f"the rail port {p.name} is off the two-tile grid the game stands "
                    "rails on (RL2)", p.line, p.file, advice=f"write it at @({x + want[0]}, {y + want[1]}, {side})")
    blamed = dict(P.blame(moves))
    for i, by in blamed.items():
        inst = el.instances[i]
        if by is not None and blamed.get(el.stood_by.get(i)) == by:
            continue                                    # it stands against one that is off, and moves with it
        if by is None:
            if not _odd_ports(el, i):
                el.find("rail-grid", i, "its rails are on no one grid of two tiles: some are a tile off the "
                        "others (RL2)", inst.line, _file(el, i))
            continue
        dx, dy = by
        if inst.parent and el.root.find(f"{el.root.name}/{inst.parent}").to_world().rot % 2:
            dx, dy = dy, dx
        turn = f", rot {inst.at.rot}" if inst.at.rot else ""
        what = next(v for k, v in seen.items() if k == i or k.startswith(i + "/"))
        el.find("rail-grid", i, f"{i} stands at {inst.at.x},{inst.at.y}, which puts {what} off the "
                "two-tile grid the game stands rails on: the game would move them by a tile (RL2)",
                inst.line, _file(el, i), advice=f"@({inst.at.x + dx}, {inst.at.y + dy}{turn})")


def _odd_ports(el, i):
    """RL2: the rail ports of a module that are a tile off its other ones, each with its place. Said once for a kind."""
    node = el.root.find(f"{el.root.name}/{i}")
    ports, by = [p for p in el.rail_ports.values() if p.instance == i and not p.stop], {}
    for p in ports:
        by.setdefault(T.off_joint(P.joints(p, node)[0][1]), []).append(p)
    if len(by) < 2:
        return False
    right = max(by, key=lambda w: (len(by[w]), -ports.index(by[w][0])))
    good = " and ".join(p.name for p in by[right][:3])
    for want, odd in by.items():
        for p in odd if want != right else ():
            if (p.file, p.line) in el.odd_ports:
                continue
            el.odd_ports.add((p.file, p.line))
            (x, y), side = p.tracks[0][2][0].at(node)
            dx, dy = (want[0] - right[0]) % 2, (want[1] - right[1]) % 2
            deep = dy if side in "ns" else dx               # off across its edge: the edge itself has to move
            out = 1 if side in "es" else -1
            at = (x + dx, y + dy * out) if side in "ns" else (x + dx * out, y + dy)
            el.find("rail-grid", p.path, f"the rail port {p.name} is a tile off the grid of two tiles that {good} "
                    f"{'is' if len(by[right]) == 1 else 'are'} on (RL2)", p.line, p.file, advice=f"write it at @({at[0]}, {at[1]}, {side})"
                    + (", with the edge of the box there: a tile further out, or a tile further in" if deep else ""))
    return True


def _file(el, path):
    """The file an instance is written in."""
    up = el.instances.get(el.instances[path].parent)
    return up.file if up is not None else el.source.top


def _edge(el, top):
    """RL5: a rail port stands on the edge of its module's area."""
    for p in el.rail_ports.values():
        a = el.instances[p.instance].area if p.instance else top
        if a is None or p.stop:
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
        if p.instance and p.path not in named and not p.stop:
            el.find("open-port", p.path, f"the rail port {p.name} meets no other and is on no train net",
                    p.line, p.file, warning=True)
