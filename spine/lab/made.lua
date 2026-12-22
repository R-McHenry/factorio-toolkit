-- what a platform has made and used. ARGS: surface
local s = game.surfaces[ARGS.words[1]]
local st = game.forces.player.get_item_production_statistics(s)
rcon.print(string.format("%.1f min ", game.tick / 3600) .. serpent.line(st.input_counts) .. "\nused " .. serpent.line(st.output_counts))
for _, c in pairs(s.find_entities_filtered{name = "asteroid-collector"}) do
  rcon.print("collector " .. c.position.x .. "," .. c.position.y .. " " .. serpent.line(c.get_output_inventory().get_contents()) .. " status " .. c.status)
end
