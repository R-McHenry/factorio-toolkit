"""The model again, with the game's own booking rule as measured (t_slot.py), and with the one thing that breaks it.
A train is (where it stands, the bay it has booked or None, whether the stop it stands at still counts it). A bay may be
booked if no train has it booked and its stop counts nobody. A `hand` (switched to manual and back, or its stop rebuilt)
loses a train both its booking and its slot, as the game does; it may strike at any time, in a bay or on the link.
Locked: with no more hands, some train can never leave where it stands."""
import collections, sys
from multiprocessing import Pool
E, W = 6, 7                                                          # the link's two tracks; bays 0-2 are A, 3-5 are B
SIDE = lambda p: 'A' if p < 3 or p == E else 'B'                     # the side a train comes from: E carries A to B
key = lambda s: tuple(sorted(s, key=str))
def events(st, premise, wired, hands):
    at = {t[0] for t in st}; booked = {t[1] for t in st}; counts = {t[0] for t in st if t[2]}; out = []
    for t in st:
        p, d, c = t; rest = [x for x in st if x != t]
        if d is None:
            for j in ((3, 4, 5) if SIDE(p) == 'A' else (0, 1, 2)):
                if j not in booked and j not in counts and not (j in at and 'AB'[j > 2] in wired): out.append((p, 'book', key(rest + [(p, j, c and not premise)])))
        elif p < 6:
            q = E if p < 3 else W
            if q not in at: out.append((p, 'move', key(rest + [(q, d, False)])))
        elif d not in at: out.append((p, 'move', key(rest + [(d, None, True)])))
        if (p < 6 and 'bay' in hands or p > 5 and 'link' in hands) and (d is not None or c): out.append((p, 'hand', key(rest + [(p, None, False)])))
    return out
def job(a):
    n, premise, wired, hands = a; s = key([(p, None, True) for p in ((0, 1, 3) if n == 3 else (0, 1, 3, 4) if n == 4 else (0, 1, 2, 3, 4))]); S = {s: None}; q = [s]
    while q:
        s = q.pop(); S[s] = events(s, *a[1:])
        for _, _, m in S[s]:
            if m not in S: S[m] = None; q.append(m)
    pred = collections.defaultdict(set); can = set()
    for s, ev in S.items():
        for p, k, m in ev:
            if k == 'move': can.add((s, p))
            if k != 'hand': pred[m].add((s, p, k))
    q = list(can)
    while q:
        m, p = q.pop()
        for s, by, k in pred[m]:
            if (s, p) not in can and (by != p or k == 'book') and any(t[0] == p for t in s): can.add((s, p)); q.append((s, p))
    lock = [s for s in S if any((s, t[0]) not in can for t in s)]
    # how few hands does the shortest way into a locked state take?
    few = None
    if lock and hands:
        D = {key([(p, None, True) for p in ((0, 1, 3) if n == 3 else (0, 1, 3, 4) if n == 4 else (0, 1, 2, 3, 4))]): 0}; dq = collections.deque(D); L = set(lock)
        while dq:
            s = dq.popleft()
            for _, k, m in S[s]:
                c = D[s] + (k == 'hand')
                if c < D.get(m, 99): D[m] = c; (dq.append if k == 'hand' else dq.appendleft)(m)
        few = min(D[s] for s in L)
    return len(S), len(lock), few
ROWS = [('premise: slot free once cleared to go', (True, '', '')), ('premise, every station wired', (True, 'AB', '')), ('the game as it is', (False, '', '')),
        ('hand on trains in bays', (False, '', 'bay')), ('  and the B stations wired', (False, 'B', 'bay')), ('  and every station wired', (False, 'AB', 'bay')),
        ('hand on trains on the link', (False, '', 'link')), ('  and every station wired', (False, 'AB', 'link'))]
if __name__ == '__main__':
    J = [(n, *r) for _, r in ROWS for n in (3, 4, 5)]
    with Pool(1) as p: R = dict(zip(J, p.map(job, J)))
    print(f'{"locked states of all reachable":40}' + ''.join(f'{f"{n} trains":>28}' for n in (3, 4, 5)))
    for nm, r in ROWS: print(f'{nm:40}' + ''.join('{:>28}'.format('{1} of {0}'.format(*R[(n, *r)]) + (f' ({R[(n, *r)][2]} hands)' if R[(n, *r)][2] is not None else '')) for n in (3, 4, 5)))
