"""What lies on the belts, and how fast it grows: a road still filling, or a leak?"""
from t_game import *
LUA='''local s=game.surfaces.lab; local T={} for _,b in pairs(s.find_entities_filtered{type={"transport-belt","underground-belt","splitter"}}) do for i=1,b.get_max_transport_line_index() do for _,q in pairs(b.get_transport_line(i).get_contents()) do T[q.name]=(T[q.name] or 0)+q.count end end end
local o={game.tick} for k,v in pairs(T) do o[#o+1]=k.."|"..v end rcon.print(table.concat(o,"\\n"))'''
def st(): L = lua(LUA).split('\n'); return int(L[0]), {a: int(b) for a, b in (l.split('|') for l in L[1:] if '|' in l)}
a = st(); look(); play('5m'); look(); b = st(); dt = (b[0] - a[0]) / 3600
for k in sorted(b[1], key=lambda k: -abs(b[1][k] - a[1].get(k, 0)))[:12]: print(f'{k:32s} {a[1].get(k, 0):6d} -> {b[1][k]:6d}   {(b[1][k] - a[1].get(k, 0)) / dt:+.1f} a minute')
