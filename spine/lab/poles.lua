-- the poles of a box, each with its network and what it is wired to: lab/poles.lua SURFACE X0,Y0,X1,Y1
local s = game.surfaces[ARGS.words[1]]
local x0, y0, x1, y1 = ARGS.words[2]:match("^(-?%d+),(-?%d+),(-?%d+),(-?%d+)$")
for _, e in pairs(s.find_entities_filtered{type = {"electric-pole", "entity-ghost"}, area = {{tonumber(x0), tonumber(y0)}, {tonumber(x1), tonumber(y1)}}}) do
  local ghost = e.type == "entity-ghost"
  if not ghost or e.ghost_type == "electric-pole" then
    local c = {}
    for _, k in pairs(e.get_wire_connector(defines.wire_connector_id.pole_copper, true).connections) do local o = k.target.owner c[#c + 1] = math.floor(o.position.x) .. "," .. math.floor(o.position.y) end
    rcon.print((ghost and "ghost " .. e.ghost_name or e.name) .. " " .. math.floor(e.position.x) .. "," .. math.floor(e.position.y) .. " net " .. (ghost and "-" or e.electric_network_id) .. " to " .. table.concat(c, " "))
  end
end
