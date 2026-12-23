"""The same question at a drive-through stop, which this network has none of: W stops, is cleared to go, and is held by a
closed signal `ahead` tiles past the stop. Z waits behind, on the same line, and wants the same stop."""
import game
SIG = '{type="virtual",name="signal-X",quality="normal"}'
game.clear(); A = (2, 12, 24, 40)
for a in A:
    print(a, game.lua(f'''local s=game.create_surface("through#{a}",{{width=1000,height=200}}); s.generate_with_lab_tiles=true; s.request_to_generate_chunks({{0,0}},6); s.force_generate_chunk_requests()
local function put(t) t.force="player"; local e=s.create_entity(t); if not e then error("no "..t.name) end; return e end
for x=-119,119,2 do put{{name="straight-rail",position={{x,1}},direction=4}} end
local r=function(x) return s.find_entity("straight-rail",{{x,1}}) end; local function sig(x) local e=r(x).get_rail_end(defines.rail_direction.front); if e.location.direction~=4 then e=r(x).get_rail_end(defines.rail_direction.back) end; local l=e.out_signal_location; return put{{name="rail-signal",position=l.position,direction=l.direction}} end
sig(-31); local g=sig(-1+{a}); sig(81)
local st=put{{name="train-stop",position={{-1,3}},direction=4}}; st.backer_name="S"; st.trains_limit=1; local e=put{{name="train-stop",position={{115,3}},direction=4}}; e.backer_name="E"; e.trains_limit=1
local k=put{{name="constant-combinator",position={{g.position.x,g.position.y+4}}}}; k.get_or_create_control_behavior().get_section(1).set_slot(1,{{value={SIG},min=1}})
local c=g.get_or_create_control_behavior(); c.close_signal=true; c.circuit_condition={{first_signal={{type="virtual",name="signal-X"}},comparator=">",constant=0}}
k.get_wire_connector(defines.wire_connector_id.circuit_red,true).connect_to(g.get_wire_connector(defines.wire_connector_id.circuit_red,true),false)
local function train(x) local l=put{{name="locomotive",position={{x-4,1}},direction=4}}; put{{name="cargo-wagon",position={{x-11,1}},direction=4}}; l.insert{{name="nuclear-fuel",count=3}}; l.train.schedule={{current=1,records={{{{station="S",wait_conditions={{{{type="time",ticks=60,compare_type="and"}}}}}},{{station="E",wait_conditions={{{{type="time",ticks=600,compare_type="and"}}}}}}}}}}; return l.train end
train(-4).manual_mode=false; train(-60); rcon.print("built")'''))
game.play('15s'); game.lua('for _,s in pairs(game.surfaces) do if s.name:find("through") then for _,t in pairs(game.train_manager.get_trains{surface=s.name}) do if t.manual_mode then t.manual_mode=false end end end end rcon.print("ok")')
for t in ('30s', '10m'):
    game.play(t); print(game.lua('''local N={} for k,v in pairs(defines.train_state) do N[v]=k end; local o={}
for _,s in pairs(game.surfaces) do if s.name:find("through") then local ts=game.train_manager.get_trains{surface=s.name}; table.sort(ts,function(a,b) return a.id<b.id end); local e=s.find_entities_filtered{type="train-stop",position={-1,3},radius=1}[1]
 local w,z=ts[1],ts[2]; o[#o+1]=string.format("signal %s tiles past the stop: S counts %d; W %s, front at %.0f, tail at %.0f; Z %s, front at %.0f",s.name:match("%d+"),e.trains_count,N[w.state],w.carriages[1].position.x+3,w.carriages[2].position.x-3,N[z.state],z.carriages[1].position.x+3) end end rcon.print(table.concat(o,"\\n"))'''))
