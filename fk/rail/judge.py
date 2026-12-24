"""fk.rail.judge: is every train net driven as its lines say (RL8, RL13, RL14, RL16)."""
from __future__ import annotations

# TEST: RL13 RL14 tests/test_rails.py Judging: a rail out, a signal the wrong way, a port with no rail
# TEST: RL16 tests/test_rails.py Judging: a stop that cannot be reached, a stop with no rail

from ..judge.table import JudgeNet
from ..report import UNRESOLVED, Finding
from . import ports as P
from . import track as T
from .drive import Ways, keeper, pairs


def judge_tracks(design, layout, cat):
    """([JudgeNet], [finding], [finding that counts against the verdict], [line]) of the train nets."""
    if not design.rail_ports:
        return [], [], [], []
    node = layout.node
    ways = Ways(layout, cat)
    keepers = {}

    def keep(scope):
        if scope not in keepers:
            keepers[scope] = keeper(design, layout, cat, scope)
        return keepers[scope]
    nets, found, stray, lines = [], [], [], []
    bare = set()                                        # the ports with no rail inside their module
    lined = {p for t in design.tracks if t.ways for p in t.ports if design.rail_ports[p].instance == t.scope}
    for p in design.rail_ports.values():
        own = keep(p.instance)
        for lane, (_way, j) in zip(p.tracks, P.joints(p, node)):
            if not any(own(k) for _to, k in ways.on.get(j.back, ())):
                bare.add(p.path)
                if p.path in lined:                     # its module's own line says so (RL13)
                    continue
                stray.append(Finding("track-end", p.path, f"no rail of its module reaches the rail port at {j.x},{j.y}, on its "
                                     f"track {lane[0]} (RL14)", p.line, p.file, step="judge", cls=UNRESOLVED))
    for t in design.tracks:
        if not t.ways:
            continue
        no, short, begun = [], None, False
        for p, q, a, b in pairs(design, t, node):
            if t.made and bare & set(t.ports):
                continue                                # said already
            far, why = ways.drive(a, b, keep(t.scope))
            if why:
                begun |= not why.startswith("no rail begins")
                no.append(f"{p.lstrip('.')} to {q.lstrip('.')}: {why}")
            else:
                short = far if short is None else min(short, far)
        name = str(t).replace(": ", " (", 1) + ")"
        if no:
            text = "; ".join(no[:3]) + (f"; and {len(no) - 3} more" if len(no) > 3 else "")
            found.append(Finding("no-drive", t.net, f"{name}: no train can drive from {text} (RL13)", t.line, t.file,
                                 step="judge", cls=UNRESOLVED))
            nets.append(JudgeNet(t.net, begun, False, met=False, cls=UNRESOLVED if begun else "", reason=text))
            lines.append(f"{name}: not joined ({text})")
        else:
            nets.append(JudgeNet(t.net, True, True))
            if not t.made:
                lines.append(f"{name}: a train can drive between them"
                             + (f", the shortest way {short:.0f} tiles" if short else ""))
    stray += _apart(design, ways, node)
    stray += _stops(ways, layout, cat)
    found += stray
    return nets, found, stray, lines + [f.text() for f in stray]


def _stops(ways, layout, cat):
    """RL16: every stop on one network of rails can be reached from every other."""
    net, at = ways.together(), {}
    for key, e in layout.entities.items():
        if e.name == "train-stop":
            x, y, d = P.centre(e, layout.node, cat)
            j = T.stop_joint(int(x), int(y), d)
            at.setdefault(net.get(min(j, j.back)), []).append((key, j))
    out = [Finding("stop-off-track", key, "no rail ends or runs on beside this train stop, where the front of a stopped train "
                   "would stand (RL16)", step="judge", cls=UNRESOLVED, advice="a stop stands right of the track, as the train "
                   "comes to it") for key, _j in at.pop(None, ())]
    for stops in at.values():
        for key, j in stops if len(stops) > 1 else ():
            seen = ways.reach(j, j.back)
            no = [k for k, to in stops if to not in seen]
            if no:
                out.append(Finding("stop-cut-off", key, f"no train can drive from the stop {key} to " + ", ".join(no[:3])
                                   + (f" and {len(no) - 3} more" if len(no) > 3 else "") + ", though rails join them (RL16)",
                                   step="judge", cls=UNRESOLVED, advice="a way that is missing at a junction, or a signal on one "
                                   "side of a track alone"))
    return out


def _apart(design, ways, node):
    """RL8: two networks whose ports the rails join."""
    at = {}                                             # joint, either way -> [(network, port)]
    for t in design.tracks:
        for p in t.ports:
            for _way, j in P.joints(design.rail_ports[p], node):
                for k in (j, j.back):
                    at.setdefault(k, []).append((t.joined, p))
    out, said = [], set()
    for start in sorted(at):
        net, port = at[start][0]
        seen, todo = {start}, [start]
        for j in todo:
            for to, _k in ways.on.get(j, ()):
                other = next(((n, q) for n, q in at.get(to, ()) if n != net), None)
                if other and frozenset((net, other[0])) not in said:
                    said.add(frozenset((net, other[0])))
                    out.append(Finding("track-joined", f"{net}, {other[0]}", f"{net} and {other[0]} are two train networks, and "
                                       f"rails join them, from {port.lstrip('.')} to {other[1].lstrip('.')} (RL8)", step="judge",
                                       cls=UNRESOLVED, advice="give them one name, or keep the tracks apart"))
                if to not in seen and to not in at:
                    seen.add(to)
                    todo.append(to)
    return out
