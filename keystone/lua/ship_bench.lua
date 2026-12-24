-- the bench only: a ship drawn by keystone/ship stands at a planet. ARGS: make name=P from=PLANET | finish mw=N fuel=PERCENT to=STOP[,STOP...] ITEM=N ...
-- mw: a stated power source (stand-in for the fusion plant); fuel: how full its thrusters are kept (stand-in for the fluids)
local kv, F = ARGS.kv, game.forces.player
if ARGS.words[1] == "make" then
  for _, p in pairs(F.platforms) do p.destroy(1) end
  local p = F.create_space_platform{name = kv.name, planet = kv.from or "aquilo", starter_pack = "space-platform-starter-pack"} p.apply_starter_pack() rcon.print(p.surface.name) return end
local p for _, q in pairs(F.platforms) do p = q end local s = p.surface
local o = {}
if tonumber(kv.mw or 0) > 0 then local e = s.create_entity{name = "electric-energy-interface", position = {11, 12}, force = F} e.power_production = tonumber(kv.mw) * 1e6 / 60 e.electric_buffer_size = tonumber(kv.mw) * 1e6 e.energy = 0 e.power_usage = 0 o[#o + 1] = kv.mw .. " MW" end
if kv.fuel then local k = 0 for _, h in pairs(s.find_entities_filtered{name = "thruster"}) do for i, f in ipairs{"thruster-fuel", "thruster-oxidizer"} do
  local q = s.create_entity{name = "infinity-pipe", position = {h.position.x + (i == 1 and 2.5 or -2.5), h.position.y}, force = F} if q then k = k + 1 q.set_infinity_pipe_filter{name = f, percentage = tonumber(kv.fuel) / 100, mode = "exactly"} end end end o[#o + 1] = k .. " fuel pipes" end
for n, v in pairs(kv) do if prototypes.item[n] then local c = p.hub.insert{name = n, count = tonumber(v)} o[#o + 1] = n .. " " .. c .. (c < tonumber(v) and " ONLY" or "") end end
local g = {} for _, e in pairs(s.find_entities_filtered{type = "entity-ghost"}) do g[e.ghost_name] = (g[e.ghost_name] or 0) + 1 end
if kv.to then local r = {} for w in kv.to:gmatch("[^,]+") do r[#r + 1] = {station = w, wait_conditions = {{type = "time", compare_type = "and", ticks = 60 * tonumber(kv.wait or 120)}}} end p.schedule = {current = 1, records = r} p.paused = false end
rcon.print(table.concat(o, ", ") .. " | ghosts " .. serpent.line(g) .. " | weight " .. p.weight .. " free slots " .. p.hub.get_inventory(defines.inventory.hub_main).count_empty_stacks())
