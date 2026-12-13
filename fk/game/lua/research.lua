-- Queue research (X13): each technology after its prerequisites that are not researched yet.
-- JSON names in @NAMES@. Replies JSON {added, failed, queue}.
local f = game.forces[@FORCE@]
if not f then rcon.print('no force') return end
local added, failed, inq, taken = {}, {}, {}, {}
for _, t in pairs(f.research_queue or {}) do inq[t.name] = true end
local function close(t, order, seen)
  if t.researched or seen[t.name] or taken[t.name] then return nil end
  seen[t.name] = true
  for _, p in pairs(t.prerequisites or {}) do
    local e = close(p, order, seen)
    if e then return e end
  end
  if t.prototype.research_trigger then return t.name .. ' first: a trigger technology' end
  order[#order + 1] = t.name
  return nil
end
for _, n in pairs(helpers.json_to_table(@NAMES@)) do
  local t = f.technologies[n]
  if not t then failed[#failed + 1] = n .. ' (no such technology)'
  elseif t.researched then failed[#failed + 1] = n .. ' (already researched)'
  else
    local order = {}
    local e = close(t, order, {})
    if e then failed[#failed + 1] = n .. ' (' .. e .. ')'
    else
      for _, m in pairs(order) do
        taken[m] = true
        if not inq[m] then
          local ok, res = pcall(function() return f.add_research(m) end)
          if ok and res then added[#added + 1] = m inq[m] = true
          else failed[#failed + 1] = m .. ' (the game refused it: the queue is full)' end
        end
      end
    end
  end
end
local q = {}
for _, t in pairs(f.research_queue or {}) do q[#q + 1] = t.name end
rcon.print(helpers.table_to_json({added = added, failed = failed, queue = q}))
