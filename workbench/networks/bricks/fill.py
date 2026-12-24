"""Puts the measured tables into README.md between the <!--name--> marks (joints.json, results.json, long.jsonl, lab.jsonl)."""
import json, re, subprocess, sys, os, collections, statistics as st
def joints():
    if os.path.exists('logs/log.jobs'):                   # keep the rows t_joint.py printed
        J = {}
        for l in open('logs/log.jobs'):
            if l.startswith('ROW '): r = json.loads(l[4:]); J[r['joint'], r['along']] = r
        json.dump(list(J.values()), open('joints.json', 'w'), indent=0)
    J = {(r['joint'], r['along']): r for r in json.load(open('joints.json'))}; o = ['| Joint | Highway, tiles | Track | Signals inside | Pairs at once | Both highway tracks at once | Trains a minute | most going on along the highway |', '|---|---|---|---|---|---|---|---|']
    names = ['T, every turn', 'T, near turns', 'T, far turns', 'T, in near, out far', 'T, far turns under the near track', 'cross, every turn', 'cross, every turn and over', 'cross, near turns', 'cross, near and over', 'cross, over only', '4 apart, every turn', '8 apart, every turn', '12 apart, every turn', '16 apart, every turn', '24 apart, every turn', '22 apart, every turn and over']
    for n in names:
        r = J.get((n, 1.0)); q = J.get((n, 4.0))
        if r: o.append(f"| {n.replace('cross', 'in line')} | {r['wide']:.0f} | {r['track']} | {r['signals']} | {r['together']} of {r['pairs']} | {'yes' if r['both_lanes'] else '**no**'} | {r['a_minute']} ({r['sd']}) | {str(q['a_minute']) + ' (' + str(q['sd']) + ')' if q else ''} |")
    return '\n'.join(o)
def long():
    F = json.load(open('final.json'))
    o = ['| Long runs | Trains | Minutes | Longest trip, s | Stood still for good |', '|---|---|---|---|---|']
    for l in open('long.jsonl'):
        r = json.loads(l)
        if r.get('every') == 1 and r['minutes'] == 30 and r['design'] in F: continue       # these are in the first table
        if 'every' not in r and r['design'][0] in 'Re': continue                          # older forms of these layouts
        o.append(f"| `{r['design']}` ({r['scene']}) | {r['trains']} | {r['minutes']:g} | {r['longest']} | {r['stuck'] if not r['stuck'] else '**' + str(r['stuck']) + '**'} |")
    return '\n'.join(o)
def lab():
    D = collections.defaultdict(dict)
    for l in open('lab.jsonl'): r = json.loads(l); D[r['design'], r['trains']][r['seed']] = r
    return D
def raised():
    D = lab(); o = ['| Network | Trains | Flat | Lifted | Track, flat and lifted |', '|---|---|---|---|---|']
    for n, t in (('b24s1 c2', 18), ('P24 p200 o100', 18), ('b48s1 c2', 38)):
        a, b = D[n, t], D[n + ' up', t]; ks = sorted(set(a) & set(b)); m = lambda q: st.mean(q[k]['trips'] for k in ks); o.append(f"| `{n}` | {t} | {m(a):.1f} | {m(b):.1f} | {a[ks[0]]['cost']['track']}, {b[ks[0]]['cost']['track']} |")
    return '\n'.join(o)
if __name__ == '__main__':
    s = open('README.md').read(); T = dict(table=subprocess.run([sys.executable, 'table.py'], capture_output=True, text=True).stdout.strip(), joints=joints(), long=long(), raised=raised())
    for k, v in T.items(): s = re.sub(f'<!--{k}-->.*?(?=\\n\\n)', lambda m: f'<!--{k}-->\n{v}', s, count=1, flags=re.S)
    open('README.md', 'w').write(s)
