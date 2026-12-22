-- the machines of a box: recipe, how far on, how many made, power, fluids, what they hold, frozen or not: lab/works.lua SURFACE [X0,Y0,X1,Y1]
local s, box = game.surfaces[ARGS.words[1]], nil
if ARGS.words[2] then local a, b, c, d = ARGS.words[2]:match("^(-?%d+),(-?%d+),(-?%d+),(-?%d+)$") box = {{tonumber(a), tonumber(b)}, {tonumber(c), tonumber(d)}} end
local name = {} for k, v in pairs(defines.entity_status) do name[v] = k end
for _, e in pairs(s.find_entities_filtered{type = {"assembling-machine", "furnace", "boiler", "generator", "mining-drill", "offshore-pump", "reactor", "lab", "rocket-silo"}, force = "player", area = box}) do
  local f, r = {}, nil
  for i = 1, e.fluids_count or 0 do local b = e.get_fluid(i) f[#f + 1] = b and b.name .. " " .. math.floor(b.amount) .. (b.temperature > 100 and "@" .. math.floor(b.temperature) or "") or "-" end
  if e.type == "assembling-machine" or e.type == "furnace" or e.type == "rocket-silo" then r = e.get_recipe() end
  rcon.print(e.name .. " " .. math.floor(e.position.x) .. "," .. math.floor(e.position.y) .. " " .. (r and r.name .. string.format(" %.2f", e.crafting_progress) .. " made " .. e.products_finished .. " " or "") .. (name[e.status] or "") .. (e.temperature and " " .. math.floor(e.temperature) .. "deg" or "") .. " | " .. table.concat(f, " ") .. (e.frozen and " FROZEN" or ""))
end
