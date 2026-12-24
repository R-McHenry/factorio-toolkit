"""Can a tree with waiting zones lock up? Every state its trains can reach (flight.py), on small trees; no game.
guard: a train sets out for a bay only when no train stands in it (the bench's rule, and the game's own with a train limit of 1).
no guard: it may set out as soon as the train in that bay has left for another station by the clock, though it is still in the bay."""
import copy, sys, time, collections
import flight, model, autosignal, evens, tree, parts, bench, draw
from tree import Tree, junction
from kit import cross2, back
CAP = 60_000_000
class Table(flight.Table):
    guard = True
    def row(self, s):
        r = super().row(s)
        return r if s[0] != 's' or not self.guard else (*r[:3], [(n, g, {self.G.home[g]}) for n, g, _ in r[3]])
def named(m):
    for i, j in enumerate(m.open): m.bay(j, 12, 'AB'[i % 2] + str(i // 2))
    return m
def link(road=16, w=1, xs=(13,), sides=False):
    """Two clusters with a zone between; `sides`: all A in one, all B in the other, so every trip goes through."""
    m = Tree(); g = (0, 5, 4); evens.arms12(m, g, road // 2, xs, w); evens.arms12(m, (0, 1, 12), road // 2, xs, w); n = len(m.open)
    if sides: [m.bay(j, 12, 'AB'[i * 2 // n] + str(i % (n // 2))) for i, j in enumerate(m.open)]; return m
    return named(m)
def tapped():
    """Two tracks, opposite branches of one kind 6 tiles apart, zones between: the branch places of the larger networks."""
    m = Tree(); c, e = tree.comb((13, 45), 2, 6); m.hang(c, e, (0, 5, 4)); c, e = tree.comb((13, 45), 2, 6); m.hang(c, e, m.grow((0, 1, 12), 14))
    for i, j in enumerate(m.open): m.bay(j, 12, 'AABABBAB'[i] + str(i))
    return m
def star(arm=14):
    """Three clusters of two bays round one T: zones meet at a junction."""
    m = Tree(); J = junction(m, cross2('NES'), 1, 1); [evens.arms12(m, e, arm, (13,)) for e in J.values()]; return named(m)
def six(w=1, gaps=(1, 1), xs=(1, 51, 101)): return named(evens.h6(gaps, w, xs, 0))
def middle(plait):
    """Four tracks between two Ts, a cluster of two on every arm; trains may take either track."""
    m = Tree(); q = parts.plait_tee if plait else parts.fat_tee; e = q(m); a = e['E']
    a = parts.plait(m, parts.swap(m, parts.plait(m, a, 12)), 12) if plait else parts.road4(m, parts.change(m, parts.road4(m, a, 12)), 12)
    r = Tree(); e2 = q(r); x, y, _ = e2['E']; y0 = a[1] + (4 if plait else -4)                    # the other T, turned about: its track out is our track in
    f = m.lay(r, 2, a[0] + x, y0 + y)
    for g in (e['N'], e['S'], f(e2['N']), f(e2['S'])): evens.arms12(m, g, 14, (13,))
    return named(m)
def look(name, m, trains, guard=True, bad=None, slack=0, **kw):
    T = autosignal.compile(m, **kw); f = autosignal.verify(T)
    if bad: bad(T)
    G = model.Graph(T); G.stops = [copy.copy(s) for s in G.stops]
    for s in G.stops: s.name = s.name[0]
    for n in trains:
        t = time.time(); tab = Table(G); tab.guard = guard; tab = type('X', (Table,), {'guard': guard})(G, slack); r = tab.explore(list(range(n)), cap=CAP)
        print(f"{name}, {len(G.stops)} stations, {n} trains, {'guard' if guard else 'no guard'}: {r['states']} states{'' if r['full'] else ' (cut off)'}, most on the move {r.get('moving')}, dead {r.get('dead', '?')}; {time.time() - t:.0f} s; checks: {f or 'fine'}", flush=True)
        for s in r.get('still', [])[:1]: print('    for example:', [x if x[0] == 's' else (G.names[x[0]], [e if e[0] in ('h', 'g') else e[:3] for e in x[1]]) for x in s])
if __name__ == '__main__':
    pick = sys.argv[1:] or ['good', 'middle', 'bad']
    if 'good' in pick:
        look('one track, no zone', six(), (3, 4, 5)); look('two tracks, zones between', six(2, (2, 2)), (3, 4)); look('two clusters, a zone', link(), (2, 3)); look('three zones at a T', star(), (3, 4)); look('two tracks, branches 6 tiles apart', tapped(), (3,)); look('all A left, all B right', link(16, 1, (13, 39), True), (3, 4))
    if 'middle' in pick: look('four tracks in the middle, any track', middle(False), (2, 3), slack=60); look('four plaited tracks, any track', middle(True), (2, 3), slack=60)
    if 'bad' in pick:
        look('two clusters, a zone', link(), (3,), guard=False); look('three zones at a T', star(), (3, 4), guard=False); look('all A left, all B right', link(16, 1, (13, 39), True), (3, 4), guard=False)
        look('three zones too short for a train', star(4), (3, 4), room=10); look('two clusters, a zone too short', link(4), (3,), room=10)
