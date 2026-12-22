-- bench only: what the spider and the silo's loads bring to Gleba at the start: made soil in the yumako tower's plots,
-- seeds, eggs, spoilage, carbon, rocket fuel
local s = game.surfaces.gleba
for _, t in pairs(s.find_entities_filtered{name = "agricultural-tower"}) do
  local x, y, n = math.floor(t.position.x), math.floor(t.position.y), 0
  if y < -280 then
    for i = -3, 3 do for j = -3, 3 do
      local set, ok = {}, n < 15
      for a = -1, 1 do for b = -1, 1 do
        local p = {x + 3 * i + a, y + 3 * j + b}
        ok = ok and s.get_tile(p[1], p[2]).name:find("yumako") ~= nil
        set[#set + 1] = {name = "artificial-yumako-soil", position = p}
      end end
      if ok then s.set_tiles(set) n = n + 1 end
    end end
    t.get_inventory(defines.inventory.agricultural_tower_input).insert{name = "yumako-seed", count = 30}
  else
    t.get_inventory(defines.inventory.agricultural_tower_input).insert{name = "jellynut-seed", count = 30}
  end
  rcon.print("tower " .. x .. "," .. y .. " plots made " .. n)
end
local function chest(x, y, items) local e = s.find_entities_filtered{position = {x + 0.5, y + 0.5}, type = "logistic-container"}[1] if e then for k, n in pairs(items) do e.insert{name = k, count = n} end else rcon.print("no chest at " .. x .. "," .. y) end end
chest(-56, -290, {carbon = 100}) chest(-54, -307, {["rocket-fuel"] = 50})
