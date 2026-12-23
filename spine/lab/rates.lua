-- ARGS ITEM...: what each was made and used at on Nauvis, per minute, over the last ten minutes, hour and ten hours. A rate that falls from right to left is what to look into.
local st = game.forces.player.get_item_production_statistics("nauvis")
local fluids = game.forces.player.get_fluid_production_statistics("nauvis")
local P = defines.flow_precision_index
for _, item in ipairs(ARGS.words) do
  local s = prototypes.item[item] and st or fluids
  local o = {}
  for _, cat in ipairs{"input", "output"} do
    for _, p in ipairs{P.ten_minutes, P.one_hour, P.ten_hours} do o[#o + 1] = string.format("%8.1f", s.get_flow_count{name = item, category = cat, precision_index = p}) end
  end
  rcon.print(string.format("%-24s made %s %s %s   used %s %s %s", item, table.unpack(o)))
end
