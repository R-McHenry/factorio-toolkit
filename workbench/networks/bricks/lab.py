"""Try designs: python3.12 lab.py [seeds=1,2] [trains=..] [minutes=8] name ...   Each run adds rows to lab.jsonl."""
import sys, json, statistics as st, time
import bench
from ways import ways
def lab(name, S, T, trains, seeds=(1, 2), minutes=8, holds=0, extra=None, out='lab.jsonl', quiet=False):
    c = bench.cost(T); w = ways(S, T); R = []
    print(f"{name} [{S.name}] track {c['track']} signals {c['signals']} (chain {c['chain']}) mean way {w['mean']} through a station {w['far']}/{w['pairs']} none {w['none']}" + (f' {extra}' if extra else ''), flush=True)
    for n in trains:
        q = bench.run([(S, T, n, s) for s in seeds], quiet=True, minutes=minutes); R += q; m = lambda k: st.mean(r[k] for r in q)
        print(f"  {n:3} trains: {m('trips'):6.2f} a minute (sd {st.stdev([r['trips'] for r in q]) if len(q) > 1 else 0:.2f}), {m('per1000'):5.2f} per 1000 tiles, {m('secs'):5.1f} s a trip (longest {max(r['longest'] for r in q)}), held {m('held'):.0%}, idle {m('idle'):.1f}, stuck {sum(r['stuck'] for r in q)}, no path {sum(r['nopath'] for r in q)}", flush=True)
    with open(out, 'a') as f:
        for r in R: f.write(json.dumps(dict(design=name, **r, cost=c, ways=w, **(extra or {}))) + '\n')
    if holds: print('   held at', bench.holds(T, S.name, holds), flush=True)
    return R
if __name__ == '__main__':
    import designs
    a = dict(x.split('=') for x in sys.argv[1:] if '=' in x); seeds = tuple(map(int, a.get('seeds', '1,2').split(',')))
    for n in [x for x in sys.argv[1:] if '=' not in x]:
        S, T, extra = designs.get(n); k = len(S.sites); tr = [int(x) for x in a['trains'].split(',')] if 'trains' in a else {6: [4], 12: [8, 9], 24: [14, 18], 48: [26, 34]}.get(k, [k // 2])
        lab(n, S, T, tr, seeds, float(a.get('minutes', 8)), int(a.get('holds', 0)), extra)
