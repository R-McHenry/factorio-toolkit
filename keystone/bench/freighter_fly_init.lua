-- the pad on Nauvis that calls down what the ship carries, and the schedule: Vulcanus and Nauvis, to and fro.
-- ARGS: surface [seconds at Nauvis]
local s=game.surfaces[ARGS.words[1]]
local nv=game.surfaces.nauvis local F=game.forces.player
local pad=nv.find_entities_filtered{name="cargo-landing-pad"}[1]
if not pad then local at=nv.find_non_colliding_position("cargo-landing-pad",{40,40},100,1) pad=nv.create_entity{name="cargo-landing-pad",position=at,force=F} end
local lp=pad.get_logistic_point(defines.logistic_member_index.logistic_container)
local sec=lp.get_section(1) or lp.add_section()
for i,n in ipairs{"calcite","metallurgic-science-pack","tungsten-carbide"} do sec.set_slot(i,{value={type="item",name=n,quality="normal"},min=100000}) end
local wait=tonumber(ARGS.words[2] or "120")
s.platform.schedule={current=1,records={{station="vulcanus",wait_conditions={{type="time",compare_type="and",ticks=3600}}},
  {station="nauvis",wait_conditions={{type="time",compare_type="and",ticks=60*wait}}}}}
s.platform.paused=false
rcon.print("flying")
