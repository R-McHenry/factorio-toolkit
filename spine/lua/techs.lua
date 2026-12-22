-- What is left to research for the technologies ARGS names, cheapest set of packs first: one line a set of packs, each in an
-- order the prerequisites allow; what no lab does (a trigger) is marked with *.
local f, order, seen = game.forces.player, {}, {}
local function visit(n)
  if seen[n] then return end
  seen[n] = true
  local t = f.technologies[n]
  if not t then rcon.print("no technology " .. n) return end
  local pre = {} for k in pairs(t.prerequisites) do pre[#pre + 1] = k end table.sort(pre)
  for _, k in ipairs(pre) do visit(k) end
  if not t.researched then order[#order + 1] = t end
end
for _, n in ipairs(ARGS.words) do visit(n) end
local sets, keys = {}, {}
for _, t in ipairs(order) do
  local p = {} for _, i in pairs(t.research_unit_ingredients) do p[#p + 1] = i.name:gsub("%-science%-pack", ""):sub(1, 5) end
  table.sort(p)
  local k = t.prototype.research_trigger and "trigger" or table.concat(p, "+")
  if not sets[k] then sets[k] = {} keys[#keys + 1] = k end
  sets[k][#sets[k] + 1] = t.name .. (t.prototype.research_trigger and "*" or "") .. "(" .. t.research_unit_count .. ")"
end
for _, k in ipairs(keys) do rcon.print("[" .. k .. "] " .. table.concat(sets[k], " ")) end
