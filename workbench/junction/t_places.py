"""Where may a signal stand? The rule the algorithm uses against the game's own answer (placing by hand), on bare track:
each place alone, then each pair of places near each other."""
import collections, itertools, math, sys
import game
from junctions import *
from signals import END, back, axis
def test(nm, m):
    T = (field4 if any(P.kind == 'quad' for P in m.ports.values()) else field)(m).finish(); Y = yard(m); T.signals, T.stops = {}, []; s = nm + '#places'; assert game.build(T, s) == 'ok'
    ok = {}
    for j in sorted({axis(j) for j in Y.used} - Y.fixed):
        i, = [i for i in (j, back(j)) if i in Y.used]; free = {w[i] for w in Y.places.get(j, ())}
        for o in (END[i[2]]['out'], END[back(i)[2]]['in'], END[i[2]]['aout'], END[back(i)[2]]['ain']):
            if o: p = (i[0] + o[0], i[1] + o[1], o[2], len(i) - 3); ok[p] = (i, p[:3] in free, Y.crowd({i: p[:3]}, Y.held))
    P = list(ok); ask = [(p, None) for p in P] + [(p, q) for p, q in itertools.permutations([p for p in P if ok[p][1]], 2) if max(abs(p[0] - q[0]), abs(p[1] - q[1])) <= 4 and ok[p][0] != ok[q][0]]
    o = ''
    for k in range(0, len(ask), 1500):
        rows = ','.join('{%g,%g,%d,%d%s}' % (*p, ',%g,%g,%d,%d' % q if q else '') for p, q in ask[k:k+1500])
        o += game.lua(f'''local s=game.surfaces["{s}"]; local o={{}}; local C="rail-chain-signal"; local I=game.create_inventory(1); I[1].set_stack("blueprint"); local L=defines.rail_layer
local function hand(x,y,d,up) if up==0 then return s.can_place_entity{{name=C,position={{x,y}},direction=d,force="player",build_check_type=defines.build_check_type.manual}} end
 I[1].set_blueprint_entities{{{{entity_number=1,name=C,position={{0.5,0.5}},direction=d,rail_layer="elevated"}}}}; local g=I[1].build_blueprint{{surface=s,force="player",position={{x,y}},build_mode=defines.build_mode.normal}}
 if not g[1] then return false end local _,e=g[1].revive(); if not e then if g[1].valid then g[1].destroy() end return false end local yes=e.position.x==x and e.position.y==y and e.direction==d; e.destroy(); return yes end
for i,p in ipairs{{{rows}}} do local e; if p[5] then e=s.create_entity{{name=C,position={{p[5],p[6]}},direction=p[7],rail_layer=p[8]==1 and L.elevated or L.ground,force="player"}} end
 o[i]=hand(p[1],p[2],p[3],p[4]) and "1" or "0"; if e then e.destroy() end end I.destroy() rcon.print(table.concat(o))''')
    c = collections.Counter()
    for (p, q), x in zip(ask, o):
        i, free, port = ok[p]; x = 'game yes' if x == '1' else 'game no'
        if q and x == 'game no' and not Y.crowd({i: p[:3]}, {ok[q][0]: q[:3]}) and '-v' in sys.argv: print('  game refuses', p, i, 'after', q, ok[q][0], f'{math.dist(p[:2], q[:2]):.2f}', [k[0] for k in Y.rails(i)], [k[0] for k in Y.rails(ok[q][0])], 'shared', len(Y.rails(i) & Y.rails(ok[q][0])))
        if q: c['pair', 'rule no' if Y.crowd({i: p[:3]}, {ok[q][0]: q[:3]}) else 'rule yes', x] += 1
        else: c['alone', 'rule yes' if free else 'rule no (a port signal is too near)' if port else 'rule no', x] += 1
    print(nm, dict(sorted((' / '.join(k), v) for k, v in c.items()))); return c
if __name__ == '__main__':
    game.clear(); game.lua('game.forces.player.research_all_technologies() rcon.print("ok")'); all_ = collections.Counter()
    for nm, m in (('T', cross2('NES')), ('4-way', cross2()), *((n, four(*a)) for n, a in LAYOUTS.items()), *((n, fourfour(*a)) for n, a in LAYOUTS4.items()), *((n, laid(*a)) for n, a in RAISED.items())):
        if sys.argv[1:] and not any(a in nm for a in sys.argv[1:]): continue
        all_ += test(nm, m)
    print('rule and game differ on', sum(v for k, v in all_.items() if (k[1], k[2]) in (('rule yes', 'game no'), ('rule no', 'game yes'))), 'of', sum(all_.values()))
