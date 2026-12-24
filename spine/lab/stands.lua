-- every piece of ours on a surface by name, tile, turn and trade, for lab/missing.py
local s, t = game.surfaces[ARGS.words[1] or "nauvis"], {}
for _, e in pairs(s.find_entities_filtered{force = "player"}) do
  local g = e.name == "entity-ghost"
  local k = g and e.ghost_type or e.type
  if k ~= "spider-leg" and not k:find("robot") and k ~= "character" then
    local r = k == "assembling-machine" and e.get_recipe()
    t[#t + 1] = table.concat({g and "?" .. e.ghost_name or e.name, e.position.x, e.position.y, e.supports_direction and e.direction or 0,
      k == "underground-belt" and e.belt_to_ground_type or "-", r and r.name or "-"}, " ")
  end
end
rcon.print(table.concat(t, "\n"))
