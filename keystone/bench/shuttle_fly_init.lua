-- the pad on Nauvis that calls down what the ship carries, and the schedule: Nauvis and Vulcanus, to and fro
local s=game.surfaces[ARGS.words[1]]
local nv=game.surfaces.nauvis local F=game.forces.player
local pad=nv.find_entities_filtered{name="cargo-landing-pad"}[1]
if not pad then local at=nv.find_non_colliding_position("cargo-landing-pad",{40,40},100,1) pad=nv.create_entity{name="cargo-landing-pad",position=at,force=F} end
local lp=pad.get_logistic_point(defines.logistic_member_index.logistic_container)
local sec=lp.get_section(1) or lp.add_section()
sec.set_slot(1,{value={type="item",name="calcite",quality="normal"},min=100000})
sec.set_slot(2,{value={type="item",name="metallurgic-science-pack",quality="normal"},min=100000})
sec.set_slot(3,{value={type="item",name="tungsten-carbide",quality="normal"},min=100000})
local p=s.platform
local wait=tonumber(ARGS.words[2] or "120")
p.schedule={current=1,records={{station="vulcanus",wait_conditions={{type="time",compare_type="and",ticks=60*60}}},{station="nauvis",wait_conditions={{type="time",compare_type="and",ticks=60*wait}}}}}
p.paused=false
rcon.print("flying; pad at "..pad.position.x..","..pad.position.y)
