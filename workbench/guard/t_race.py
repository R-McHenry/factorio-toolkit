"""Circuits are a tick late. Three tries at catching the guard out."""
import time
import game, wire, rules, near
T, G = rules.G.T, rules.G; t0 = time.time(); game.clear(); PRE = wire.HELP
pos = lambda i: '%g,%g' % T.stops[i][1].pos
dwell = lambda n, D: game.lua(f'local ts=game.train_manager.get_trains{{surface="{n}"}}; table.sort(ts,function(a,b) return a.id<b.id end); for i,w in ipairs{{{",".join(map(str, D))}}} do local S=ts[i].schedule; for _,r in pairs(S.records) do r.wait_conditions={{{{type="time",ticks=w,compare_type="and"}}}} end; ts[i].schedule=S; ts[i].manual_mode=false end rcon.print("ok")')
AT = lambda pat: game.lua(f'''local o={{}} for _,s in pairs(game.surfaces) do if s.name:find("{pat}") then local e=s.find_entities_filtered{{type="train-stop",position={{{pos(3)}}},radius=1}}[1]; local k=0 for _,t in pairs(game.train_manager.get_trains{{surface=s.name}}) do if t.path_end_stop==e or t.station==e then k=k+1 end end; o[#o+1]=s.name.."="..k.."/"..e.trains_count.."/"..e.trains_limit end end rcon.print(table.concat(o," "))''')
# 0. Does the detector fire at all? B0 allowed two trains, the other B stations none.
game.build(T, 'ctl#0', (0, 1), (60, 60)); wire.meter(T, 'ctl#0'); game.lua(PRE + f'local s=game.surfaces["ctl#0"]; at(s,"train-stop",{pos(3)}).trains_limit=2; at(s,"train-stop",{pos(4)}).trains_limit=0; at(s,"train-stop",{pos(5)}).trains_limit=0 rcon.print("ok")')
# 1. Two trains, A0 and A1, are ready d ticks apart and only B0 is empty (B1 and B2 hold trains that stay).
D = range(-4, 5)
for d in D:
    n = f'same#{d}'; game.build(T, n, (0, 1, 4, 5), (60, 60)); wire.booking(T, n, 'AB'); wire.meter(T, n); dwell(n, (200, 200 + d, 999999, 999999))
# 2. A train is made to find its path again while the bay it has booked shows yellow (limit 0): does its own guard refuse it?
game.build(T, 'again#0', (0,), (60, 60)); wire.booking(T, 'again#0', 'AB')
# 3. Everybody keeps the same time: four or five trains with waits of 120 ticks, 0 to 3 ticks apart, for 15 minutes.
for i in range(8):
    n = f'step#{i}'; tr = rules.STARTS[4 + i % 2]; game.build(T, n, tr, (60, 60)); wire.booking(T, n, 'AB'); wire.meter(T, n); dwell(n, [120 + (i // 2) * k for k in range(len(tr))])
SEE = lambda: game.lua(PRE + f'''local s=game.surfaces["again#0"]; local t=game.train_manager.get_trains{{surface=s.name}}[1]; local N={{}} for k,v in pairs(defines.train_state) do N[v]=k end; local e=t.path_end_stop; rcon.print(N[t.state].." "..(e and e.backer_name.." limit "..e.trains_limit.." count "..e.trains_count or "-"))''')
hit = None
for q in range(200):
    game.play(10); x = SEE()
    if 'B limit 0' in x and 'arrive_station' not in x or hit is None and 'limit 0' in x: hit = x; break
r = game.lua('local t=game.train_manager.get_trains{surface="again#0"}[1]; rcon.print(tostring(t.recalculate_path(true)))'); after = [SEE()]
for q in range(3): game.play(1); after.append(SEE())
print('2. path found again while its bay shows yellow: before', hit, '| recalculated', r, '| then', after)

game.play('10s')
print('   10 s later', SEE())
S = wire.snap(); print('0. detector with two trains allowed: ticks seen', S['ctl#0'][1])
print('1. two trains ready d ticks apart for one bay: ticks with two trains counted at a stop', {d: S[f'same#{d}'][1] for d in D}, '| trains bound for B0 / counted / limit', AT('same'))
game.play('14m'); A = wire.snap(); game.play('1m'); B = wire.snap(); st = [f'step#{i}' for i in range(8)]
assert all(v[2] for v in B.values() if v[0] or v[1]), 'a meter has no power'; assert not any(z[0] == 'no_path' for v in B.values() for z in v[3])
print('3. in step: trips', [B[n][0] for n in st], '; ticks with two trains counted at a stop', sum(B[n][1] for n in st), '; locked', sum(len(near.still(A[n][3], B[n][3])) == len(B[n][3]) for n in st))
print(f'{time.time()-t0:.0f} s')
