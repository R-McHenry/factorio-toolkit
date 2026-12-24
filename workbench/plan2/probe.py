"""How much hangs on a doubtful thing: the best plan shortened again without it.  probe.py FILE"""
from search import *
def again(g, w, act, S, drop=()):
    g = dict(g, T={k: v for k, v in g['T'].items() if k not in drop})
    try: b = begin(w, g, S)
    except SystemExit as x: print(x, end=' '); return None
    e = S.judge(*b, more=6, trust=.25); return e['total'] if e else None
if __name__ == '__main__':
    g = json.load(open(sys.argv[1])); m = g['mode']; mk = lambda **k: World({'rocket-part': 100}, modules='m' in m, beacons='b' in m, am3='3' in m, **k); q = lambda s: None
    w = mk(); S = Search(w, g['act'], 1, log=q); print('as it is', round(g['total'], 2), 'again', round(again(g, w, g['act'], S), 2), flush=True)
    for k in [k for k in g['T'] if k not in S.must]:
        d = {k}; st = [k]
        while st:
            for x in S.desc[st.pop()]:
                if x in g['T'] and x not in d: d.add(x); st.append(x)
        if 'electric-mining-drill' in d: d |= {x for x in g['T'] if x.startswith('uranium')}
        if not d & S.must: r = again(g, w, g['act'], S, d); print('without', sorted(d), r and round(r, 2), flush=True)
    w = mk(); w.nostar = True; w.table.cache_clear(); S = Search(w, g['act'], 1, log=q); r = again(g, w, g['act'], S); print('without the layout of one beacon for twelve machines', r and round(r, 2), flush=True)
