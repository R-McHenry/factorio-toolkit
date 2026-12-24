"""Which ways through a branch place can run at once? North and south branch set off by d tiles, one kind or two (then with the way between them). No game."""
import parts, autosignal, model, itertools, sys
from kit import back
SHIFT = {0: '', 2: 'RL', 4: 'RSL', 6: 'RSSL', 8: 'RSSSL', 10: 'RSSSSL', 12: 'RSSSSSL'}
def over(m, c, d, y=1, top=-13, end=17):
    """The way between a branch north at c and one south at c + d (|d| <= 12), across a trunk."""
    s = SHIFT[abs(d)]; s = s.translate(str.maketrans('RL', 'LR')) if d > 0 else s; n = (end - top - (2 + 4 * len(s) if s else 0)) // 2; a = n // 2
    e = m.run((c, y + top, 8), 'S' * a + s + 'S' * (n - a), True); assert e == (c + d, y + end, 8), (e, c + d)
def place(d, kinds='AA', w=2, one=False):
    m = parts.Rails(); c = 81
    if w == 2: m.run((0, 5, 4), 'S' * 81); m.run((162, 1, 12), 'S' * 81)
    else: m.run((0, 1, 4), 'S' * 81, True)
    js = parts.tap(m, c, 'N', w), None if one else parts.tap(m, c + d, 'S', w)
    for j, k in zip(js, kinds):
        if j: m.bay(j, 12, k + 'side' + 'NS'[j[2] // 8])
    if len(set(kinds)) > 1: over(m, c, d) if w == 2 else over(m, c, d, end=13)
    for x, east in ((0, False), (162, True)):
        e = parts.fork(m, x + (13 if east else -13), 1, east, w); parts.across(m, x + (13 if east else -13), w); m.bay(e[0], 12, 'A' + 'WE'[east]); m.bay(e[1], 12, 'B' + 'WE'[east])
    return autosignal.compile(m)
def apart(T):
    G = model.Graph(T); R = {}
    for (a, b) in G.path:
        if G.names[a][0] == G.names[b][0]: continue
        r = '>'.join(n[-1] for n in (G.names[a], G.names[b])); js = G.joints(a, b)
        if r[0] != r[2]: R[r] = {G.block[k] for j, e in zip(js, js[1:]) for k, x, _ in G.at[j] if x == e and 42 < T.pieces[k].x < 122 and T.owner[k] != 'zone'}
    return [f'{a} {b}' for a, b in itertools.combinations(sorted(R), 2) if not R[a] & R[b]]
if __name__ == '__main__':
    for w in (2, 1):
        P = apart(place(0, 'AA', w, True)); print(f'trunk of {w}: one branch: {len(P)} pairs {P}')
        for ks in ('AA', 'AB'):
            for d in range(0, 28, 2):
                if d > 12 and ks == 'AB': continue
                T = place(d, ks, w); P = apart(T); print(f'trunk of {w}, {ks}, d {d:3}: {len(P):2} pairs, straight ways part {"E>W W>E" in P}, signals {len(T.signals)}, tiles {sum(p.length for p in T.pieces.values()):.0f} {autosignal.verify(T) or ""}')
