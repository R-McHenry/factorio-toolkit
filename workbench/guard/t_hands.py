"""Running with interference: every `gap` seconds, in every copy, each train that has been cleared to go but still stands in its
bay is switched to manual and back, which costs it its slot. After `minutes` the hands stop and the copies run 5 more.
  python3.12 t_hands.py [trains] [copies] [minutes] [gap]"""
import sys, statistics as st, time
import nets, model, game, wire, rules, near
n, copies, mins, gap = (list(map(int, sys.argv[1:])) + [5, 12, 10, 10][len(sys.argv)-1:])
t0 = time.time(); T = rules.G.T; game.clear(); ARMS = ('none', 'guard')
for i in range(copies):
    with game.batch():
        for a in ARMS:
            game.build(T, f'{a}#{i}', rules.STARTS[n], (30, 300), i + 1); wire.meter(T, f'{a}#{i}')
            if a == 'guard': wire.booking(T, f'{a}#{i}', 'AB')
HAND = '''local o={} for _,s in pairs(game.surfaces) do if s.name:find("#") then local k=0 for _,t in pairs(game.train_manager.get_trains{surface=s.name}) do
 if t.state==defines.train_state.wait_signal and math.abs(t.carriages[1].position.y+5)>8 and math.abs(t.carriages[3].position.y+5)>8 then t.manual_mode=true; t.manual_mode=false; k=k+1 end end; o[#o+1]=s.name.."="..k end end rcon.print(table.concat(o," "))'''
hands = {a: 0 for a in ARMS}
for q in range(mins * 60 // gap):
    game.play(f'{gap}s')
    for x in game.lua(HAND).split(): k, v = x.split('='); hands[k.split('#')[0]] += int(v)
game.play('4m'); A = wire.snap(); game.play('1m'); B = wire.snap()
assert not any(z[0] == 'no_path' for S in (A, B) for v in S.values() for z in v[3]), 'no path'; assert all(v[2] for v in B.values())
print(f'{n} trains, {copies} copies of each arm, hands every {gap} s for {mins} minutes and then 5 without')
for a in ARMS:
    L = [i for i in range(copies) if len(near.still(A[f'{a}#{i}'][3], B[f'{a}#{i}'][3])) == n]; t = [B[f'{a}#{i}'][0] for i in range(copies)]
    print(f'  {a:6} locked up {len(L)} of {copies};  times a train was struck {hands[a]};  trips a copy {st.mean(t):.1f} ({min(t)} to {max(t)})')
    if L: print('         e.g.', B[f'{a}#{L[0]}'][3])
print(f'  {time.time()-t0:.0f} s')
