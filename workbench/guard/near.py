"""Put a state of the model on the track with real station names (A, B) and exactly the model's bookings."""
import game, wire
V = {0: (0, 1), 4: (-1, 0), 8: (0, -1), 12: (1, 0)}
def killers(R):
    """[(state, the train whose next move makes it dead)], one row for each such move, in a fixed order."""
    return sorted({(s, t) for s, ev in R.S.items() if s not in R.dead for t, k, n in ev if n in R.dead}, key=str)
def put(T, G, name, state, first, arm, seed, apart=False):
    """arm: 'none'; 'guard' (every station wired), 'half' (the B stations only): wired (`arm_wire`) before the trains on
    their way are let go; 'late': wired just after every train has its booking. A train the model has standing at a
    station is let go at once, in every arm, so that it has arrived there before anything is wired. The train `first` is let go first, all in one tick.
    `apart`: every station has its own name, so a train can want only the one it was given; it stays when it gets there."""
    game.build(T, name)
    if apart: game.lua(wire.HELP + f'local s=game.surfaces["{name}"]; ' + ' '.join(f'at(s,"train-stop",{s.pos[0]:g},{s.pos[1]:g}).backer_name="{n}";' for n, s in T.stops) + ' rcon.print("ok")')
    order = [first] + [t for t in state if t != first]; rows = []
    for t in order:
        x, y, h = game.rest(G, t); rows.append('{%g,%g,%d,%d,%d,"%s",%d}' % (x, y, *V[h], h, G.names[t[1]] if apart else G.stops[t[1]].name, t[0] == 's'))
    game.lua(wire.HELP + f'''local s=game.surfaces["{name}"]; local rnd=game.create_random_generator({seed*99991+7})
for i,p in ipairs{{{','.join(rows)}}} do local l={{}}
 for k,n in ipairs{{"locomotive","cargo-wagon","locomotive"}} do local o=4+7*(k-1); l[k]=s.create_entity{{name=n,position={{p[1]+o*p[3],p[2]+o*p[4]}},direction=k==3 and (p[5]+8)%16 or p[5],force="player"}} end
 for _,k in pairs{{1,3}} do l[k].insert{{name="nuclear-fuel",count=3}} end; local t=l[1].train; if #t.carriages~=3 then error("cars") end
 local w=function() return {{{{type="time",ticks=rnd(60,400),compare_type="and"}}}} end
 if {str(apart).lower()} then t.schedule={{current=1,records={{{{station=p[6],wait_conditions={{{{type="time",ticks=9999999,compare_type="and"}}}}}}}}}} else
 t.schedule={{current=p[6]=="A" and 1 or 2,records={{{{station="A",wait_conditions=w()}},{{station="B",wait_conditions=w()}}}}}} end; if p[7]==1 then t.manual_mode=false end end rcon.print("ok")''')
    return order
def arm_wire(T, name, arm):
    if arm in ('guard', 'half'): wire.booking(T, name, 'AB' if arm == 'guard' else 'B')
def release(T, name, order, arm):
    """Let the trains go. Unguarded, each is made to book the model's stop: for that instant the others are at limit 0."""
    stops = ','.join('{%g,%g}' % s.pos for _, s in T.stops); want = ','.join(str(0 if t[0] == 's' else t[1] + 1) for t in order); force = arm in ('none', 'late')
    r = game.lua(wire.HELP + f'''local s=game.surfaces["{name}"]; local st={{}}; for i,p in ipairs{{{stops}}} do st[i]=at(s,"train-stop",p[1],p[2]) end
local ts=game.train_manager.get_trains{{surface=s.name}}; table.sort(ts,function(a,b) return a.id<b.id end); local o={{}}
for i,w in ipairs{{{want}}} do if w>0 then if {str(force).lower()} then for k,e in ipairs(st) do e.trains_limit=k==w and 1 or 0 end end
 ts[i].manual_mode=false; ts[i].recalculate_path(); o[#o+1]=ts[i].path_end_stop==st[w] and "1" or "0" end end
if {str(force).lower()} then for _,e in ipairs(st) do e.trains_limit=1 end end rcon.print(table.concat(o))''')
    if arm == 'late': wire.booking(T, name, 'AB')
    return r
def still(a, b):
    """Trains that stand where they stood at the earlier look."""
    return [n for n, (p, q) in enumerate(zip(a, b)) if p[2:] == q[2:]]
