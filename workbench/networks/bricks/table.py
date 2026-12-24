"""The table of the README from results.json."""
import json, collections, statistics as st
R = json.load(open('results.json')); D = collections.defaultdict(list); [D[r['design']].append(r) for r in R]
L = {}
for l in open('long.jsonl'):
    r = json.loads(l)
    if r.get('every') == 1 and r['minutes'] == 30: L[r['design'], r['trains']] = r
key = lambda n: ({'e': 0, 'b': 1, 'r': 2}[D[n][0]['scene'][0]], len(D[n][0]['scene']), D[n][0]['scene'], -st.mean(r['trips'] for r in D[n]))
print('| Scene | Design | Trips a minute (sd) | Track | Signals | Trips per 1000 tiles | Seconds a trip | Trains | Spare ground | Standing still after 30 minutes | Trains that fill a circle |\n|---|---|---|---|---|---|---|---|---|---|---|')
for n in sorted(D, key=key):
    q = D[n]; m = lambda k: st.mean(r[k] for r in q); r = q[0]; l = r['trains_to_fill_smallest_circle']; a, b, c = l['0'], l['100'], l['1000']; circle = f'{a}' if a else f'none; {b} if 100 tiles longer' if b else f'none; {c} if 1000 tiles longer' if c else 'none'
    print(f"| {r['scene']} | `{n}` | **{m('trips'):.1f}** ({st.stdev(x['trips'] for x in q):.1f}) | {r['cost']['track']} | {r['cost']['signals']} | {m('per1000'):.1f} | {m('secs'):.1f} | {r['trains']} | {r.get('spare', '')} | {L[n, r['trains']]['stuck'] if (n, r['trains']) in L else '?'} | {circle} |")
