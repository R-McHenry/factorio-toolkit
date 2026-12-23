"""The guard's parts in the game: which signal is wired to which stop. Laid on a surface that `game` has built."""
import game
from kit import signal_at
RED, GREEN = 'defines.wire_connector_id.circuit_red', 'defines.wire_connector_id.circuit_green'
HELP = '''local function at(s,types,x,y) local e=s.find_entities_filtered{type=types,position={x,y},radius=0.6}[1]; if not e then error("nothing at "..x..","..y) end; return e end
local SIG={"rail-signal","rail-chain-signal"}
'''
def bay_signals(T):
    """{stop's module: (x, y) of the signal a train passes into its bay}."""
    out = {}
    for j, k in T.signals.items():
        m = next(T.owner[key] for key, p in T.pieces.items() if (j[0], j[1], (j[2] + 8) % 16) in (p.a, p.b))
        if any(n == m for n, _ in T.stops): out[m] = signal_at(j, T.signals)[:2]
    return out
def booking(T, name, sides='B'):
    """The guard: one wire a station. The signal at the mouth of the bay sends green = 1 while the bay is empty; the
    stop takes that number as its train limit."""
    S = bay_signals(T); rows = ','.join('{%g,%g,%g,%g}' % (*S[n], *s.pos) for n, s in T.stops if n[0] in sides)
    return game.lua(HELP + f'''local s=game.surfaces["{name}"]; local far=0; for _,p in ipairs{{{rows}}} do local g,t=at(s,SIG,p[1],p[2]),at(s,"train-stop",p[3],p[4])
local c=g.get_or_create_control_behavior(); c.read_signal=true; c.close_signal=false; c.green_signal={{type="virtual",name="signal-green"}}; c.red_signal={{type="virtual",name="signal-red"}}; c.orange_signal={{type="virtual",name="signal-yellow"}}
local d=t.get_or_create_control_behavior(); d.set_trains_limit=true; d.trains_limit_signal={{type="virtual",name="signal-green"}}; d.send_to_train=false
-- the wire runs along medium poles beside the bay: a player can place it, and it needs no power
local a,b=g.position,t.position; local D=math.sqrt((b.x-a.x)^2+(b.y-a.y)^2); local n=math.ceil(D/7.5); local prev=g.get_wire_connector({RED},true)
local function join(e) local q=e.get_wire_connector({RED},true); if not prev.can_wire_reach(q) then error("too far "..e.name.." "..e.position.x..","..e.position.y) end; if not prev.connect_to(q,false) then error("wire") end; prev=q end
for i=1,n-1 do local e=s.create_entity{{name="medium-electric-pole",position={{a.x+(b.x-a.x)*i/n,a.y+(b.y-a.y)*i/n}},force="player"}}; if not e then error("pole") end; e.get_wire_connector(defines.wire_connector_id.pole_copper,true).disconnect_all(); join(e) end
join(t) end rcon.print("ok")''')
def meter(T, name):
    """Instruments, not part of the guard: circuits that count, tick by tick, trains arriving (T) and any tick on which
    a stop counts two trains or more (V). Their wires are laid at any length, which a player could not do."""
    rows = ','.join('{%g,%g}' % s.pos for _, s in T.stops)
    sig = lambda c: '{type="virtual",name="signal-%s"}' % c
    return game.lua(HELP + f'''local s=game.surfaces["{name}"]; local ox,oy=-34,40; local G,R=defines.wire_connector_id,"virtual"
local function put(n,x,y) local e=s.create_entity{{name=n,position={{ox+x,oy+y}},direction=4,force="player"}}; if not e then error("no "..n) end; return e end
put("electric-energy-interface",0,0); put("substation",5,-3); put("substation",19,-3)
local function dec(x,y,conds,out) local e=put("decider-combinator",x,y); e.get_control_behavior().parameters={{conditions=conds,outputs=out}}; return e end
local function ari(x,y,a,op,k,o) local e=put("arithmetic-combinator",x,y); e.get_control_behavior().parameters={{first_signal=a,second_constant=k,operation=op,output_signal=o}}; return e end
local EACH={sig('each')}
local bus={{}}; local letters={{"K","L","M","N","O","P"}}; local cnt={{"A","B","C","D","E","F"}}
local here=dec(9,0,{{{{first_signal=EACH,comparator=">",constant=5}}}},{{{{signal=EACH,copy_count_from_input=false}}}})          -- each train standing at a stop -> 1
local was=ari(13,0,EACH,"*",-1,EACH)                                                                                       -- the same a tick ago, taken away
local new=dec(17,0,{{{{first_signal=EACH,comparator=">",constant=0}}}},{{{{signal={sig('T')},copy_count_from_input=false}}}})    -- newly there -> T
local sumT=ari(21,0,{sig('T')},"+",0,{sig('T')})
local V={{}}; for i,c in ipairs(cnt) do V[i]={{first_signal={{type="virtual",name="signal-"..c}},comparator=">",constant=1,compare_type="or"}} end
local two=dec(9,3,V,{{{{signal={sig('V')},copy_count_from_input=false}}}}); local sumV=ari(13,3,{sig('V')},"+",0,{sig('V')})
local function j(a,ca,b,cb) a.get_wire_connector(G[ca],true).connect_to(b.get_wire_connector(G[cb],true),false) end
j(here,"combinator_output_green",was,"combinator_input_green"); j(here,"combinator_output_green",new,"combinator_input_green"); j(was,"combinator_output_red",new,"combinator_input_red")
j(new,"combinator_output_green",sumT,"combinator_input_green"); j(sumT,"combinator_output_red",sumT,"combinator_input_red")
j(two,"combinator_output_green",sumV,"combinator_input_green"); j(sumV,"combinator_output_red",sumV,"combinator_input_red")
for i,p in ipairs{{{rows}}} do local t=at(s,"train-stop",p[1],p[2]); local d=t.get_or_create_control_behavior(); d.send_to_train=false
 d.read_stopped_train=true; d.stopped_train_signal={{type="virtual",name="signal-"..letters[i]}}; d.read_trains_count=true; d.trains_count_signal={{type="virtual",name="signal-"..cnt[i]}}
 for _,e in pairs{{here,two}} do j(t,"circuit_green",e,"combinator_input_green") end end
rcon.print("ok")''')
def snap():
    """{surface: (trips, ticks with two trains counted at one stop, all combinators powered, [(state, stop bound for, front x, y), ...])}"""
    o = game.lua('''local N={} for k,v in pairs(defines.train_state) do N[v]=k end; local o={}
for _,s in pairs(game.surfaces) do if s.name:find("#") then local T,V,P=0,0,1
 for _,e in pairs(s.find_entities_filtered{type={"arithmetic-combinator","decider-combinator"}}) do if e.status~=defines.entity_status.working then P=0 end
  local n=e.get_circuit_network(defines.wire_connector_id.combinator_output_red); if n and e.type=="arithmetic-combinator" then T=math.max(T,n.get_signal{type="virtual",name="signal-T"}); V=math.max(V,n.get_signal{type="virtual",name="signal-V"}) end end
 local ts=game.train_manager.get_trains{surface=s.name}; table.sort(ts,function(a,b) return a.id<b.id end); local r={}
 for _,t in ipairs(ts) do local c=t.carriages[1].position; r[#r+1]=string.format("%s,%.0f,%.1f,%.1f",N[t.state],t.path_end_stop and t.path_end_stop.position.x or 0,c.x,c.y) end
 o[#o+1]=s.name.."|"..T.."|"..V.."|"..P.."|"..table.concat(r,";") end end rcon.print(table.concat(o,"\\n"))''')
    d = {}
    for l in o.split('\n'):
        if '|' in l:
            n, t, v, p, r = l.split('|'); d[n] = (int(t), int(v), p == '1', [tuple([q.split(',')[0]] + [float(z) for z in q.split(',')[1:]]) for q in r.split(';') if q])
    return d
