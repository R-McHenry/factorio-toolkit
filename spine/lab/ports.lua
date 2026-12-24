-- the networks of ports and what each holds: lab/ports.lua SURFACE [ITEM]
local s, f = game.surfaces[ARGS.words[1] or "nauvis"], game.forces.player
for i, n in pairs(f.logistic_networks[s.name] or {}) do
  local c = {}
  for _, x in pairs(n.cells) do local o = x.owner c[#c + 1] = o.name:sub(1, 6) .. math.floor(o.position.x) .. "," .. math.floor(o.position.y) end
  rcon.print("net " .. i .. ": builders " .. n.available_construction_robots .. "/" .. n.all_construction_robots .. " carriers " .. n.available_logistic_robots .. "/" .. n.all_logistic_robots
    .. (ARGS.words[2] and (" " .. ARGS.words[2] .. " " .. n.get_item_count(ARGS.words[2])) or "") .. " at " .. table.concat(c, " "))
end
