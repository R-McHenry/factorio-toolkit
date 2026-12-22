-- game --file lab/needs.lua TECH ...: every pack the named techs and all they stand on cost (what is researched left out), and the raw ore and plates in them
local f, want, packs = game.forces.player, {}, {}
local function add(n) local t = f.technologies[n] if not t or want[n] or t.researched then return end want[n] = true
  for k in pairs(t.prerequisites) do add(k) end
  if t.research_unit_count and not t.prototype.research_trigger then for _, i in pairs(t.research_unit_ingredients) do packs[i.name] = (packs[i.name] or 0) + i.amount * t.research_unit_count end end end
for _, w in pairs(ARGS.words) do add(w) end
local RAW = {["iron-ore"] = 1, ["copper-ore"] = 1, coal = 1, stone = 1, ["uranium-ore"] = 1}
local HOW = {["solid-fuel"] = "solid-fuel-from-light-oil", ["ice"] = false, ["water"] = false}
local memo = {}
local function raw(n) if memo[n] then return memo[n] end memo[n] = {}
  if RAW[n] then memo[n] = {[n] = 1} return memo[n] end
  local r = HOW[n] == nil and prototypes.recipe[n] or HOW[n] and prototypes.recipe[HOW[n]] if not r then return memo[n] end
  local out = 1 for _, p in pairs(r.products) do if p.name == n then out = p.amount or 1 end end
  local t = {} for _, i in pairs(r.ingredients) do for k, v in pairs(raw(i.name)) do t[k] = (t[k] or 0) + v * i.amount / out end end
  memo[n] = t return t end
local sum = {}
for n, c in pairs(packs) do local o = {} for k, v in pairs(raw(n)) do if RAW[k] then sum[k] = (sum[k] or 0) + v * c o[#o + 1] = string.format("%s %.1f", k, v) end end rcon.print(string.format("%-32s %6d   each %s", n, c, table.concat(o, ", "))) end
for k, v in pairs(sum) do rcon.print(string.format("%s %.0fk", k, v / 1000)) end
local o = {} for k, v in pairs(raw("rocket-part")) do o[#o + 1] = string.format("%s %.0f", k, v * 50) end rcon.print("a rocket: " .. table.concat(o, ", "))
