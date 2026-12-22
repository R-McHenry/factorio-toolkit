-- what is still to research for a technology, cheapest packs first: ARGS TECH...; a name with a * is found by a trigger, not packs
local f, need = game.forces.player, {}
local function walk(n)
  local t = f.technologies[n]
  if need[n] or t.researched then return end
  need[n] = t
  for p in pairs(t.prerequisites) do walk(p) end
end
for _, n in ipairs(ARGS.words) do walk(n) end
local by, tot = {}, {}
for n, t in pairs(need) do
  local ps = {}
  for _, i in pairs(t.research_unit_ingredients) do
    ps[#ps + 1] = i.name:gsub("%-science%-pack", ""):sub(1, 5)
    tot[i.name] = (tot[i.name] or 0) + i.amount * t.research_unit_count
  end
  table.sort(ps)
  local k = #ps == 0 and "trigger" or #ps .. " " .. table.concat(ps, "+")
  by[k] = by[k] or {}
  table.insert(by[k], n .. (#ps > 0 and " " .. t.research_unit_count or ""))
end
local ks = {}
for k in pairs(by) do ks[#ks + 1] = k end
table.sort(ks)
for _, k in ipairs(ks) do table.sort(by[k]) rcon.print(k .. ": " .. table.concat(by[k], ", ")) end
rcon.print(serpent.line(tot))
