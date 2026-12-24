"""The numbers in the README: each design at the number of trains chosen on traffic seeds 1 to 3, run on seeds 11, 12 and 13.
python3.12 final.py [part of a name, or =NAME ...]     -> results.json (rows of the same design are replaced)"""
import sys, json, os, statistics as st, re
import bench, designs
from ways import ways
from rings import rings
FINAL = json.load(open('final.json'))                # {design: trains}
if __name__ == '__main__':
    old = json.load(open('results.json')) if os.path.exists('results.json') else []
    for n, t in FINAL.items():
        if sys.argv[1:] and not any(a[1:] == n if a[0] == '=' else a in n for a in sys.argv[1:]): continue
        S, T, x = designs.get(n); R = bench.run([(S, T, t, s) for s in (11, 12, 13)], quiet=True); c = bench.cost(T); w = ways(S, T); m = lambda k: st.mean(r[k] for r in R)
        lock = {str(sl): rings(S, T, sl)['trains'] for sl in (0, 100, 1000)}
        old = [r for r in old if r['design'] != n] + [dict(design=n, **r, cost=c, ways=w, trains_to_fill_smallest_circle=lock, **(x or {})) for r in R]; json.dump(old, open('results.json', 'w'), indent=0)
        print(f"{n:14} {S.name:12} {t:3} trains {m('trips'):6.1f} a minute (sd {st.stdev(r['trips'] for r in R):.1f}) track {c['track']} signals {c['signals']} per1000 {m('per1000'):.2f} secs {m('secs'):.1f} held {m('held'):.0%} idle {m('idle'):.1f} stuck {sum(r['stuck'] for r in R)} spare {(x or {}).get('spare', '-')} lock {lock}", flush=True)
