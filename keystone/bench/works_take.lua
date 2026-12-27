-- the bench only, once a game minute: what is in the works' chests, what has been made and used; then takes from the chests and
-- fills the red chest. ARGS: X,Y W TAKE RED  -- TAKE: none | rate (the stated rate of a minute) | all;  RED: circuits put into the red chest
local s, F = game.surfaces.nauvis, game.forces.player
local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
local W, take, red = tonumber(ARGS.words[2]), ARGS.words[3], tonumber(ARGS.words[4])
local goods = {{"roboport", 1.5}, {"big-electric-pole", 3}, {"land-mine", 40}, {"fast-transport-belt", 20}, {"transport-belt", 120}, {"underground-belt", 10}, {"splitter", 5},
  {"inserter", 30}, {"fast-inserter", 15}, {"assembling-machine-2", 4}, {"electric-mining-drill", 5}, {"steel-furnace", 6}, {"chemical-plant", 1}, {"pipe", 60},
  {"medium-electric-pole", 10}, {"gun-turret", 1}, {"piercing-rounds-magazine", 5}}
local chests = s.find_entities_filtered{area = {{x, y + 34}, {x + W, y + 37}}, name = "passive-provider-chest"}
local ps = F.get_item_production_statistics(s)
local out = {}
for i, g in ipairs(goods) do
  local n = 0 for _, c in pairs(chests) do n = n + c.get_item_count(g[1]) end
  local gone = 0
  local want = take == "all" and n or take == "rate" and math.floor(g[2]) + ((g[2] % 1 > 0 and math.floor(game.tick / 3600) % 2 == 0) and 1 or 0) or 0
  for _, c in pairs(chests) do if want > gone then local have = c.get_item_count(g[1])
    if have > 0 then gone = gone + c.remove_item{name = g[1], count = math.min(have, want - gone)} end end end
  out[#out + 1] = string.format("%s=%d/%d/%d", g[1], n, gone, want)
end
local used = {}
for _, i in ipairs({"iron-plate", "electronic-circuit", "steel-plate", "copper-plate", "advanced-circuit", "stone-brick", "coal", "sulfur"}) do used[#used + 1] = i .. "=" .. ps.get_output_count(i) end
for _, i in ipairs({"iron-gear-wheel", "iron-stick", "copper-cable"}) do used[#used + 1] = "made:" .. i .. "=" .. ps.get_input_count(i) end
used[#used + 1] = "water=" .. math.floor(F.get_fluid_production_statistics(s).get_output_count("water"))
local c = s.find_entities_filtered{position = {x - 5.5, y + 15.5}, name = "steel-chest"}[1]
local left = c.get_item_count("advanced-circuit")
if red < 0 and left < 3000 then c.insert{name = "advanced-circuit", count = 3000 - left} end
if red >= 0 then if left > red then c.remove_item{name = "advanced-circuit", count = left - red} elseif red > left then c.insert{name = "advanced-circuit", count = red - left} end end
local p = s.find_entities_filtered{area = {{x, y + 27}, {x + 20, y + 37}}, type = "electric-pole"}[1]
local mw = 0
if p then local st = p.electric_network_statistics
  for nm in pairs(st.input_counts) do mw = mw + st.get_flow_count{name = nm, category = "input", precision_index = defines.flow_precision_index.one_minute, count = false} end end
rcon.print(string.format("tick=%d MW=%.2f %s | %s", game.tick, mw * 60 / 1e6, table.concat(out, " "), table.concat(used, " ")))
