-- The walls of a surface: every stand of lasers and gun, what stands and what is a ghost, and the enemies walking near.   walls.lua SURFACE
local s = game.surfaces[ARGS.words[1] or "nauvis"]
local cell = function(e) return math.floor(e.position.x / 40) * 40 .. "," .. math.floor(e.position.y / 40) * 40 end
local at = {}
local function put(k, what, n) at[k] = at[k] or {} at[k][what] = (at[k][what] or 0) + (n or 1) end
for _, e in pairs(s.find_entities_filtered{force = "player", name = {"laser-turret", "gun-turret"}}) do
  put(cell(e), e.name == "laser-turret" and "L" or "G")
  if e.name == "gun-turret" and e.get_inventory(defines.inventory.turret_ammo).is_empty() then put(cell(e), "empty") end
  if e.name == "laser-turret" and e.energy < 400000 then put(cell(e), "dark") end
end
for _, e in pairs(s.find_entities_filtered{type = "entity-ghost"}) do
  if e.ghost_name == "laser-turret" then put(cell(e), "l") elseif e.ghost_name == "gun-turret" then put(cell(e), "g") end
end
for _, e in pairs(s.find_entities_filtered{force = "enemy", type = "unit"}) do local k = cell(e) if at[k] then put(k, "foes") end end
local ks = {} for k in pairs(at) do ks[#ks + 1] = k end
table.sort(ks, function(a, b) local ax, ay = a:match("(-?%d+),(-?%d+)") local bx, by = b:match("(-?%d+),(-?%d+)") if ay ~= by then return tonumber(ay) < tonumber(by) end return tonumber(ax) < tonumber(bx) end)
rcon.print(string.format("%.2f h  L laser l its ghost G gun g its ghost", game.tick / 216000))
local row, ry = {}, nil
for _, k in ipairs(ks) do
  local y = k:match(",(-?%d+)") if y ~= ry and ry then rcon.print(table.concat(row, " | ")) row = {} end ry = y
  local o = {} for _, w in ipairs{"L", "l", "dark", "G", "g", "empty", "foes"} do if at[k][w] then o[#o + 1] = w .. at[k][w] end end
  row[#row + 1] = k .. " " .. table.concat(o, " ")
end
rcon.print(table.concat(row, " | "))
