"""fk.rail.judge: is every train net driven as its lines say (RL8, RL13, RL14, RL16, RL17)."""
from __future__ import annotations

# TEST: RL13 RL14 tests/test_rails.py Judging: a rail out, a signal the wrong way, a port with no rail
# TEST: RL16 tests/test_rails.py Judging: a stop that cannot be reached, a stop with no rail
# TEST: RL17 tests/test_rails.py Judging: a signal half way along a bay

from ..judge.table import JudgeNet
from ..report import UNRESOLVED, Finding
from . import ports as P
from . import track as T
from .drive import Ways, keeper, pairs

TRAIN = 24                                              # tiles: three cars, as lay_tracks takes the longest train to be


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
    at = _stops_at(ways, layout, cat)
    stray += _stops(ways, at)
    early = _early(ways, at)
    found += stray + early
    return nets, found, stray, lines + [f.text() for f in stray + early]


def _stops_at(ways, layout, cat):
    """{network of rails, or None: [(key of a train stop, the joint where a stopped train's front stands)]}."""
    net, at = ways.together(), {}
    for key, e in layout.entities.items():
        if e.name == "train-stop":
            x, y, d = P.centre(e, layout.node, cat)
            j = T.stop_joint(int(x), int(y), d)
            at.setdefault(net.get(min(j, j.back)), []).append((key, j))
    return at


def _stops(ways, at):
    """RL16: every stop on one network of rails can be reached from every other."""
    out = [Finding("stop-off-track", key, "no rail ends or runs on beside this train stop, where the front of a stopped train "
                   "would stand (RL16)", step="judge", cls=UNRESOLVED, advice="a stop stands right of the track, as the train "
                   "comes to it") for key, _j in at.get(None, ())]
    for net, stops in at.items():
        if net is None:
            continue
        for key, j in stops if len(stops) > 1 else ():
            seen = ways.reach(j, j.back)
            no = [k for k, to in stops if to not in seen]
            if no:
                out.append(Finding("stop-cut-off", key, f"no train can drive from the stop {key} to " + ", ".join(no[:3])
                                   + (f" and {len(no) - 3} more" if len(no) > 3 else "") + ", though rails join them (RL16)",
                                   step="judge", cls=UNRESOLVED, advice="a way that is missing at a junction, or a signal on one "
                                   "side of a track alone"))
    return out


def _early(ways, at):
    """RL17: a train that has left the block of its stop, for which the next one is sent, and stands in that one's way."""
    out = []
    for net, stops in at.items():
        for key, j in stops if net is not None and len(stops) > 1 else ():
            others = [k for name, to in stops if name != key for k in (to, to.back)]
            if j not in ways.reach(*others):
                continue                                # said already (RL16)
            worst = None
            for first, stood in _halts(ways, j):
                far = sum(ways.pieces[k].length for _a, _b, k in stood)
                shut, long = set(), 0.0                 # what the shortest such train stands on: the last of it
                for a, b, k in reversed(stood):
                    if long < TRAIN:
                        shut.add((b.back, a.back))
                        long += ways.pieces[k].length
                if far >= TRAIN and (worst is None or far > worst[0]) and j not in ways.reach(*others, shut=shut):
                    worst = far, first, stood[-1][1]
            if worst:
                far, first, end = worst
                out.append(Finding("stop-free-early", key, f"the game sends the next train to {key} once the last one is past the signal "
                                   f"at {first.x},{first.y}, and a train of {TRAIN} to {far:.0f} tiles can then still stand on the one way in, "
                                   f"before the signal at {end.x},{end.y}: the two can wait for each other for good (RL17)",
                                   step="judge", warning=True, advice="take the signals off the track between the stop and the place "
                                   "where trains can pass each other, or make the first a chain signal"))
    return out


def _halts(ways, j):
    """[(the signal that ends the block of a stop, [(joint, joint, key)])]: the pieces past that signal on which a train that
    has left the stop can come to stand, up to the signal it waits at. A train passes a chain signal only when it may pass the
    next one too, so it stands only behind a rail signal it has passed."""
    out, todo, seen = [], [(s, None, False, ()) for s in (j, j.back)], set()
    while todo:
        at, first, may, past = todo.pop()
        if (at, first, may) in seen or ways.shut(at):
            continue
        seen.add((at, first, may))
        sig = ways.signal(at)
        if sig:
            if may:
                out.append((first, past))
                continue
            first, may = first or at, ways.kind[sig] == "rail-signal"
        for to, k in ways.on.get(at, ()):
            todo.append((to, first, may, past + ((at, to, k),) if first else ()))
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
