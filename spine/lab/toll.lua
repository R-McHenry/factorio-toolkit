-- what a flight cost: asteroids shot by size and what the ship made and used. ARGS: surface
local s, f = game.surfaces[ARGS.words[1]], game.forces.player
local k = f.get_kill_count_statistics(s)
local by = {}
for n, c in pairs(k.input_counts) do local z = n:match("^(%a+)%-%a+%-asteroid$") if z then by[z] = (by[z] or 0) + c end end
rcon.print("shot " .. serpent.line(by))
local st = f.get_item_production_statistics(s)
local o = {}
for _, n in pairs{"firearm-magazine", "piercing-rounds-magazine", "rocket", "railgun-ammo", "iron-plate", "iron-ore", "ice", "carbon", "metallic-asteroid-chunk", "carbonic-asteroid-chunk", "oxide-asteroid-chunk"} do
  o[n] = "+" .. (st.input_counts[n] or 0) .. " -" .. (st.output_counts[n] or 0) end
rcon.print(serpent.line(o))
