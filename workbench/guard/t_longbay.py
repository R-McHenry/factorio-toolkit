"""Does the game's own limit keep a long bay booked? W leaves the dead end A and is held by a red signal at the mouth of its
bay, `d` tiles from the stop; `mid`: another signal pair half way, so that the bay is two blocks. Then Z, in the block beyond,
wants A, whose limit is 1. If Z books A the two stand face to face for good. Run with a game: see README.md."""
import game
game.clear(); CASES = [(d, m) for d in (28, 60, 120, 170, 260) for m in (0, 1)]; END = 400
for d, m in CASES:
    r = game.lua(f'''local s=game.create_surface("bay{d}m{m}#1",{{width=1400,height=200}}); s.generate_with_lab_tiles=true; s.request_to_generate_chunks({{200,0}},9); s.force_generate_chunk_requests()
local function put(t) t.force="player"; local e=s.create_entity(t); if not e then error("no "..t.name) end; return e end
for x=1,{END}-1,2 do put{{name="straight-rail",position={{x,1}},direction=4}} end
local function pair(x) local e=s.find_entity("straight-rail",{{x-1,1}}).get_rail_end(defines.rail_direction.front); if e.location.direction~=4 then e=s.find_entity("straight-rail",{{x-1,1}}).get_rail_end(defines.rail_direction.back) end
 local a,b=e.out_signal_location,e.in_signal_location; put{{name="rail-signal",position=a.position,direction=a.direction}}; put{{name="rail-signal",position=b.position,direction=b.direction}} end
pair({d}); if {m}==1 then pair({d // 4 * 2}) end
local A=put{{name="train-stop",position={{1,-1}},direction=12}}; A.backer_name="A"; A.trains_limit=1
local E=put{{name="train-stop",position={{{END}-1,3}},direction=4}}; E.backer_name="E"; E.trains_limit=2
local function train(x,v,d,at) local l={{}}; for k,n in ipairs{{"locomotive","cargo-wagon","locomotive"}} do l[k]=put{{name=n,position={{x+v*(4+7*(k-1)),1}},direction=k==3 and (d+8)%16 or d}} end
 for _,k in pairs{{1,3}} do l[k].insert{{name="nuclear-fuel",count=3}} end; local t=l[1].train; local w={{{{type="time",ticks=60,compare_type="and"}}}}
 t.schedule={{current=at,records={{{{station="A",wait_conditions=w}},{{station="E",wait_conditions=w}}}}}}; return t end
train(0,1,12,1).manual_mode=false; train({END},-1,4,2); rcon.print("built")''')
    assert r.endswith('built'), r
LOOK = '''local N={} for k,v in pairs(defines.train_state) do N[v]=k end; local o={}
for _,s in pairs(game.surfaces) do if s.name:find("bay") then local ts=game.train_manager.get_trains{surface=s.name}; table.sort(ts,function(a,b) return a.id<b.id end); local A=s.find_entities_filtered{type="train-stop",position={1,-1},radius=1}[1]; local w,z=ts[1],ts[2]
 local x=0; for _,c in pairs(w.carriages) do x=math.max(x,c.position.x+3) end; local to=function(t) local e=t.path_end_stop; return N[t.state]..(e and " to "..e.backer_name or "") end
 o[#o+1]=string.format("%-10s A counts %d; W front %4.0f from the stop, %s; Z %s",s.name,A.trains_count,x,to(w),to(z)) end end rcon.print(table.concat(o,"\\n"))'''
game.play('40s'); print('W has left, Z stands still:'); print(game.lua(LOOK))
game.lua('for _,s in pairs(game.surfaces) do if s.name:find("bay") then for _,t in pairs(game.train_manager.get_trains{surface=s.name}) do if t.manual_mode then t.manual_mode=false end end end end rcon.print("ok")')
game.play('30s'); print('Z told to go to A, 30 s later:'); print(game.lua(LOOK))
