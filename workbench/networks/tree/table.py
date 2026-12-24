"""The table of README.md from results.json and results/long.json: python3.12 table.py"""
import json, statistics as st, collections
def rows(f): g = collections.defaultdict(list); [g[r['design'], r['trains']].append(r) for r in json.load(open(f))]; return g
def label(d): sc, _, h = d.partition(' '); return sc, h
def table():
    F, G = rows('results.json'), rows('results/long.json'); out = ['| Scene | Tree | Trips a minute (sd) | Tiles of track | Signals | Trips per 1000 tiles | Seconds a trip | Trains | Spare | 30 min: standing still, best number / too many trains |', '|---|---|---|---|---|---|---|---|---|---|']
    order = lambda k: (['even', 'roug', 'bloc'].index(k[0][:4]), k[0].split()[0].replace('even6', 'even06'), F[k][0]['cost']['track'])
    for k in sorted(F, key=order):
        q = F[k]; m = lambda n: st.mean(r[n] for r in q); c = q[0]['cost']; sc, h = label(k[0]); L = sorted((t, r[0]) for (d, t), r in G.items() if d == k[0])
        L = [(t, r) for t, r in L]
        out.append(f"| {sc} | {NAMES.get(k[0], h) or 'planned'} | {m('trips'):.1f} ({st.stdev(r['trips'] for r in q):.1f}) | {c['track']} | {c['signals']} | {m('per1000'):.1f} | {m('secs'):.1f} | {k[1]} | {q[0].get('spare', '')} | {' / '.join(str(r['stuck']) + ' of ' + str(t) for t, r in L)} |")
    return '\n'.join(out)
NAMES = {'even6 h6': 'one track, no zone (`h6`)', 'even12 h12': 'two clusters on one track, a zone between (`h12`)', 'even12 h12 off': 'the same on two tracks, branches 6 apart (`h12 off`)', 'even24 h24': 'an H of four clusters on one track (`h24`)',
         'even24 line24': 'a spine with six clusters (`line24`)', 'even24 h24 off': 'the H on two tracks, branches 6 apart (`h24 off`)', 'even48 h48': 'an H of eight clusters, two tracks in the middle (`h48`)',
         'even48 h48 fat, two lane changes': 'the same, four tracks in the bar (`h48 fat, two lane changes`)', 'even48 h48 wide': 'the same, four tracks in bar and legs (`h48 wide`)', 'even96 h96': 'four of `h24` on an H with four tracks (`h96`)',
         'rough48s1 2f': 'planned, four tracks upright', 'rough48s2 2f': 'planned, four tracks upright', 'blocks48s1': 'planned, four tracks upright', 'blocks48s2': 'planned, four tracks upright'}
if __name__ == '__main__':
    t = table(); print(t); s = open('README.md').read(); a, b = s.index('<!--table-->'), s.index('<!--end-->'); open('README.md', 'w').write(s[:a] + '<!--table-->\n' + t + '\n' + s[b:])
