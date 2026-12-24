import game
print(game.lua('''local o={} local r=prototypes.entity["construction-robot"]
local function g(p,k) local ok,v=pcall(function() local x=p[k] if type(x)=="function" then return x() end return x end) return ok and tostring(v) or "ERR" end
for _,k in pairs{"speed","max_energy","energy_per_tick","energy_per_move","min_to_charge","max_to_charge","speed_multiplier_when_out_of_energy","max_payload_size","draw_cargo"} do o[#o+1]=k.."="..g(r,k) end
o[#o+1]="speedq="..tostring(select(2,pcall(function() return r.get_max_energy() end)))
local p=prototypes.entity["roboport"]
for _,k in pairs{"charging_energy","charging_station_count","construction_radius","logistic_radius","robot_slots_count","material_slots_count","robot_limit","energy_usage","charging_distance","charging_threshold_distance","spawn_minimum","request_to_open_door_timeout","robots_shrink_when_entering_and_exiting"} do o[#o+1]="port."..k.."="..g(p,k) end
local l=p.logistic_parameters if l then for k,v in pairs(l) do if type(v)~="table" then o[#o+1]="lp."..k.."="..tostring(v) end end end
o[#o+1]="buf="..tostring(p.electric_energy_source_prototype and p.electric_energy_source_prototype.buffer_capacity)
local f=game.forces.player for _,k in pairs{"worker_robots_speed_modifier","worker_robots_storage_bonus","worker_robots_battery_modifier","max_successful_attempts_per_tick_per_construction_queue","max_failed_attempts_per_tick_per_construction_queue"} do o[#o+1]="force."..k.."="..tostring(f[k]) end
for i=1,8 do local t=prototypes.technology["worker-robots-speed-"..i] if t then for _,e in pairs(t.effects) do o[#o+1]=t.name..":"..e.type.."="..tostring(e.modifier) end end end
for i=1,4 do local t=prototypes.technology["worker-robots-storage-"..i] if t then for _,e in pairs(t.effects) do o[#o+1]=t.name..":"..e.type.."="..tostring(e.modifier) end end end
rcon.print(table.concat(o,"\\n"))'''))
