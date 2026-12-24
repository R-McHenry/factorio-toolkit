"""Run several networks side by side and keep every row: arms.go(file, S, {name: track}, trains, seeds)."""
import bench, json, os, statistics as st, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
def table(R, out=sys.stdout):
    names = list(dict.fromkeys((r['scene'], r['name']) for r in R))
    for sc, nm in names:
        Q = [r for r in R if (r['scene'], r['name']) == (sc, nm)]; c = Q[0]['cost']; print(f"{sc} {nm}: {c['track']} tiles, {c['signals']} signals" + (f", spare {Q[0]['spare']}" if 'spare' in Q[0] else ''), file=out)
        for n in sorted({r['trains'] for r in Q}):
            q = [r for r in Q if r['trains'] == n]; m = lambda k: st.mean(r[k] for r in q)
            print(f"  {n:3} trains: {m('trips'):6.2f} trips a minute (sd {st.stdev([r['trips'] for r in q]) if len(q) > 1 else 0:.2f}, {len(q)} runs), {m('per1000'):5.2f} per 1000 tiles, {m('secs'):5.1f} s a trip (longest {max(r['longest'] for r in q)}), held {m('held'):.0%}, idle {m('idle'):.1f}, stuck {sum(r['stuck'] for r in q)}, no path {sum(r['nopath'] for r in q)}", file=out, flush=True)
def go(file, rows, batch=12, quiet=False, **kw):
    """rows: (name, scene, track, trains, seed) or with a dict of extras at the end; a few surfaces at a time. Rows are added to results/<file>.json."""
    p = os.path.join(HERE, 'results', file + '.json'); R = json.load(open(p)) if os.path.exists(p) else []; new = []
    for i in range(0, len(rows), batch):
        part = rows[i:i + batch]; t = time.time()
        for w, r in zip(part, bench.run([q[1:5] for q in part], quiet=True, **kw)): new.append(dict(name=w[0], cost=bench.cost(w[2]), **r, **(w[5] if len(w) > 5 else {})))
        json.dump(R + new, open(p, 'w'), indent=0); print(f'# {i + len(part)}/{len(rows)} in {time.time() - t:.0f} s', flush=True)
    if not quiet: table(new)
    return new
def grid(S, tracks, trains, seeds, extra=None): return [(n, S, T, k, s) + ((extra[n],) if extra else ()) for n, T in tracks.items() for k in trains for s in seeds]
