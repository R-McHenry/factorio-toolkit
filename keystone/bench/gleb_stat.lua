-- the bench only. ARGS: X,Y,N for each copy. One line a copy; the drain chests are emptied.
local s, F = game.planets.gleba.surface, game.forces.player
local sn = {} for k, v in pairs(defines.entity_status) do sn[v] = k end
local out = {"tick=" .. game.tick}
for _, w in ipairs(ARGS.words) do
  local X, Y, n = w:match("(-?%d+),(-?%d+),(%d+)") X, Y, n = tonumber(X), tonumber(Y), tonumber(n)
  local area = {{X - 8, Y - 1}, {X + 38 * n + 10, Y + 46}}
  local o = {}
  local function chest(y) local c = s.find_entities_filtered{name = "steel-chest", position = {X - 4.5, Y + y + 0.5}}[1] return c and c.get_inventory(defines.inventory.chest) end
  local p, packs, fresh = chest(18), 0, 0
  for i = 1, #p do local st = p[i] if st.valid_for_read then packs = packs + st.count fresh = fresh + st.count * (1 - st.spoil_percent) end end
  if p.get_bar() > #p then p.clear() end
  o[#o + 1] = "packs=" .. packs o[#o + 1] = "fresh=" .. (packs > 0 and math.floor(100 * fresh / packs) or 0)
  local seeds = chest(9) o[#o + 1] = "seeds=" .. seeds.get_item_count() if seeds.get_bar() > #seeds then seeds.clear() end
  local store, st = 0, {} for _, c in pairs(s.find_entities_filtered{name = "steel-chest", area = area}) do if c.position.y - Y > 14 and c.position.y - Y < 15 then store = store + c.get_item_count("spoilage") end end
  o[#o + 1] = "store=" .. store local kst = 0 for _, c in pairs(s.find_entities_filtered{name = "steel-chest", area = area}) do if c.position.y - Y > 37 and c.position.y - Y < 38 then kst = kst + c.get_item_count("spoilage") end end o[#o + 1] = "kstore=" .. kst
  local eggs, made, kills, mags, turrets = {}, {}, 0, 0, 0
  for _, e in pairs(s.find_entities_filtered{name = "biochamber", area = area}) do
    local k = e.get_recipe() and e.get_recipe().name or "?"
    st[k:sub(1, 5) .. ":" .. (sn[e.status] or "?")] = (st[k:sub(1, 5) .. ":" .. (sn[e.status] or "?")] or 0) + 1
    if k == "agricultural-science-pack" then o[#o + 1] = "crafted=" .. e.products_finished end
    if k == "pentapod-egg" then eggs[#eggs + 1] = e.get_item_count("pentapod-egg") made[#made + 1] = e.products_finished end
  end
  local belt, nut, rot = 0, 0, 0
  for _, e in pairs(s.find_entities_filtered{type = {"transport-belt", "underground-belt", "splitter"}, area = area}) do
    for i = 1, e.get_max_transport_line_index() do local line = e.get_transport_line(i)
      belt = belt + line.get_item_count("pentapod-egg")
      local y = math.floor(e.position.y) - Y
      if y == 10 or y == 11 then nut = nut + line.get_item_count("nutrients") rot = rot + line.get_item_count("spoilage") end
    end
  end
  for _, e in pairs(s.find_entities_filtered{name = "gun-turret", area = area}) do turrets = turrets + 1 kills = kills + e.kills mags = mags + e.get_item_count("piercing-rounds-magazine") end
  local hurt, mine = 0, 0 for _, e in pairs(s.find_entities_filtered{force = F, area = area}) do mine = mine + 1 if e.health and e.max_health and e.health < e.max_health then hurt = hurt + 1 end end
  o[#o + 1] = "eggs=" .. table.concat(eggs, "/") .. "+" .. belt o[#o + 1] = "bred=" .. table.concat(made, "/")
  o[#o + 1] = "loop=" .. nut .. "n/" .. rot .. "r" o[#o + 1] = "turrets=" .. turrets o[#o + 1] = "kills=" .. kills o[#o + 1] = "mags=" .. mags o[#o + 1] = "pieces=" .. mine o[#o + 1] = "hurt=" .. hurt
  o[#o + 1] = "enemies=" .. #s.find_entities_filtered{force = "enemy", area = {{X - 30, Y - 30}, {X + 38 * n + 30, Y + 60}}}
  local l = {} for k, v in pairs(st) do l[#l + 1] = k .. "x" .. v end table.sort(l)
  o[#o + 1] = "[" .. table.concat(l, " ") .. "]"
  out[#out + 1] = w .. " " .. table.concat(o, " ")
end
rcon.print(table.concat(out, "\n"))
