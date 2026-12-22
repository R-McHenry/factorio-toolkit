-- which fluid each connection of a machine takes for a recipe (bench): ARGS MACHINE=RECIPE...; cells are from the machine's middle, machine facing north
local s = game.surfaces.aquilo or game.surfaces.nauvis
game.forces.player.research_all_technologies()
for m, r in pairs(ARGS.kv) do
  for q in r:gmatch("[^,]+") do
    local p = s.find_non_colliding_position(m, {-20, -18}, 60, 1)
    local e = s.create_entity{name = m, position = p, force = "player"}
    e.set_recipe(q)
    local o = {}
    for i = 1, e.fluids_count do
      local f, c = e.get_fluid_filter(i), e.get_fluid_box_pipe_connections(i)
      f = type(f) == "table" and (f.name and (f.name.name or f.name)) or f
      o[#o + 1] = tostring(f) .. "@" .. (c[1] and (c[1].target_position.x - e.position.x) .. "," .. (c[1].target_position.y - e.position.y) or "?")
    end
    rcon.print(q .. ": " .. table.concat(o, "  "))
    e.destroy()
  end
end
