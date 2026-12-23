"""Where may a signal stand? The rule the algorithm uses against the game's own answer (placing by hand), on bare track:
each place alone, then each pair of places near each other."""
import collections, itertools
import game
from junctions import *
from signals import END, back, axis
def test(nm, m):
    T = field(m).finish(); Y = yard(m); T.signals, T.stops = {}, []; s = nm + '#places'; assert game.build(T, s) == 'ok'
    ok = {}
    for j in sorted({axis(j) for j in Y.used} - Y.fixed):
        i, = [i for i in (j, back(j)) if i in Y.used]; free = {w[i] for w in Y.places.get(j, ())}
        for o in (END[i[2]]['out'], END[back(i)[2]]['in'], END[i[2]]['aout'], END[back(i)[2]]['ain']):
            if o: p = (i[0] + o[0], i[1] + o[1], o[2]); ok[p] = (i, p in free, Y.crowd({i: p}, Y.held))
    P = list(ok); ask = [(p, None) for p in P] + [(p, q) for p, q in itertools.permutations([p for p in P if ok[p][1]], 2) if max(abs(p[0] - q[0]), abs(p[1] - q[1])) <= 4 and ok[p][0] != ok[q][0]]
    o = ''
    for k in range(0, len(ask), 1500):
        rows = ','.join('{%g,%g,%d%s}' % (*p, ',%g,%g,%d' % q if q else '') for p, q in ask[k:k+1500])
        o += game.lua(f'''local s=game.surfaces["{s}"]; local o={{}}; local C="rail-chain-signal"
for i,p in ipairs{{{rows}}} do local e; if p[4] then e=s.create_entity{{name=C,position={{p[4],p[5]}},direction=p[6],force="player"}} end
 o[i]=s.can_place_entity{{name=C,position={{p[1],p[2]}},direction=p[3],force="player",build_check_type=defines.build_check_type.manual}} and "1" or "0"; if e then e.destroy() end end rcon.print(table.concat(o))''')
    c = collections.Counter()
    for (p, q), x in zip(ask, o):
        i, free, port = ok[p]; x = 'game yes' if x == '1' else 'game no'
        if q: c['pair', 'rule no' if Y.crowd({i: p}, {ok[q][0]: q}) else 'rule yes', x] += 1
        else: c['alone', 'rule yes' if free else 'rule no (a port signal is too near)' if port else 'rule no', x] += 1
    print(nm, dict(sorted((' / '.join(k), v) for k, v in c.items()))); return c
if __name__ == '__main__':
    game.clear(); all_ = collections.Counter()
    for nm, m in (('T', cross2('NES')), ('4-way', cross2()), *((n, four(*a)) for n, a in LAYOUTS.items())): all_ += test(nm, m)
    print('rule and game differ on', sum(v for k, v in all_.items() if (k[1], k[2]) in (('rule yes', 'game no'), ('rule no', 'game yes'))), 'of', sum(all_.values()))
