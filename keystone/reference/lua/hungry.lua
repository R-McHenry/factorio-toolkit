-- reading: every machine of RECIPE on SURFACE: its status, what it holds, its fluids, and how full its power is. ARGS SURFACE RECIPE ...
local w = ARGS.words local st = {} for k, v in pairs(defines.entity_status) do st[v] = k end local want = {} for i = 2, #w do want[w[i]] = true end
for _, e in pairs(game.surfaces[w[1]].find_entities_filtered{force = "player", type = {"assembling-machine"}}) do local r = e.get_recipe() if r and want[r.name] then
  local o = {} for _, v in pairs(e.get_inventory(defines.inventory.crafter_input).get_contents()) do o[#o + 1] = v.name .. " " .. v.count end for k, v in pairs(e.get_fluid_contents()) do o[#o + 1] = k .. " " .. math.floor(v) end
  rcon.print(r.name .. " " .. math.floor(e.position.x) .. "," .. math.floor(e.position.y) .. " " .. st[e.status] .. " | " .. table.concat(o, ", ") .. " | power " .. math.floor(100 * e.energy / e.electric_buffer_size) .. "%") end end
