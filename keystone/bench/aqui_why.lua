-- the bench only. ARGS: X0 Y0 X1 Y1 : what is frozen, cold pipes, machine statuses
local s = game.planets.aquilo.surface
local a = {} for i, w in ipairs(ARGS.words) do a[i] = tonumber(w) end
local sn = {} for k, v in pairs(defines.entity_status) do sn[v] = k end
local f, st = {}, {}
for _, e in pairs(s.find_entities_filtered{area = {{a[1], a[2]}, {a[3], a[4]}}}) do
  local k = e.name
  if e.frozen then f[#f + 1] = k .. "@" .. math.floor(e.position.x) - a[1] .. "," .. math.floor(e.position.y) - a[2]
  elseif e.status and k ~= "heat-pipe" then local n = k:gsub("medium%-electric%-pole", "pole") .. ":" .. tostring(sn[e.status]) st[n] = (st[n] or 0) + 1 end
end
local o = {} for k, v in pairs(st) do o[#o + 1] = k .. "=" .. v end table.sort(o)
local T = {} for _, e in pairs(s.find_entities_filtered{area = {{a[1], a[2]}, {a[3], a[4]}}, name = "heat-pipe"}) do local t = math.floor(e.temperature / 10) * 10 T[t] = (T[t] or 0) + 1 end
rcon.print("frozen " .. #f .. ": " .. table.concat(f, " ", 1, math.min(#f, 24)) .. "\npipe temps " .. serpent.line(T) .. "\n" .. table.concat(o, " "))
