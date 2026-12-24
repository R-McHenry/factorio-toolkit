"""fk.rail.judge: is every train net driven as its lines say (RL8, RL13, RL14)."""
from __future__ import annotations

# TEST: RL13 RL14 tests/test_rails.py Judging: a rail out, a signal the wrong way, a port with no rail

from ..judge.table import JudgeNet
from ..report import UNRESOLVED, Finding
from . import ports as P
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
    for p in design.rail_ports.values():
        own = keep(p.instance)
        for lane, (_way, j) in zip(p.tracks, P.joints(p, node)):
            if not any(own(k) for _to, k in ways.on.get(j.back, ())):
                bare.add(p.path)
                stray.append(Finding("track-end", p.path, f"no rail of its module reaches the rail port at {j.x},{j.y}, on its "
                                     f"track {lane[0]} (RL14)", p.line, p.file, step="judge", cls=UNRESOLVED))
    for t in design.tracks:
        if len(t.ports) < 2:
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
        name = f"track {t.net} ({', '.join(p.lstrip('.') for p in t.ports)})"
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
    found += stray
    return nets, found, stray, lines + [f.text() for f in stray]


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
