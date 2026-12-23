-- rates.lua SURFACE ITEM...: made a minute over the last ten minutes, and used
local w = ARGS.words
local s = game.surfaces[w[1]]
local f = game.forces.player.get_item_production_statistics(s)
local t = {string.format("%.2f h", game.tick / 216000)}
for i = 2, #w do
  local g = function(c) return f.get_flow_count{name = w[i], category = c, precision_index = defines.flow_precision_index.ten_minutes} end
  t[#t + 1] = string.format("%s %.0f/%.0f (%d)", w[i], g("input"), g("output"), f.get_input_count(w[i]))
end
rcon.print(table.concat(t, ", "))
