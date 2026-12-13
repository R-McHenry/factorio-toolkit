-- Nets drawn full (SPEC V4): each carrier in __ROWS__ ({x, y, name, {left items}, {right
-- items}}) gets its lanes filled, odd transport lines with the left items and even ones with
-- the right, one item every quarter tile; a pipe gets the first fluid of its items. Time stays
-- paused, so nothing moves.
local s = game.surfaces["fkview"]
local painted = 0
for _, r in pairs(__ROWS__) do
  local e = s.find_entity(r[3], {r[1], r[2]})
  if e then
    local done = false
    local ok, n = pcall(function() return e.get_max_transport_line_index() end)
    if ok and n and n > 0 then
      for i = 1, n do
        local want = (i % 2 == 1) and r[4] or r[5]
        local items = {}
        for _, it in pairs(want) do if prototypes.item[it] then items[#items + 1] = it end end
        if #items > 0 then
          local line = e.get_transport_line(i)
          local len = line.line_length
          local k = 0
          local pos = 0.125
          while pos < len do
            local it = items[(k % #items) + 1]
            if line.can_insert_at(pos) then line.insert_at(pos, {name = it, count = 1}) done = true end
            k = k + 1
            pos = pos + 0.25
          end
        end
      end
    elseif (function() local okf, k = pcall(function() return #e.fluidbox end) return okf and k > 0 end)() then
      local fluid
      for _, it in pairs(r[4]) do if prototypes.fluid[it] then fluid = it break end end
      if fluid then
        for i = 1, #e.fluidbox do
          pcall(function() e.fluidbox[i] = {name = fluid, amount = e.fluidbox.get_capacity(i)} done = true end)
        end
      end
    end
    if done then painted = painted + 1 end
  end
end
helpers.write_file("__OUT__", helpers.table_to_json({painted = painted}))
