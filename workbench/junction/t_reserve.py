"""Does a train let past the chain signal into a junction get every block up to the way out at that moment? One train
on each route, each on a surface of its own; ten looks a second at the signals still ahead of it inside the junction."""
import sys, math, collections
import game
from junctions import *
def test(nm, make):
    m = make(); R = routes(m); T = field(m).finish(); game.clear(); go = []; rows = []; names = sorted(R)
    for i, n in enumerate(names):
        s = f'res#{i}'; assert game.build(T, s) == 'ok'; go.append(game.put(s, [(R[n][0], n[1])]))
        rows.append(f'{{"{s}",' + ','.join('{%g,%g,%d}' % T.stand(j) for j in R[n] if j in T.signals) + '}')
    game.lua(' '.join(go) + 'rcon.print("ok")', 'go')
    seen = game.watch(f'''local N={{}} for k,v in pairs(defines.signal_state) do N[v]=k end; local o={{}}
for _,r in ipairs{{{','.join(rows)}}} do local s=game.surfaces[r[1]]; local t=game.train_manager.get_trains{{surface=s.name}}[1]; local p=(t.speed>=0 and t.carriages[1] or t.carriages[#t.carriages]).position; local l={{p.x..","..p.y}}
 for i=2,#r do for _,e in pairs(s.find_entities_filtered{{type={{"rail-signal","rail-chain-signal"}},position={{r[i][1],r[i][2]}},radius=0.1}}) do if e.direction==r[i][3] then l[#l+1]=N[e.signal_state] end end end
 o[#o+1]=table.concat(l,";") end return table.concat(o,"|")''', 10, 0.1)
    c = collections.Counter(); looks = 0; one = 0
    for _, o in seen:
        for n, l in zip(names, o.split('|')):
            p, *st = l.split(';'); x, y = map(float, p.split(',')); js = R[n]; sig = [i for i, j in enumerate(js) if j in T.signals]; assert len(st) == len(sig)
            at = min(range(len(js)), key=lambda i: math.hypot(js[i][0] - x, js[i][1] - y))
            if 0 < at < len(js) - 2 and max(abs(x - 1), abs(y - 1)) < max(abs(js[0][0] - 1), abs(js[0][1] - 1)):
                ahead = [st[k] for k, i in enumerate(sig) if i > at + 2]; looks += 1; one += len(ahead) > 1; c.update(ahead)
    print(f'{nm}: {len(names)} trains, {looks} looks at a train inside ({one} with two or more signals still ahead); signals ahead of it: {dict(c)}')
if __name__ == '__main__':
    L = layouts()
    for nm in ('T signalled', '54 wide signalled'): test(nm, L[nm])
