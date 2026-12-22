-- reads: what the grid makes and takes, by kind, over the last minute (kW)
local s = game.surfaces.nauvis
local pole = s.find_entities_filtered{type = "electric-pole", position = {-12, -4}, radius = 8}[1]
local st = pole.electric_network_statistics
for _, side in pairs{"input", "output"} do
  local l = {}
  for name in pairs(st[side .. "_counts"]) do
    l[#l + 1] = {name, st.get_flow_count{name = name, category = side, precision_index = defines.flow_precision_index.one_minute, count = false} * 60 / 1000}
  end
  table.sort(l, function(a, b) return a[2] > b[2] end)
  local o, t = {}, 0
  for i, r in ipairs(l) do t = t + r[2] if i <= 9 then o[#o + 1] = r[1] .. " " .. math.floor(r[2]) end end
  rcon.print((side == "input" and "taken " or "made ") .. math.floor(t) .. " kW: " .. table.concat(o, ", "))
end
