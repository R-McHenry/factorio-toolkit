"""What the guard relies on, asked of the game: the slot a refused train keeps, what a stop still says of a train that
has been cleared to go, whether a signal closed by circuit holds a train in its bay, and how many ticks each takes."""
import nets, model, game, wire
G = model.Graph(nets.hybrid(3).finish()); T = G.T; game.clear()
def look(n):
    return game.lua(f'''local s=game.surfaces["{n}"]; local N={{}} for k,v in pairs(defines.train_state) do N[v]=k end; local S={{}} for k,v in pairs(defines.signal_state) do S[v]=k end
local st=s.find_entities_filtered{{type="train-stop"}}; table.sort(st,function(a,b) return a.backer_name..string.format("%05d",math.abs(a.position.x))<b.backer_name..string.format("%05d",math.abs(b.position.x)) end)
local o={{}}; for i,e in ipairs(st) do local n=e.get_circuit_network({wire.RED}); local g=e.get_circuit_network({wire.GREEN}); local v={{}}; for _,q in pairs{{n or false,g or false}} do for _,x in pairs(q and q.signals or {{}}) do v[#v+1]=x.signal.name:gsub("signal%-","").."="..x.count end end
 o[#o+1]=e.backer_name..":"..e.trains_count.."/"..(e.trains_limit>9 and "-" or e.trains_limit)..(#v>0 and "("..table.concat(v," ")..")" or "") end
for _,t in ipairs(game.train_manager.get_trains{{surface=s.name}}) do o[#o+1]=N[t.state]..">"..(t.path_end_stop and t.path_end_stop.backer_name or "?") end; rcon.print(game.tick.." "..table.concat(o,"  "))''')
# 1. A train that wants to leave A while every B is taken: does A still count it?
for n, g in (('full#plain', 0), ('full#guard', 1)):
    game.build(T, n, (0, 3, 4, 5), (999999, 999999))
    if g: wire.booking(T, n)
    game.lua(f'for _,t in pairs(game.train_manager.get_trains{{surface="{n}"}}) do local S=t.schedule; if S.records[S.current].station=="A" then for _,r in pairs(S.records) do r.wait_conditions={{{{type="time",ticks=60,compare_type="and"}}}} end; t.schedule=S; t.manual_mode=false end end rcon.print("ok")')
# 2. A train cleared to go but shut in its bay: signal closed by circuit from a constant; the stop reads the train's id
game.build(T, 'shut#1', (0,), (60, 60))
xy = {j: wire.signal_at(j, T.signals)[:2] for j in T.signals}
gate = next(xy[j] for j, k in T.signals.items() if k == 'rail' and T.owner[G.at[j][0][0]] == 'link' and j[2] == 12)
print('gate signal into the link from the A side at', gate)
game.lua(wire.HELP + f'''local s=game.surfaces["shut#1"]; local g=at(s,SIG,{gate[0]},{gate[1]}); local k=s.create_entity{{name="constant-combinator",position={{g.position.x,g.position.y-3}},force="player"}}
k.get_or_create_control_behavior().get_section(1).set_slot(1,{{value={{type="virtual",name="signal-X",quality="normal"}},min=1}})
local c=g.get_or_create_control_behavior(); c.read_signal=true; c.close_signal=true; c.circuit_condition={{first_signal={{type="virtual",name="signal-X"}},comparator=">",constant=0}}
k.get_wire_connector({wire.RED},true).connect_to(g.get_wire_connector({wire.RED},true),false)
local t=at(s,"train-stop",{T.stops[0][1].pos[0]},{T.stops[0][1].pos[1]}); local d=t.get_or_create_control_behavior(); d.read_stopped_train=true; d.stopped_train_signal={{type="virtual",name="signal-T"}}; d.read_trains_count=true; d.trains_count_signal={{type="virtual",name="signal-C"}}; d.send_to_train=false
local p=s.create_entity{{name="medium-electric-pole",position={{t.position.x-3,t.position.y}},force="player"}}; p.get_wire_connector({wire.GREEN},true).connect_to(t.get_wire_connector({wire.GREEN},true),false) rcon.print("ok")''')
SIGS = '''local s=game.surfaces["shut#1"]; local S={} for k,v in pairs(defines.signal_state) do S[v]=k end; local g=s.find_entities_filtered{name="rail-signal",position={%g,%g},radius=1}[1]; local n=g.get_circuit_network(defines.wire_connector_id.circuit_red); local v={}; for _,x in pairs(n.signals or {}) do v[#v+1]=x.signal.name.."="..x.count end rcon.print("   gate signal is "..S[g.signal_state].." and sends "..table.concat(v," "))''' % gate
for t in (2, 60, 200, 1800): game.play(t); print('all B taken, plain  ', look('full#plain')); print('all B taken, guarded', look('full#guard')); print('gate shut           ', look('shut#1')); print(game.lua(SIGS))
game.lua('local k=game.surfaces["shut#1"].find_entities_filtered{name="constant-combinator"}[1]; k.get_or_create_control_behavior().enabled=false rcon.print("ok")'); print('gate opened')
for t in (1, 1, 1, 1, 60): game.play(t); print(look('shut#1')); print(game.lua(SIGS))
