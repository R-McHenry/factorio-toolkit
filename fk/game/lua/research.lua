-- Queue research (X13, K35): each technology after its prerequisites that are not researched yet.
-- A name already researched is skipped, not failed. A name written without its level
-- (mining-productivity) is the first of NAME-1, NAME-2 ... not researched yet; a technology with
-- levels left (an infinite one) is queued at its next level. JSON names in @NAMES@. Replies JSON
-- {added, failed, skipped, levels, queue}.
local f = game.forces[@FORCE@]
if not f then rcon.print('no force') return end
local added, failed, skipped, levels, inq, taken = {}, {}, {}, {}, {}, {}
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
-- the technology a name stands for: its own, else the first level of it not researched yet;
-- false where every level is researched, nil where the game has no such technology
local function named(n)
  local t = f.technologies[n]
  if t then return t end
  local k, any = 1, nil
  while f.technologies[n .. '-' .. k] do
    any = false
    if not f.technologies[n .. '-' .. k].researched then return f.technologies[n .. '-' .. k] end
    k = k + 1
  end
  return any
end
for _, n in pairs(helpers.json_to_table(@NAMES@)) do
  local t = named(n)
  if t == nil then failed[#failed + 1] = n .. ' (no such technology)'
  elseif t == false or t.researched then skipped[#skipped + 1] = n
  else
    local order = {}
    local e = close(t, order, {})
    if e then failed[#failed + 1] = n .. ' (' .. e .. ')'
    else
      for _, m in pairs(order) do
        taken[m] = true
        if not inq[m] then
          local ok, res = pcall(function() return f.add_research(m) end)
          if ok and res then
            added[#added + 1] = m inq[m] = true
            local tm = f.technologies[m]
            if tm.prototype.max_level > tm.prototype.level then levels[m] = tm.level end
          else failed[#failed + 1] = m .. ' (the game refused it: the queue is full)' end
        end
      end
    end
  end
end
local q = {}
for _, t in pairs(f.research_queue or {}) do q[#q + 1] = t.name end
rcon.print(helpers.table_to_json({added = added, failed = failed, skipped = skipped,
  levels = levels, queue = q}))
