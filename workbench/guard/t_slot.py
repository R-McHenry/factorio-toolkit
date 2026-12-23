"""When does a station free the slot of a train that has been cleared to go but still stands in its bay?
W stands in A0, cleared for B, its way shut by a closed signal. Every other A is at limit 0. Z, at B1, wants an A.
If Z is given A0 while W is in it, the slot was free. Each row is one way W may have come to stand there."""
import subprocess, sys
import nets, model, game, wire
G = model.Graph(nets.hybrid(3).finish()); T = G.T
gate = next(wire.signal_at(j, T.signals)[:2] for j, k in T.signals.items() if k == 'rail' and T.owner[G.at[j][0][0]] == 'link' and j[2] == 12)
Ax, Bx = T.stops[0][1].pos, T.stops[4][1].pos
PRE = wire.HELP + '''local function stopat(s,p) return at(s,"train-stop",p[1],p[2]) end
local function inbay(s,p) for _,t in pairs(game.train_manager.get_trains{surface=s.name}) do local c=t.carriages[1].position; if math.abs(c.x-p[1])<6 and math.abs(c.y-p[2])<32 then return t end end end
'''
def shut(n):
    """Close the way from the A side onto the link, by circuit, for good."""
    return game.lua(PRE + f'''local s=game.surfaces["{n}"]; local g=at(s,SIG,{gate[0]},{gate[1]}); local k=s.create_entity{{name="constant-combinator",position={{g.position.x,g.position.y-3}},force="player"}}
k.get_or_create_control_behavior().get_section(1).set_slot(1,{{value={{type="virtual",name="signal-X",quality="normal"}},min=1}})
local c=g.get_or_create_control_behavior(); c.read_signal=false; c.close_signal=true; c.circuit_condition={{first_signal={{type="virtual",name="signal-X"}},comparator=">",constant=0}}
k.get_wire_connector({wire.RED},true).connect_to(g.get_wire_connector({wire.RED},true),false) rcon.print("ok")''')
def limits(n, L): return game.lua(PRE + f'local s=game.surfaces["{n}"]; ' + ' '.join(f'stopat(s,{{{s.pos[0]:g},{s.pos[1]:g}}}).trains_limit={l};' for (_, s), l in zip(T.stops, L)) + ' rcon.print("ok")')
def do(n, body): return game.lua(PRE + f'local s=game.surfaces["{n}"]; local A,B={{{Ax[0]:g},{Ax[1]:g}}},{{{Bx[0]:g},{Bx[1]:g}}}; local W,Z=inbay(s,A),inbay(s,B); {body} rcon.print("ok")')
def look(n):
    return game.lua(PRE + f'''local s=game.surfaces["{n}"]; local A,B={{{Ax[0]:g},{Ax[1]:g}}},{{{Bx[0]:g},{Bx[1]:g}}}; local N={{}} for k,v in pairs(defines.train_state) do N[v]=k end
local W,Z=inbay(s,A),inbay(s,B); local a=stopat(s,A); local tell=function(t) if not t then return "left its bay" end; local e=t.path_end_stop; return N[t.state]..(e and (e==a and " for A0" or " for "..e.backer_name) or "") end
rcon.print("A0 counts "..a.trains_count.." of "..a.trains_limit.."; W "..tell(W).."; Z "..tell(Z).."; "..((Z==nil or Z.path_end_stop==a) and "Z HAS BOOKED A0" or "Z refused"))''')
WAYS = {
 'W started at the stop': '',
 'W drove in by itself': '',
 'W switched to manual and back': 'W.manual_mode=true; W.manual_mode=false;',
 'W manual for 2 s, then back': 'W.manual_mode=true;',
 'W given its schedule again': 'local S=W.schedule; W.schedule=S; W.manual_mode=false;',
 'W sent by hand to B again': 'for i,r in pairs(W.schedule.records) do if r.station=="B" then W.go_to_station(i) end end;',
 'a rail on W\'s way taken up and relaid': 'local g=at(s,SIG,%g,%g); local r=s.find_entities_filtered{name="straight-rail",position={g.position.x-6,g.position.y+1.5},radius=1.5}[1]; local p,d=r.position,r.direction; r.destroy(); s.create_entity{name="straight-rail",position=p,direction=d,force="player"};' % gate,
 'stop A0 renamed and named back': 'local a=stopat(s,A); a.backer_name="X"; a.backer_name="A";',
 'stop A0 limit put to 0 and back to 1': 'local a=stopat(s,A); a.trains_limit=0; a.trains_limit=1;',
 'stop A0 taken up and built again': 'local a=stopat(s,A); local p,d=a.position,a.direction; a.destroy(); local b=s.create_entity{name="train-stop",position=p,direction=d,force="player"}; b.backer_name="A"; b.trains_limit=1;',
 'W placed in the bay already bound for B': 'PLACED'}
if __name__ == '__main__':
    game.clear(); names = {w: f'w{i}#1' for i, w in enumerate(WAYS)}
    for w, n in names.items():
        drove = w == 'W drove in by itself'; game.build(T, n, (3 if drove else 0, 4), (60, 60)); limits(n, (1, 0, 0, 0 if drove else 1, 1, 1)); shut(n); do(n, 'Z.manual_mode=true;')
        if WAYS[w] == 'PLACED':
            do(n, 'local L={}; for i,c in ipairs(W.carriages) do L[i]={c.name,c.position,c.direction} end; for _,c in pairs(W.carriages) do c.destroy() end; local l={}; for i,q in ipairs(L) do l[i]=s.create_entity{name=q[1],position={q[2].x,q[2].y-1},direction=q[3],force="player"} end; for _,i in pairs{1,3} do l[i].insert{name="nuclear-fuel",count=3} end; l[1].train.schedule={current=1,records={{station="B",wait_conditions={{type="time",ticks=60,compare_type="and"}}}}}; l[1].train.manual_mode=false;')
    game.play('20s')
    for w, n in names.items():
        if WAYS[w] and WAYS[w] != 'PLACED': do(n, WAYS[w])
    for v in (['save', 'slot'], ['load', 'slot']): subprocess.run([sys.executable, '-m', 'fk', 'sim', *v, '--folder', game.FOLDER], capture_output=True, text=True, timeout=120, check=True)
    game.play('2s'); do(names['W manual for 2 s, then back'], 'W.manual_mode=false;'); game.play('5s')
    for n in names.values(): do(n, 'Z.manual_mode=false;')
    game.play('10s'); first = {w: look(n) for w, n in names.items()}; game.play('30m')
    for w, n in names.items():
        a = look(n); print(f'{w:40} {first[w]}' + ('' if a == first[w] else f'\n{"   30 minutes on":40} {a}'))
