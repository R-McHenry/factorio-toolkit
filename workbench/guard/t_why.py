"""Why the guard still locks some 5-train states when every station has its own name. The states were laid with trains
already bound for bays that others stand in, which the guard would never have allowed. Prediction: a train wired out of
its one bay may not start, or if it is on the link it stands there, until that bay is empty. Compare with near.jsonl."""
import json, sys, collections
import rules, near
E, W = 6, 7
def gets_home(state):
    """Can every train reach its own bay in some order, if none may set off for a bay that is not empty?"""
    st = frozenset((t[0] if t[2] == 0 else E if t[0] < 3 else W, t[1]) for t in state if t[0] != 's'); fixed = {t[1] for t in state if t[0] == 's'}
    seen, q = {st}, [st]; best = len(st)
    while q:
        s = q.pop(); at = {p for p, _ in s} | fixed | HOME(st, s)
        if not s: return True
        for p, d in s:
            if d in at: continue
            if p < 6:
                l = E if p < 3 else W
                if l in at: continue
                m = (s - {(p, d)}) | {(l, d)}
            else: m = s - {(p, d)}
            m = frozenset(m)
            if m not in seen: seen.add(m); q.append(m)
    return False
def HOME(start, s): return {d for _, d in start} - {d for _, d in s}     # bays whose train is home
R = rules.Rules(5); K = near.killers(R); got = {}
for l in open(sys.argv[1]):
    r = json.loads(l)
    if r[0] == 'guard': got[r[1]] = r[2]
c = collections.Counter((not gets_home(K[i][0]), bool(v)) for i, v in got.items())
print('(model says stuck, game locked):', dict(c))
occ = lambda s: {t[0] for t in s if t[0] != 's' and t[2] == 0} | {t[1] for t in s if t[0] == 's'}
n = lambda s: sum(t[0] != 's' and t[1] in occ(s) for t in s)
print('trains bound for a bay that another stands in, by outcome:', {('locked' if k else 'freed'): dict(collections.Counter(n(K[i][0]) for i, v in got.items() if bool(v) == k)) for k in (True, False)})
